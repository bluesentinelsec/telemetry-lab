"""Dedicated amendment-02 payload, measurement and same-record alarm qualification."""
import csv
import hashlib
import json
import subprocess
import sys
from pathlib import Path, PureWindowsPath
from xml.etree import ElementTree as ET

CASE = "blocked_executable"
RULE = "5dd9120c-635f-ace4-6acf-d10a14229f19"
RULE_PATH = "rules/sigma/sysmon/sysmon/sysmon_file_block_executable.yml"
RULE_SHA = "f4413b20d615031d9c217c2159f52e140fac9fd2bfc65104501faef1eef67d36"
EXCLUDE_SHA = "4b96b19b1b373d39833b07cb8148e5767620381e2c371c78db5f17f9121d8379"
BASE_SENSOR_SHA = "e7eac2830897792eb7621ae0fd6b5ccfa6827db532c8e51940dddcf182fedb21"
RUNTIMES = ("ucrt", "msvcrt", "libcxx", "libstdcxx", "go-cgo", "go-static",
            "rust-msvc-static", "rust-msvc-dynamic")
ATTEMPTS = PureWindowsPath(r"C:\lab\native-qualification\run\attempts")
NAMES = {"control": "Allowed.exe", "active": "KnownRansomware.exe"}
CHANNEL = "Microsoft-Windows-Sysmon/Operational"
NS = "{http://schemas.microsoft.com/win/2004/08/events/event}"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def verify_file(path, expected):
    if digest(path.read_bytes()) != expected:
        raise ValueError(f"Unexpected bytes in {path}")


def sensor_profile(base):
    if digest(base) != BASE_SENSOR_SHA:
        raise ValueError("Unexpected reference Sysmon profile")
    group = ET.Element("RuleGroup", name="SupplementalExecutable", groupRelation="or")
    block = ET.SubElement(group, "FileBlockExecutable", onmatch="include")
    for runtime in RUNTIMES:
        target = ATTEMPTS / runtime / "active" / NAMES["active"]
        ET.SubElement(block, "TargetFilename", condition="is").text = str(target)
    return base.replace(b"  </EventFiltering>", ET.tostring(group) + b"\n  </EventFiltering>")


def enable_rule(detector):
    verify_file(detector / RULE_PATH, RULE_SHA)
    path = detector / "rules/config/exclude_rules.txt"
    verify_file(path, EXCLUDE_SHA)
    lines = path.read_bytes().splitlines(keepends=True)
    matches = [line for line in lines if line.partition(b"#")[0].strip() == RULE.encode()]
    if len(matches) != 1:
        raise ValueError("Expected exactly one exclusion of the supplemental UUID")
    updated = b"".join(line for line in lines if line != matches[0])
    path.write_bytes(updated)
    return {"rule_id": RULE, "rule_sha256": RULE_SHA, "reference_exclusions_sha256": EXCLUDE_SHA,
            "supplemental_exclusions_sha256": digest(updated), "removed_line": matches[0].decode().strip()}


def measure(builds, out, planned=None):
    import os
    source = Path(os.environ["SystemRoot"]) / "System32" / "hostname.exe"
    source_sha = digest(source.read_bytes())
    seen = set()
    attempts = []
    for manifest in sorted(builds.glob("*/supplemental/build-manifest.json")):
        data = json.loads(manifest.read_text())
        runtime = data["runtime"]
        if runtime in seen or runtime not in RUNTIMES:
            raise ValueError(f"Unexpected runtime {runtime}")
        seen.add(runtime)
        matches = [program for program in data["programs"] if program["case_id"] == CASE]
        if len(matches) != 1:
            raise ValueError(f"Expected one {CASE} program for {runtime}, found {len(matches)}")
        program = matches[0]
        binary = manifest.with_name(CASE + ".exe")
        verify_file(binary, program["sha256"])
        for dll in data["dependent_dlls"]:
            verify_file(manifest.with_name(dll["name"]), dll["sha256"])
        for mode, name in NAMES.items():
            if planned is not None and (runtime, mode) not in planned:
                continue
            directory = Path(ATTEMPTS) / runtime / mode
            directory.mkdir(parents=True, exist_ok=False)
            target = directory / name
            with subprocess.Popen([str(binary), mode], cwd=directory, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT) as proc:
                output, _ = proc.communicate(timeout=30)
            attempts.append(dict(runtime=runtime, mode=mode, pid=proc.pid, image=str(binary),
                                 sha256=program["sha256"], target=str(target), source_sha256=source_sha,
                                 copy_exit=proc.returncode, output=output.decode(errors="replace")))
    if seen != set(RUNTIMES):
        raise ValueError(f"Incomplete runtime roster {seen}")
    for attempt in attempts:
        target = Path(attempt["target"])
        attempt["target_sha256"] = digest(target.read_bytes()) if target.exists() else None
    (out / "attempts.json").write_text(json.dumps(attempts, indent=2))
    if digest(source.read_bytes()) != source_sha:
        raise ValueError("Inbox source changed during collection")


