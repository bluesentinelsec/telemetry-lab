"""Prepare the five CDK payloads for a complete amended Windows release campaign."""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parents[1]
SPECIAL = {
    "network": ("uncommon_port", "office_network", "azure_hostname"),
    "version": ("inherited_shell",),
    "blocking": ("blocked_executable",),
    "local": ("local_image_query",),
}


def profiles(release):
    coverage = release / "ttp-composite/coverage"
    with (coverage / "implementation-roster.csv").open(newline="", encoding="utf-8") as stream:
        ids = [row["implementation_rule_id"] for row in csv.DictReader(stream)]
    catalog = json.loads((coverage / "selection.json").read_text())["candidates"]
    manifest = json.loads((release / "manifest.json").read_text())
    names = [r["case_id"] for r in catalog]
    special = [name for group in SPECIAL.values() for name in group]
    if (manifest["os"] != "windows" or len(set(ids)) != 56 or len(set(names)) != 56
            or sorted(ids) != sorted(r["rule_id"] for r in catalog)
            or sorted(manifest["composites"]) != sorted(names)
            or len(set(special)) != len(special) or not set(special) <= set(names)):
        raise ValueError("Windows release does not contain the amended 56-case roster")
    return {"standard": [name for name in names if name not in special], **SPECIAL}


