"""Run the three local Windows network qualifications on fresh hosts in twenty-repetition blocks."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time
from zipfile import ZIP_DEFLATED, ZipFile

APP = Path(__file__).resolve().parents[1]
RUNTIMES = (
    "msvcrt",
    "ucrt",
    "libstdcxx",
    "libcxx",
    "go-static",
    "go-cgo",
    "rust-msvc-static",
    "rust-msvc-dynamic",
)
CASES = {"uncommon_port", "office_network", "azure_hostname"}


def blocks(total):
    if total < 1:
        raise ValueError("Positive repetition count required")
    return [(start, min(total, start + 19)) for start in range(1, total + 1, 20)]


def prepare(source, destination, first, last):
    if first < 1 or not first <= last < first + 20:
        raise ValueError("Block must contain one to twenty positive repetition IDs")
    with ZipFile(source) as src:
        if sorted(json.loads(src.read("cases.json"))) != sorted(CASES):
            raise ValueError("Expected the three local network qualifications")
        with ZipFile(destination, "x", ZIP_DEFLATED) as dest:
            for member in src.infolist():
                if member.filename != "repetitions.json":
                    with src.open(member) as r, dest.open(member, "w") as w:
                        shutil.copyfileobj(r, w)
            dest.writestr(
                "repetitions.json",
                json.dumps(dict(first=first, count=last - first + 1)),
            )


def run_blocks(payload, output, total, prefix, network, region, ami=None, resume=False):
    output.mkdir(parents=True, exist_ok=True)

    def aws(*args):
        return subprocess.check_output(["aws", "--region", region, *args], text=True)

    def inventory(bucket, key):
        rows = (
            json.loads(
                aws(
                    "s3api",
                    "list-objects-v2",
                    "--bucket",
                    bucket,
                    "--prefix",
                    key,
                    "--query",
                    "Contents[].{key:Key,size:Size}",
                )
            )
            or []
        )
        return {r["key"]: r["size"] for r in rows}

    jobs = []
    for i, (first, last) in enumerate(blocks(total), 1):
        folder = output / f"block-{i:03}"
        folder.mkdir(exist_ok=resume)
        archive = folder / "input.zip"
        if not resume or not archive.exists():
            prepare(payload, archive, first, last)
        jobs.append((folder, archive, f"{prefix}NetworkB{i:03}", first, last))

    def deploy(job):
        folder, archive, stack, first, last = job
        if resume and (folder / "outputs.json").is_file():
            return json.loads((folder / "outputs.json").read_text())[stack]
        context = dict(
            windowsOnly="true",
            windowsQualificationOnly="true",
            windowsRuntimeIsolation="true",
            uncommonPortFixture="true",
            stackName=stack,
            qualificationPayload=str(archive.resolve()),
            region=region,
            natEgress="true",
            networkStack=network,
        )
        if ami:
            context["windowsAmiId"] = ami
        cdk = str(APP / "node_modules/.bin/cdk")
        assembly = str((folder / "cdk").resolve())
        outputs = (folder / "outputs.json").resolve()
        with (folder / "deployment.log").open("w") as log:
            subprocess.run(
                [
                    cdk,
                    "synth",
                    "-o",
                    assembly,
                    *[v for k, x in context.items() for v in ("-c", f"{k}={x}")],
                ],
                cwd=APP,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
            subprocess.run(
                [
                    cdk,
                    "--app",
                    assembly,
                    "deploy",
                    stack,
                    "--require-approval",
                    "never",
                    "--outputs-file",
                    str(outputs),
                ],
                cwd=APP,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        data = json.loads(outputs.read_text())[stack]
        return data

    primary = deploy(jobs[0])
    (output / "network-outputs.json").write_text(
        (jobs[0][0] / "outputs.json").read_text()
    )
    destination = primary["DataBucketName"]

    def collect(index):
        job = jobs[index]
        folder, archive, stack, first, last = job
        summary = folder / "block.json"
        if resume and summary.exists():
            previous = json.loads(summary.read_text())
            if not previous["missing"]:
                return previous
        from qualification_status import resume_partitions, wait_for_partitions
        deployed_before = (folder / "outputs.json").exists()
        data = deploy(job) if index else primary
        quotas = {rt: (last - first + 1) * len(CASES) * 2 for rt in RUNTIMES}
        if resume and deployed_before:
            resume_partitions(data, quotas, region)
        bucket = data["DataBucketName"]
        terminal = {f"native-qualification/{rt}/evidence.zip" for rt in RUNTIMES}
        deadline = time.monotonic() + 3 * 3600
        while not terminal.issubset(inventory(bucket, "native-qualification/")):
            if time.monotonic() >= deadline:
                raise TimeoutError(f"{stack} has incomplete host exports")
            time.sleep(30)
        wait_for_partitions(bucket, region, quotas)
        ids = [
            data["WindowsInstanceId" + (f"{i:02}" if i > 1 else "")]
            for i in range(1, 9)
        ]
        aws("ec2", "stop-instances", "--instance-ids", *ids)
        measured = {
            k: v
            for k, v in inventory(bucket, "measurements/").items()
            if first <= int(k.split("/")[2].removeprefix("rep-")) <= last
        }
        expected = {
            f"measurements/{rt}/rep-{rep}/{name}"
            for rt in RUNTIMES
            for rep in range(first, last + 1)
            for name in ("receipt.json", "raw.tar.gz")
        }
        if index:
            aws(
                "s3",
                "sync",
                f"s3://{bucket}/measurements/",
                f"s3://{destination}/measurements/",
                "--copy-props",
                "none",
                "--only-show-errors",
            )
        aws(
            "s3",
            "sync",
            f"s3://{bucket}/native-qualification/",
            f"s3://{destination}/blocks/{first}/hosts/",
            "--copy-props",
            "none",
            "--only-show-errors",
        )
        copied = inventory(destination, "measurements/")
        if any(copied.get(k) != v for k, v in measured.items()):
            raise RuntimeError(f"{stack}: incomplete evidence transfer")
        with archive.open("rb") as f:
            digest = hashlib.file_digest(f, "sha256").hexdigest()
        receipt = dict(
            stack=stack,
            first=first,
            last=last,
            instances=ids,
            payload_sha256=digest,
            missing=sorted(expected - measured.keys()),
        )
        summary = folder / "block.json"
        summary.write_text(json.dumps(receipt, indent=2))
        aws(
            "s3",
            "cp",
            str(summary),
            f"s3://{destination}/blocks/{first}/block.json",
            "--only-show-errors",
        )
        if index:
            aws("cloudformation", "delete-stack", "--stack-name", stack)
            aws(
                "cloudformation", "wait", "stack-delete-complete", "--stack-name", stack
            )
        return receipt

    with ThreadPoolExecutor(max_workers=2) as pool:
        receipts = list(pool.map(collect, range(len(jobs))))
    (output / "blocks.json").write_text(json.dumps(receipts, indent=2))
    if any(r["missing"] for r in receipts):
        raise RuntimeError("Network blocks have missing exports; inspect blocks.json")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("payload", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--repetitions", type=int, required=True)
    p.add_argument("--stack-prefix", required=True)
    p.add_argument("--network-stack", required=True)
    p.add_argument("--region", required=True)
    p.add_argument("--windows-ami-id")
    a = p.parse_args()
    run_blocks(
        a.payload,
        a.output,
        a.repetitions,
        a.stack_prefix,
        a.network_stack,
        a.region,
        a.windows_ami_id,
    )
