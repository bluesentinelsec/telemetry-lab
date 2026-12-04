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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("release", type=Path, help="extracted Windows release")
    parser.add_argument("inputs", type=Path, help="directory containing the verified python, detector and Sysmon ZIPs")
    parser.add_argument("output", type=Path, help="new directory for CDK inputs and membership manifest")
    parser.add_argument("--component-image", type=Path)
    parser.add_argument("--repetitions", type=int, default=1)
    parser.add_argument("--deploy", action="store_true", help="deploy one Windows/Linux pair and run all five profiles on its Windows host")
    parser.add_argument("--network-stack", help="share private NAT subnets from this deployed CDK lab")
    parser.add_argument("--stack-prefix", default="WindowsStudy")
    parser.add_argument("--region", default="us-west-2")
    parser.add_argument("--debian-ami-id", help="regional Debian AMI for the Linux member of the pair")
    parser.add_argument("--windows-ami-id", help="regional AMI used for the study")
    parser.add_argument("--resume", action="store_true", help="resume an existing deployment and reuse its accepted observations")
    args = parser.parse_args()
    if args.repetitions < 1:
        parser.error("repetitions must be positive")
    groups = profiles(args.release)
    subprocess.run([sys.executable, str(ROOT / "scripts/validate-release.py"), str(args.release)], check=True)
    settings = dict(repetitions=args.repetitions, prefix=args.stack_prefix, region=args.region,
                    network=args.network_stack, ami=args.windows_ami_id, debian_ami=args.debian_ami_id,
                    inventory_sha256=hashlib.sha256((args.release / "files.sha256.json").read_bytes()).hexdigest())
    if args.resume:
        if not args.deploy or settings != json.loads((args.output / "campaign.json").read_text()):
            parser.error("Resume requires the original deployment parameters and release inventory")
        plan = json.loads((args.output / "profiles.json").read_text())
        for row in plan:
            with (args.output / (row["profile"] + ".zip")).open("rb") as stream:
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
            with payload.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            plan.append(dict(profile=profile, cases=cases, payload_sha256=digest))
        from single_host_campaign import pack
        pack(args.output, plan, args.repetitions)
        (args.output / "profiles.json").write_text(json.dumps(plan, indent=2) + "\n")
        (args.output / "campaign.json").write_text(json.dumps(settings, indent=2) + "\n")
    if args.deploy:
        from single_host_campaign import deploy
        deploy(args, plan, ROOT / "lab-environment")


if __name__ == "__main__":
    main()
