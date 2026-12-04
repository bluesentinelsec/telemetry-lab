#!/usr/bin/env python3
"""Assemble a selected-case CDK qualification payload from the Windows CI artifacts."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

ROOT = Path(__file__).resolve().parents[2]
HARNESS = ROOT / "ttp-composite/windows/harness"
sys.path.insert(0, str(HARNESS))
import blocked_executable_case as executable

RUNTIMES = {"ucrt", "msvcrt", "libcxx", "libstdcxx", "go-cgo", "go-static",
            "rust-msvc-static", "rust-msvc-dynamic"}
PINS = {
    "detector": "4d304cc5baaa750ed08cc24b7b89c58ea058740c7e344502d7b82554637543a8",
    "python": "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3",
    "sysmon": "00ecf1b46aec99299d3ae0bca79dc621458bd014b20b509d7c5c8e8c8611aa54",
}


# The Windows 1809 component is catalog-signed. These exact bytes are also
# available from Microsoft's Server Core distribution and its symbol service.
COMPONENT_URL = "https://msdl.microsoft.com/download/symbols/comsvcs.dll/6E956A421a7000/comsvcs.dll"
COMPONENT_SHA256 = "0b1990ca82e3df88ab60bd349d41a1794c4c5a5195324f1aac80e721678b1ab3"


def component_bytes(local_copy=None):
    if local_copy:
        data = local_copy.read_bytes()
    else:
        with urlopen(COMPONENT_URL, timeout=60) as response:
            data = response.read(2 * 1024 * 1024)
    if hashlib.sha256(data).hexdigest() != COMPONENT_SHA256:
        raise ValueError("Component bytes differ from the qualified Windows 1809 image")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--builds", type=Path, required=True, help="gh run download output directory")
    for name in PINS:
        parser.add_argument("--" + name, type=Path, required=True, metavar="ZIP")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--case", action="append", help="selected case ID (repeatable, defaults to driver_temp)")
    parser.add_argument("--sdelete-archive", type=Path, help="pinned Microsoft ZIP, only for blocked_marker")
    parser.add_argument("--component-image", type=Path, help="offline copy of the qualified Microsoft DLL")
    args = parser.parse_args()
    cases = args.case or ["driver_temp"]
    if len(set(cases)) != len(cases):
        parser.error("Duplicate case ID")
    blocking = "blocked_marker" in cases
    if blocking and cases != ["blocked_marker"]:
        parser.error("The supplemental blocking case requires a dedicated qualification")
    if blocking != bool(args.sdelete_archive):
        parser.error("Supply --sdelete-archive only for the dedicated blocking case")
    vendor = None
    if blocking:
        if hashlib.sha256(args.sdelete_archive.read_bytes()).hexdigest() != "c6b2518d217c8619f11543d59ed014d57c0afacafef453af56db9daf287edede":
            parser.error("Unexpected SDelete archive SHA-256")
        with ZipFile(args.sdelete_archive) as source:
            vendor = source.read("sdelete64.exe")
        if hashlib.sha256(vendor).hexdigest() != "a371980f5893f4ecf3b06b6cde388dc9c6ac2d311b7b5708d61eafa84c5c0b41":
            parser.error("Unexpected vendor executable SHA-256")
    for name, expected in PINS.items():
        if hashlib.sha256(getattr(args, name).read_bytes()).hexdigest() != expected:
            parser.error(f"Unexpected {name} archive SHA-256")
    supplemental = executable.CASE in cases
    if supplemental and cases != [executable.CASE]:
        parser.error("The supplemental blocking profile requires its own host")
    group = "supplemental" if supplemental else "coverage"
    files = {}
    seen = set()
    for manifest in args.builds.glob(f"*/{group}/build-manifest.json"):
        build = json.loads(manifest.read_text())
        runtime = build["runtime"]
        if runtime in seen:
            parser.error(f"Duplicate build for {runtime}")
        seen.add(runtime)
        programs = {p["case_id"]: p["sha256"] for p in build["programs"]}
        if set(cases) - programs.keys():
            parser.error(f"Requested case missing from {manifest}")
        selected = [(case + ".exe", programs[case]) for case in cases]
        selected.extend((dll["name"], dll["sha256"]) for dll in build["dependent_dlls"])
        for name, expected in selected:
            path = manifest.with_name(name)
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
                parser.error(f"Unexpected artifact SHA-256 for {path}")
            files[path] = "builds/" + path.relative_to(args.builds).as_posix()
        files[manifest] = "builds/" + manifest.relative_to(args.builds).as_posix()
    if seen != RUNTIMES:
        parser.error(f"Expected the eight runtime builds, found {sorted(seen)}")
    component = component_bytes(args.component_image) if "component_image" in cases else None
    with ZipFile(args.output, "x", ZIP_DEFLATED, compresslevel=1) as archive:
        if component:
            archive.writestr("fixtures/comsvcs.dll", component)
        for name in PINS:
            archive.write(getattr(args, name), name + ".zip", compress_type=ZIP_STORED)
        for path, member in sorted(files.items()):
            archive.write(path, member)
        if "retained_marker" in cases:
            template = args.builds / "composite-windows-c-ucrt/fixture/retained-template.exe"
            if template.exists():
                receipt = template.with_suffix(".json")
                if hashlib.sha256(template.read_bytes()).hexdigest() != json.loads(receipt.read_text())["sha256"].lower():
                    parser.error("Shared marker template hash differs from its Windows CI receipt")
                archive.write(template, "retained-template.exe")
                archive.write(receipt, "retained-template.json")
        for path in sorted(HARNESS.iterdir()):
            if path.suffix in {".py", ".ps1", ".json", ".csv"}:
                archive.write(path, "harness/" + path.name)
        profile_name = "sysmon-blocking-marker.xml" if blocking else "sysmon.xml"
        if supplemental:
            profile_name = "sysmon-pre-event29.xml"
        profile = (ROOT / "lab-environment/config" / profile_name).read_bytes().replace(b"\r\n", b"\n")
        if vendor is not None:
            archive.writestr("sdelete64.exe", vendor)
        archive.writestr("config.xml", executable.sensor_profile(profile) if supplemental else profile)
        archive.writestr("cases.json", json.dumps(cases) + "\n")


if __name__ == "__main__":
    main()
