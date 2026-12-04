"""Attribute the stock detector output to the local parent/child query in each mode."""
import csv
import json
from pathlib import Path
import sys
from xml.etree import ElementTree

RULE = "a326b83d-b560-be08-8200-0f2cd7ab7ac7"
CHANNEL = "Microsoft-Windows-Sysmon/Operational"
NS = "{http://schemas.microsoft.com/win/2004/08/events/event}"


def read_events(path):
    events = []
    for node in ElementTree.parse(path).getroot():
        system = node.find(NS + "System")
        if (system.findtext(NS + "Channel") != CHANNEL or
                system.find(NS + "Provider").get("Name") != "Microsoft-Windows-Sysmon"):
            raise ValueError("Unexpected event source")
        data = {e.get("Name"): e.text or "" for e in node.findall(f"{NS}EventData/{NS}Data")}
        events.append((int(system.findtext(NS + "EventID")), int(system.findtext(NS + "EventRecordID")), data))
    return events


def evaluate(directory, mode, cohort):
    receipt = json.loads((directory / f"{mode}-process.json").read_text(encoding="utf-8-sig"))
    if receipt["exit_code"] != 0:
        raise ValueError(f"{mode} process query failed")
    events = read_events(directory / f"{mode}.xml")

    def identify(pid, path):
        matches = [(rid, e) for kind, rid, e in events if kind == 1 and e["ProcessId"] == str(pid)
                   and e["Image"].casefold() == path.casefold() and
                   ("SHA256=" + receipt["sha256"].upper()) in e["Hashes"].upper().split(",")]
        if len(matches) != 1:
            raise ValueError(f"{mode} expected exactly one matching process creation for {path}")
        return matches[0]

    root_record, root = identify(receipt["pid"], receipt["source"])
    child_record, child = identify(receipt["child_pid"], receipt["target"])
    parent_guid, child_guid = root["ProcessGuid"].lower(), child["ProcessGuid"].lower()
    if child["ParentProcessGuid"].lower() != parent_guid:
        raise ValueError(f"{mode} child lineage mismatch")
    owned = {rid for typ, rid, data in events if typ == 10
             and data["SourceProcessGUID"].lower() == parent_guid
             and data["TargetProcessGUID"].lower() == child_guid
             and data["SourceImage"].casefold() == receipt["source"].casefold()
             and data["TargetImage"].casefold() == receipt["target"].casefold()}
    if not owned:
        raise ValueError(f"{mode} has no attributable parent/child Event 10")
    tree_records = {rid for _, rid, data in events if any(
        data.get(key, "").lower() in {parent_guid, child_guid}
        for key in ("ProcessGuid", "SourceProcessGUID", "TargetProcessGUID"))}
    with (directory / f"{mode}-alerts.csv").open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not {"RuleID", "RecordID", "Channel", "EventID"}.issubset(reader.fieldnames or []):
            raise ValueError("Unexpected detector CSV format")
        rows = [r for r in reader if r["Channel"] in ("Sysmon", CHANNEL)]
    selected = {int(r["RecordID"]) for r in rows if r["RuleID"].lower() == RULE and r["EventID"] == "10"}
    cohort_alerts = sorted({(r["RuleID"].lower(), int(r["RecordID"])) for r in rows
                            if r["RuleID"].lower() in cohort and int(r["RecordID"]) in tree_records})
    return dict(source=receipt["source"], target=receipt["target"], sha256=receipt["sha256"],
                root_event1=root_record, child_event1=child_record, source_guid=parent_guid, target_guid=child_guid,
                pair_event10=sorted(owned), selected_alerts=sorted(selected),
                attributable_alerts=sorted(owned & selected), cohort_alerts=cohort_alerts)


def main(directory, roster, mode=None):
    with roster.open(newline="") as stream:
        cohort = {r[col] for r in csv.DictReader(stream) for col in ("sampled_rule_id", "implementation_rule_id")}
    if mode is not None:
        if mode not in {'active', 'control'}:
            raise ValueError('Unknown trial mode')
        result = evaluate(directory, mode, cohort)
        (directory / 'verdict.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        return
    control, active = [evaluate(directory, m, cohort) for m in ("control", "active")]
    cohort_clean = not control["cohort_alerts"]
    if active["sha256"] != control["sha256"] or active["source"] != control["source"]:
        raise ValueError("Source binary or path differed between modes")
    result = dict(pilot_qualified=bool(active["attributable_alerts"]) and not control["selected_alerts"] and cohort_clean,
                  control=control, active=active)
    (directory / "verdict.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:])