def standard_disk_plan(payload, repetitions):
    """Budget for the full program copy retained on each standard capture."""
    sizes = {}
    with ZipFile(payload) as archive:
        for member in archive.infolist():
            parts = member.filename.split("/")
            if len(parts) == 4 and parts[0] == "builds" and parts[2] == "coverage" and not member.is_dir():
                build = parts[1]
                sizes[build] = sizes.get(build, 0) + member.file_size
    if len(sizes) != 8 or not all(sizes.values()) or repetitions < 1:
        raise ValueError("Expected eight populated Windows builds and a positive repetition count")
    # Invoke-RepeatedRuntime allows the three rounds of three attempts.
    captures_per_repetition = 9
    reserve_gib = 150
    largest_build = max(sizes, key=sizes.get)
    retained_bytes = sizes[largest_build] * repetitions * captures_per_repetition
    gib = 1024 ** 3
    return dict(reserve_gib=reserve_gib, stage_bytes_by_build=sizes, largest_build=largest_build,
                captures_per_repetition=captures_per_repetition, repetitions=repetitions,
                volume_gib=reserve_gib + (retained_bytes + gib - 1) // gib)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path, help="extracted Windows release")
    parser.add_argument("inputs", type=Path, help="directory containing the verified python, detector and Sysmon ZIPs")
    parser.add_argument("output", type=Path, help="new directory for CDK inputs and membership manifest")
    parser.add_argument("--component-image", type=Path)
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--deploy", action="store_true", help="deploy all five planned profiles via the CDK app")
    parser.add_argument("--network-stack", help="share private NAT subnets from this deployed CDK lab")
    parser.add_argument("--stack-prefix", default="WindowsStudy")
    parser.add_argument("--region", default="us-west-2")
    parser.add_argument("--windows-ami-id", help="regional AMI used for the study")
    parser.add_argument("--resume", action="store_true", help="resume an existing deployment and reuse its accepted observations")
    args = parser.parse_args()
    if args.repetitions < 1:
        parser.error("repetitions must be positive")
    groups = profiles(args.release)
    subprocess.run([sys.executable, str(ROOT / "scripts/validate-release.py"), str(args.release)], check=True)
    settings = dict(repetitions=args.repetitions, prefix=args.stack_prefix, region=args.region,
                    network=args.network_stack, ami=args.windows_ami_id,
                    inventory_sha256=hashlib.sha256((args.release / "files.sha256.json").read_bytes()).hexdigest())
    if args.resume:
        if not args.deploy or settings != json.loads((args.output / "campaign.json").read_text()):
            parser.error("Resume requires the original deployment parameters and release inventory")
        plan = json.loads((args.output / "profiles.json").read_text())
        for row in plan:
            with Path(row["context"]["qualificationPayload"]).open("rb") as stream:
                if hashlib.file_digest(stream, "sha256").hexdigest() != row["payload_sha256"]:
                    parser.error("Resume payload changed for " + row["profile"])
    else:
        args.output.mkdir(parents=True, exist_ok=False)
        builds = args.release / "ttp-composite"
        plan = []
        for profile, cases in groups.items():
            payload = (args.output / (profile + ".zip")).resolve()
            if profile == "local":
                cmd = [SCRIPTS / "process-access-120/package.py", args.inputs, payload, "--approved-source"]
            else:
                cmd = [SCRIPTS / "package-driver93.py", "--output", payload]
                for tool in ("python", "sysmon", "detector"):
                    cmd.extend(["--" + tool, args.inputs / (tool + ".zip")])
                if profile == "standard" and args.component_image:
                    cmd.extend(["--component-image", args.component_image])
                for case in cases:
                    cmd.extend(["--case", case])
            subprocess.run([sys.executable, *map(str, cmd), "--release-layout", "--builds", str(builds)], check=True)
            with ZipFile(payload, "a") as archive:
                archive.writestr("repetitions.json", json.dumps({"count": args.repetitions}))
            context = {"windowsOnly": "true", "windowsQualificationOnly": "true", "qualificationPayload": str(payload)}
            if profile != "blocking":
                context["windowsRuntimeIsolation"] = "true"
            if profile == "network":
                context["uncommonPortFixture"] = "true"
            elif profile == "version":
                context["windowsSystemVersionQuery"] = "true"
            with payload.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            row = dict(profile=profile, cases=cases, context=context, payload_sha256=digest)
            if profile == "standard" and args.repetitions > 1:
                storage = standard_disk_plan(payload, args.repetitions)
                context["diskGiB"] = str(storage["volume_gib"])
                row["storage"] = storage
            plan.append(row)
        (args.output / "profiles.json").write_text(json.dumps(plan, indent=2) + "\n")
        (args.output / "campaign.json").write_text(json.dumps(settings, indent=2) + "\n")
    if args.deploy:
        app = ROOT / "lab-environment"
        owner = args.network_stack or args.stack_prefix + "Standard"
        if args.network_stack in {args.stack_prefix + row["profile"].title() for row in plan}:
            parser.error("The existing network stack must be distinct from the five new study stacks")
        # Start the four independent profiles before waiting on fresh network blocks.
        blocked_network = args.repetitions > 20
        for row in plan:
            if args.resume or (row["profile"] == "network" and blocked_network):
                continue
            stack = args.stack_prefix + row["profile"].title()
            ctx = dict(row["context"], stackName=stack, region=args.region, natEgress="true")
            if stack != owner:
                ctx["networkStack"] = owner
            if args.windows_ami_id:
                ctx["windowsAmiId"] = args.windows_ami_id
            output = args.output.resolve() / (row["profile"] + "-outputs.json")
            cdk = [str(app / "node_modules/.bin/cdk"), "deploy", stack,
                   "--require-approval", "never", "--outputs-file", str(output)]
            for key, value in ctx.items():
                cdk.extend(["-c", f"{key}={value}"])
            subprocess.run(cdk, cwd=app, check=True)
        if blocked_network:
            from network_blocks import run_blocks
            folder = args.output / "network-blocks"
            run_blocks(args.output / "network.zip", folder, args.repetitions, args.stack_prefix, owner,
                       args.region, args.windows_ami_id, resume=args.resume)
            (args.output / "network-outputs.json").write_bytes((folder / "network-outputs.json").read_bytes())
        from network_blocks import RUNTIMES
        from qualification_status import resume_partitions, wait_for_partitions
        for row in plan:
            profile = row["profile"]
            if profile == "network" and blocked_network:
                continue
            data = json.loads((args.output / (profile + "-outputs.json")).read_text())
            bucket = next(iter(data.values()))["DataBucketName"]
            per_build = args.repetitions * len(row["cases"]) * 2
            quotas = ({"all": per_build * len(RUNTIMES)} if profile == "blocking" else
                      {runtime: per_build for runtime in RUNTIMES})
            if args.resume:
                resume_partitions(next(iter(data.values())), quotas, args.region)
            wait_for_partitions(bucket, args.region, quotas)


if __name__ == "__main__":
    main()
