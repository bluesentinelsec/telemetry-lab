"""One EC2 pair, one immutable study payload, and host-verified completion receipts."""
import json
import re
import subprocess
import time
from zipfile import ZIP_STORED, ZipFile

RUNTIMES = ["msvcrt", "ucrt", "libstdcxx", "libcxx", "go-static", "go-cgo", "rust-msvc-static", "rust-msvc-dynamic"]


def pack(folder, profiles, repetitions):
    manifest = dict(repetitions=repetitions, block_size=20, runtimes=RUNTIMES,
                    profiles=[dict(name=r["profile"], cases=r["cases"], sha256=r["payload_sha256"]) for r in profiles])
    asset = folder / "single-host.zip"
    with ZipFile(asset, "x", ZIP_STORED) as archive:
        archive.writestr("campaign.json", json.dumps(manifest))
        for row in profiles:
            archive.write(folder / (row["profile"] + ".zip"), row["profile"] + ".zip")
    return asset


def verify(status, phase, instance, generation, expected):
    sid = status.get("account_sid", "")
    expected_account = sid == "S-1-5-18" if phase == "version" else bool(re.fullmatch(r"S-1-5-21-(?:[0-9]+-){3}500", sid))
    if (not expected_account or status["instance"] != instance or status["phase"] != phase or status["generation"] != generation
            or status["planned"] != expected or status["accepted"] != expected or status["complete"] is not True):
        raise RuntimeError(f"Incomplete {phase} phase on {instance}: {status}")


def deploy(args, profiles, app):
    folder = args.output.resolve()
    asset = folder / "single-host.zip"
    stack = args.stack_prefix
    output = folder / "outputs.json"
    def aws(*parts):
        return subprocess.check_output(["aws", "--region", args.region, *parts], text=True)

    if not args.resume:
        context = dict(stackName=stack, region=args.region, natEgress="true", singleHostCampaign="true",
                       qualificationPayload=str(asset), windowsQualificationOnly="true", uncommonPortFixture="true")
        if args.network_stack:
            if stack == args.network_stack:
                raise ValueError("The network owner must differ from the campaign stack")
            context["networkStack"] = args.network_stack
        if args.windows_ami_id:
            context["windowsAmiId"] = args.windows_ami_id
        if args.debian_ami_id:
            context["debianAmiId"] = args.debian_ami_id
        cdk = str(app / "node_modules/.bin/cdk")
        subprocess.run([cdk, "deploy", stack, "--require-approval", "never", "--outputs-file", str(output),
                        *[part for k, v in context.items() for part in ("-c", f"{k}={v}")]], check=True, cwd=app)
    data = json.loads(output.read_text())[stack]
    instance = data["WindowsInstanceId"]
    bucket = data["DataBucketName"]
    study = data["WindowsStudyId"]
    if not re.fullmatch("[a-f0-9]{24}", study):
        raise ValueError("Invalid CDK study ID")
    epoch_file = folder / "generation.txt"
    generation = int(epoch_file.read_text()) if epoch_file.exists() else 1
    if args.resume:
        generation += 1
        state = aws("ec2", "describe-instances", "--instance-ids", instance, "--query",
                    "Reservations[0].Instances[0].State.Name", "--output", "text").strip()
        if state == "stopped":
            aws("ec2", "start-instances", "--instance-ids", instance)
            aws("ec2", "wait", "instance-status-ok", "--instance-ids", instance)
        params = json.dumps({"commands":[f"Set-Content C:\\lab\\s-{study}\\generation.txt '{generation}'"]})
        command = json.loads(aws("ssm", "send-command", "--instance-ids", instance, "--document-name",
                                "AWS-RunPowerShellScript", "--parameters", params))["Command"]["CommandId"]
        aws("ssm", "wait", "command-executed", "--command-id", command, "--instance-id", instance)
        epoch_file.write_text(str(generation))
        aws("ec2", "reboot-instances", "--instance-ids", instance)
    else:
        epoch_file.write_text(str(generation))
    prefix = f"studies/{study}/campaign/status/{generation}/"
    phases = {"version", "admin"}
    deadline = time.monotonic() + args.repetitions * 8 * 3600 + 3600
    summaries = {}
    while phases and time.monotonic() < deadline:
        keys = set(json.loads(aws("s3api", "list-objects-v2", "--bucket", bucket, "--prefix", prefix,
                                  "--query", "Contents[].Key")) or [])
        for phase in sorted(phases):
            key = prefix + phase + ".json"
            if key in keys:
                summary = json.loads(aws("s3", "cp", f"s3://{bucket}/{key}", "-").lstrip("\ufeff"))
                (folder / f"{phase}-status.json").write_text(json.dumps(summary, indent=2) + "\n")
                summaries[phase] = summary
                phases.remove(phase)
        if phases:
            time.sleep(20)
    if phases:
        raise TimeoutError(f"Missing phase receipts {sorted(phases)} on {instance}")
    for phase, status in summaries.items():
        cases = sum(len(row["cases"]) for row in profiles if (row["profile"] == "version") == (phase == "version"))
        verify(status, phase, instance, generation, args.repetitions * len(RUNTIMES) * 2 * cases)
