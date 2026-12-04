"""Build the CDK payload for the local process query trial."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
from qualification_inputs import verified_tools

RUNTIMES = {"msvcrt", "ucrt", "libstdcxx", "libcxx", "go-cgo", "go-static",
            "rust-msvc-static", "rust-msvc-dynamic"}
CASE = "local_image_query"


def artifacts(builds, group="supplemental"):
    files = {}
    seen = set()
    for path in sorted(builds.glob(f"*/{group}/build-manifest.json")):
        manifest = json.loads(path.read_text(encoding="utf-8-sig"))
        runtime = manifest["runtime"]
        if runtime not in RUNTIMES or runtime in seen:
            raise ValueError(f"Unexpected or duplicate runtime {runtime}")
        seen.add(runtime)
        program, = [p for p in manifest["programs"] if p["case_id"] == CASE]
        entries = [(CASE + ".exe", program["sha256"])]
        entries.extend((r["name"], r["sha256"]) for r in manifest["dependent_dlls"])
        for name, expected in entries:
            if Path(name).name != name or "\\" in name:
                raise ValueError(f"Unexpected artifact name {name}")
            data = path.with_name(name).read_bytes()
            if hashlib.sha256(data).hexdigest() != expected:
                raise ValueError(f"Artifact digest mismatch for {runtime}/{name}")
            files[f"builds/{runtime}/{name}"] = data
        files[f"builds/{runtime}/build-manifest.json"] = path.read_bytes()
    if seen != RUNTIMES:
        raise ValueError(f"Missing runtime builds {sorted(RUNTIMES - seen)}")
    return files, sorted(seen)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--binary", type=Path, help="single C feasibility probe")
    mode.add_argument("--builds", type=Path, help="downloaded Windows CI artifact directories")
    parser.add_argument("--release-layout", action="store_true", help="read the 56-case release runtime directories")
    parser.add_argument("--runtime", choices=sorted(RUNTIMES), help="repeat one verified CI artifact on a fresh host")
    parser.add_argument("--approved-source", action="store_true", help="stage the transient mock during each trial")
    args = parser.parse_args()
    tools = verified_tools(args.inputs)
    if args.builds:
        files, runtimes = artifacts(args.builds, "coverage" if args.release_layout else "supplemental")
        if args.runtime:
            runtimes = [args.runtime]
            files = {k: v for k, v in files.items() if k.startswith(f"builds/{args.runtime}/")}
    else:
        if args.runtime:
            parser.error("--runtime requires --builds")
        binary = args.binary.read_bytes()
        runtimes = ["c-pilot"]
        manifest = dict(runtime=runtimes[0], programs=[dict(case_id=CASE, sha256=hashlib.sha256(binary).hexdigest())],
                        dependent_dlls=[])
        files = {"builds/c-pilot/local_image_query.exe": binary,
                 "builds/c-pilot/build-manifest.json": json.dumps(manifest).encode()}
    with ZipFile(args.output, "x", ZIP_DEFLATED) as archive:
        for name, data in tools.items():
            archive.writestr(name, data, compress_type=ZIP_STORED)
        for name, data in files.items():
            archive.writestr(name, data)
        for path in (HERE / "qualify_lab.ps1", HERE / "evaluate.py", ROOT / "ttp-composite/windows/harness/check_sensor.py",
                     ROOT / "ttp-composite/windows/harness/qualification-trials.ps1"):
            archive.write(path, "harness/" + path.name)
        archive.write(ROOT / "docs/windows-rule-selection/amendment-04/implementation-roster.csv", "roster.csv")
        archive.writestr("sysmon.xml", (ROOT / "lab-environment/config/sysmon-pre-event29.xml").read_bytes().replace(b"\r\n", b"\n"))
        role = "approved-transient" if args.approved_source else "neutral-diagnostic"
        archive.writestr("trial.json", json.dumps(dict(source_role=role, runtimes=runtimes)))


if __name__ == "__main__":
    main()
