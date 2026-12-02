"""Join behavior receipts to actual Sysmon/Hayabusa events for a one-pass qualification."""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

from run_native import FILES, LEDGER, ROOT, SYSTEM

sys.path.insert(0, str(ROOT / "ttp-composite/windows/harness"))
from analyze import evaluate


def report(folder):
    def read(name):
        return json.loads((folder / name).read_text(encoding="utf-8-sig"))
    inventory = read("inventory.json")
    events = read("joins.json")
    attempts = [json.loads(s) for s in (folder/"behavior.jsonl").read_text(encoding="utf-8").splitlines()]
    with (folder/"alerts.csv").open(encoding="utf-8-sig", newline="") as f:
        alerts = list(csv.DictReader(f))
    with LEDGER.open(encoding="utf-8", newline="") as f:
        keys = {r["case_id"]: r["rule_id"] for r in csv.DictReader(f) if r["route"] == "native"}
    expected = Counter((case, mode) for case in FILES.keys() | SYSTEM for mode in ("active", "control"))
    if Counter((a["case_id"], a["mode"]) for a in attempts) != expected:
        raise ValueError("Unexpected qualification slots")
    if any(keys[a["case_id"]] != a["rule_id"] for a in attempts):
        raise ValueError("Receipt IDs differ from the roster")
    results = []
    for a in attempts:
        if not a["behavior_ok"]:
            results.append(dict(case_id=a["case_id"], mode=a["mode"], rule_id=a["rule_id"],
                                valid=False, outcome="behavior-failed"))
            continue
        attempt = dict(a, runtime=inventory["runtime"], sha256=inventory["binary_sha256"].lower(),
                       staged_sha256=a["executable_sha256"], process=a)
        result = evaluate(attempt, events, alerts, healthy=inventory["sensor_errors_or_changes"] == 0)
        terminated = any(e["event_id"] == 5 and e["fields"].get("ProcessGuid") in result["process_guids"]
                         for e in events)
        if not terminated:
            result.update(valid=False, outcome="incomplete-process-lifetime")
        results.append(result)
    (folder/"results.json").write_text(json.dumps(results, indent=2)+"\n", encoding="utf-8")
    counts = Counter(r["outcome"] for r in results)
    print(inventory["runtime"], dict(counts))
    return all(r["valid"] for r in results)


if __name__ == "__main__":
    raise SystemExit(int(not report(Path(sys.argv[1]))))
