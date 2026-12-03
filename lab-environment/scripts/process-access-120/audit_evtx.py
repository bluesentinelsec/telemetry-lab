"""Verify the recorded parent-child query and selected alerts from the archived EVTX."""
import argparse
import csv
import hashlib
import json
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from pathlib import Path
from xml.etree import ElementTree

from evtx import PyEvtxParser

from evaluate import CHANNEL, RULE


def audit(directory, mode):
    receipt = json.loads((directory / f"{mode}-process.json").read_text(encoding="utf-8-sig"))
    raw = directory / f"{mode}.evtx"
    starts = {}
    accesses = {}
    for record in PyEvtxParser(str(raw)).records():
        event = ElementTree.fromstring(record["data"])
        system = event.find("{*}System")
        if (system.findtext("{*}Channel") != CHANNEL or
                system.find("{*}Provider").get("Name") != "Microsoft-Windows-Sysmon"):
            raise ValueError("Unexpected raw event source")
        eid = int(system.findtext("{*}EventID"))
        if eid not in (1, 10):
            continue
        rid = int(system.findtext("{*}EventRecordID"))
        fields = {f.get("Name").lower(): (f.text or "").lower() for f in event.findall("{*}EventData/{*}Data")}
        if eid == 1:
            starts[rid] = fields
        else:
            accesses[rid] = fields

    def identify(role, pid):
        key = "sha256=" + receipt["sha256"].lower()
        match, = [(rid, e) for rid, e in starts.items() if e["image"] == receipt[role].lower()
                  and e["processid"] == str(receipt[pid]) and key in e["hashes"].split(",")]
        return match

    root_id, root = identify("source", "pid")
    child_id, child = identify("target", "child_pid")
    if receipt["exit_code"] or child["parentprocessguid"] != root["processguid"]:
        raise ValueError("Failed process or child identity mismatch")
    pair = {n: int(e["grantedaccess"], 16) for n, e in accesses.items()
            if e["sourceprocessguid"] == root["processguid"] and e["targetprocessguid"] == child["processguid"]
            and e["sourceimage"] == root["image"] and e["targetimage"] == child["image"]}
    with (directory / f"{mode}-alerts.csv").open(encoding="utf-8-sig", newline="") as stream:
        selected = {int(row["RecordID"]) for row in csv.DictReader(stream) if row["RuleID"].lower() == RULE
                    and row["EventID"] == "10" and row["Channel"] in (CHANNEL, "Sysmon")}
    verdict = json.loads((directory / "verdict.json").read_text())[mode]
    if (root_id != verdict["root_event1"] or child_id != verdict["child_event1"]
            or sorted(pair) != verdict["pair_event10"] or sorted(selected) != verdict["selected_alerts"]
            or sorted(pair.keys() & selected) != verdict["attributable_alerts"]):
        raise ValueError("Raw evidence differs from the qualification record")
    queries = sorted(n for n, mask in pair.items() if mask == 0x1000)
    return dict(runtime=directory.name, mode=mode, source_event1=root_id, child_event1=child_id,
                pair_event10=sorted(pair), query_only_event10=queries, selected_alerts=sorted(selected),
                query_only_alerts=sorted(selected.intersection(queries)), evtx_sha256=hashlib.sha256(raw.read_bytes()).hexdigest())


def extract_trial(archive_path, runtime, folder):
    with ZipFile(archive_path) as archive:
        names = {name.replace("\\", "/"): name for name in archive.namelist()}
        if len(names) != len(archive.namelist()) or archive.read(names["status.txt"]).strip() != b"completed":
            raise ValueError(f"{runtime} archive is ambiguous or incomplete")
        files = ["fixture.json", "verdict.json", "build-manifest.json"]
        for mode in ("control", "active"):
            files.extend([mode + ".evtx", mode + "-alerts.csv", mode + "-process.json"])
        folder.mkdir()
        for name in files:
            (folder / name).write_bytes(archive.read(names[f"{runtime}/{name}"]))


def summarize(directory, workspace):
    rows = []
    expected = {"msvcrt", "ucrt", "libcxx", "libstdcxx", "go-cgo", "go-static",
                "rust-msvc-dynamic", "rust-msvc-static"}
    for runtime in sorted(expected):
        archive = directory / runtime / "evidence.zip"
        folder = workspace / runtime
        extract_trial(archive, runtime, folder)
        control, active = [audit(folder, m) for m in ("control", "active")]
        fixture = json.loads((folder / "fixture.json").read_text(encoding="utf-8-sig"))
        verdict = json.loads((folder / "verdict.json").read_text())
        manifest = json.loads((folder / "build-manifest.json").read_text(encoding="utf-8-sig"))
        program, = [p for p in manifest["programs"] if p["case_id"] == "local_image_query"]
        sha = program["sha256"].lower()
        source = r"C:\Windows\System32\CustomShellHost.exe".lower()
        for mode, name in (("active", "DavWWWRoot"), ("control", "control")):
            target = rf"C:\lab\fixtures\access120\{name}\route.exe".lower()
            if (verdict[mode]["sha256"].lower() != sha or verdict[mode]["target"].lower() != target
                    or verdict[mode]["source"].lower() != source):
                raise ValueError(f"{runtime}/{mode} build or fixture identity differs")
        if (fixture["source_role"] != "approved-transient" or fixture["target_origin"] != "local disk"
                or fixture["sha256"].lower() != sha or fixture["image"].lower() != source
                or manifest["runtime"] != runtime):
            raise ValueError(f"{runtime} fixture or build receipt differs")
        alarm_qualified = (verdict["pilot_qualified"] and bool(active["query_only_alerts"]) and
                     bool(control["query_only_event10"]) and not control["selected_alerts"] and
                     not verdict["control"]["cohort_alerts"])
        removed = fixture["source_removed"] is True
        def ids(records):
            return " ".join(map(str, records))
        rows.append(dict(runtime=runtime, qualified=alarm_qualified and removed, alarm_qualified=alarm_qualified,
                         source_removed=removed, program_sha256=sha,
                         archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
                         control_query_ids=ids(control["query_only_event10"]),
                         control_selected_count=len(control["selected_alerts"]),
                         control_cohort_count=len(verdict["control"]["cohort_alerts"]),
                         active_pair_ids=ids(active["pair_event10"]),
                         active_query_ids=ids(active["query_only_event10"]),
                         active_selected_ids=ids(active["selected_alerts"]),
                         active_query_alert_ids=ids(active["query_only_alerts"]),
                         control_evtx_sha256=control["evtx_sha256"], active_evtx_sha256=active["evtx_sha256"]))
    writer = csv.DictWriter(sys.stdout, fieldnames=rows[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return all(r["qualified"] for r in rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="one runtime, or the extracted archive root with --summary")
    parser.add_argument("--summary", action="store_true", help="audit all eight builds and print a CSV")
    args = parser.parse_args()
    if args.summary:
        with TemporaryDirectory() as workspace:
            sys.exit(0 if summarize(args.directory, Path(workspace)) else 1)
    print(json.dumps([audit(args.directory, mode) for mode in ("control", "active")], indent=2))
