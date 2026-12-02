"""Evaluate paired synthetic Sysmon records against the frozen, unmodified Hayabusa rules."""
import argparse
import csv
import hashlib
import json
import subprocess
from pathlib import Path

from select_rules import METADATA, SYSMON


def make_records(cases):
    records, expected = [], {}
    for case in cases:
        for mode in ("active", "control"):
            number = len(records) + 1
            fields = dict(Image=r"C:\fixture\probe.exe", EventID=case["event_id"])
            fields.update(case["fields"])
            if mode == "control":
                fields.update(case["control"])
            records.append(dict(fields, Channel=SYSMON, Hostname="fixture.invalid",
                                SourceName="Microsoft-Windows-Sysmon", RecordNumber=number,
                                **{"@timestamp": "2026-10-01T00:00:00.000Z"}))
            expected[number] = (case["rule_id"], mode)
    return records, expected


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--hayabusa", type=Path, required=True, help="4.1.0 binary beside bundled rules and config")
    p.add_argument("--output", type=Path, required=True, help="new evidence directory")
    args = p.parse_args()
    binary = args.hayabusa.resolve(strict=True)
    version = subprocess.check_output([str(binary), "dfir-timeline", "--help"], text=True)
    if "Hayabusa v4.1.0 " not in version.splitlines()[0]:
        raise ValueError(f"Expected Hayabusa 4.1.0, got {version!r}")
    cases = json.loads(METADATA.with_name("replay.json").read_text())
    with METADATA.with_name("coverage.csv").open(encoding="utf-8", newline="") as stream:
        ledger = list(csv.DictReader(stream))
    if [r["rule_id"] for r in cases] != [r["rule_id"] for r in ledger]:
        raise ValueError("Replay IDs differ from the selected roster")
    for row in ledger:
        path = binary.parent / "rules" / row["rule_path"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != row["rule_sha256"]:
            raise ValueError(f"Pinned rule differs: {path}")
    out = args.output.resolve()
    out.mkdir(exist_ok=False, parents=True)
    records, expected = make_records(cases)
    events = out / "synthetic.jsonl"
    events.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    alerts = out / "alerts.csv"
    command = [str(binary), "dfir-timeline", "-J", "-f", str(events), "-o", str(alerts),
               "-m", "low", "-p", "all-field-info", "--no-wizard"]
    with (out/"detector.log").open("w", encoding="utf-8") as log:
        subprocess.run(command, cwd=binary.parent, stdout=log, stderr=subprocess.STDOUT, check=True)
    with alerts.open(encoding="utf-8-sig", newline="") as stream:
        matches = {(int(r["RecordID"]), r["RuleID"].lower()) for r in csv.DictReader(stream) if r["RecordID"].isdigit()}
    results = [dict(record_id=n, rule_id=key, mode=mode, matched=(n, key) in matches)
               for n, (key, mode) in expected.items()]
    (out/"results.json").write_text(json.dumps(results, indent=2)+"\n", encoding="utf-8")
    errors = [r for r in results if r["matched"] != (r["mode"] == "active")]
    print(f"{len(results)-len(errors)}/{len(results)} synthetic record expectations passed")
    for row in errors:
        print(row)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