def read_events(path):
    events = []
    for event in ET.parse(path).getroot():
        system = event.find(NS + "System")
        if (system.findtext(NS + "Channel") != CHANNEL or
                system.find(NS + "Provider").get("Name") != "Microsoft-Windows-Sysmon"):
            raise ValueError("Unexpected event source")
        fields = {node.get("Name"): node.text for node in event.findall(f"{NS}EventData/{NS}Data")}
        events.append(dict(fields, eid=int(system.findtext(NS + "EventID")),
                           record=int(system.findtext(NS + "EventRecordID"))))
    return events


def alerts(path):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return {int(r["RecordID"]) for r in csv.DictReader(handle) if r["RuleID"].lower() == RULE
                and r["EventID"] == "27" and r["Channel"] in ("Sysmon", CHANNEL)}


def has_sha256(event, expected):
    return ("SHA256=" + expected).upper() in event["Hashes"].upper().split(",")


def evaluate(attempts, events, reference, supplemental, planned=None):
    slots = {(r, m) for r in RUNTIMES for m in NAMES} if planned is None else planned
    if len(attempts) != len(slots) or {(a["runtime"], a["mode"]) for a in attempts} != slots:
        raise ValueError("Incomplete or duplicate attempts")
    results = []
    for attempt in attempts:
        active = attempt["mode"] == "active"
        starts = [e for e in events if e["eid"] == 1 and e["ProcessId"] == str(attempt["pid"])
                  and e["Image"].casefold() == attempt["image"].casefold()
                  and has_sha256(e, attempt["sha256"])
                  and e["CommandLine"].split()[-1] == attempt["mode"]]
        start = starts[0] if len(starts) == 1 else {}
        owned = [e for e in events if start and e["eid"] == 27 and
                 e["ProcessGuid"].casefold() == start["ProcessGuid"].casefold()]
        records = {e["record"] for e in owned if e["record"] > start["record"] and
                   e["Image"].casefold() == attempt["image"].casefold() and
                   e["ProcessId"] == str(attempt["pid"]) and
                   e["TargetFilename"].casefold() == attempt["target"].casefold() and
                   has_sha256(e, attempt["source_sha256"])}
        postcondition = (attempt["target_sha256"] is None if active else
                         attempt["copy_exit"] == 0 and attempt["target_sha256"] == attempt["source_sha256"])
        correct = (bool(records) and records <= supplemental) if active else not owned
        results.append(dict(runtime=attempt["runtime"], mode=attempt["mode"], pid=attempt["pid"],
                            binary_sha256=attempt["sha256"], process_guid=start.get("ProcessGuid"),
                            start_record=start.get("record"), event27_records=sorted(records),
                            selected_alert_records=sorted(records & supplemental),
                            copy_exit=attempt["copy_exit"], target_sha256=attempt["target_sha256"],
                            valid=bool(start and postcondition and (records or not active)),
                            passed=bool(start and postcondition and correct and not reference)))
    return results


def qualify(out, planned=None):
    attempts = json.loads((out / "attempts.json").read_text())
    reference = alerts(out / "reference.csv")
    supplemental = alerts(out / "supplemental.csv")
    results = evaluate(attempts, read_events(out / "events.xml"), reference, supplemental, planned)
    (out / "results.json").write_text(json.dumps(results, indent=2))
    attributable = {record for row in results for record in row["selected_alert_records"]}
    if planned is None and (not all(row["passed"] for row in results) or attributable != supplemental):
        raise ValueError("Supplemental qualification failed. Inspect results.json and detector outputs.")


def cleanup(out):
    """Remove only directories created by the completed and verified blocking pair."""
    for row in json.loads((out / "attempts.json").read_text()):
        directory = Path(ATTEMPTS) / row["runtime"] / row["mode"]
        target = directory / NAMES[row["mode"]]
        if row["runtime"] not in RUNTIMES or str(target) != row["target"]:
            raise ValueError("Unexpected cleanup path")
        if target.exists():
            verify_file(target, row["source_sha256"])
            target.unlink()
        directory.rmdir()


if __name__ == "__main__":
    action, *args = sys.argv[1:]
    planned = None
    if action in {"measure", "qualify"} and len(args) > (2 if action == "measure" else 1):
        plan_path = Path(args.pop())
        runtime = args.pop()
        modes = [row["mode"] for row in json.loads(plan_path.read_text(encoding="utf-8-sig"))]
        if runtime not in RUNTIMES or not modes or not set(modes) <= NAMES.keys() or len(set(modes)) != len(modes):
            raise ValueError("Invalid planned runtime/mode")
        planned = {(runtime, mode) for mode in modes}
    if action == "measure":
        measure(*map(Path, args), planned=planned)
    elif action == "cleanup":
        cleanup(Path(args[0]))
    elif action == "enable":
        print(json.dumps(enable_rule(Path(args[0])), indent=2))
    elif action == "qualify":
        qualify(Path(args[0]), planned)
    else:
        raise SystemExit("Expected measure, enable or qualify")
