"""Reproduce amendment 03 from the pinned Windows release and amendment-02 roster."""
import argparse
import sys
from zipfile import ZipFile

import select_rules as original
from amendment_01 import csv_bytes

DOCS = original.ROOT / "docs/windows-rule-selection"
PREVIOUS_SHA256 = "699b63c4cd1ce5cc8d2653c3eb93f827f83f046a5ba3f3efb7cbd8c3e94bb7f6"
SEAT = "98aafef9-cf68-98a0-abc1-0a647363e325"
FAMILY = "Process access"
TAG = "attack.t1548.002"
FRAME_FIELDS = ("rule_id", "title", "in_roster", "shares_tag", "eligible", "rule_sha256")


def reproduce(path):
    import yaml

    if original.sha256(path.read_bytes()) != original.ARCHIVE_SHA256:
        raise ValueError("Unexpected Hayabusa release")
    previous = original.read_pinned_csv(DOCS / "amendment-02/implementation-roster.csv", PREVIOUS_SHA256)
    inventory = original.read_pinned_csv(original.INVENTORY, original.INVENTORY_SHA256)
    metadata = original.read_pinned_csv(original.METADATA, original.METADATA_SHA256)
    members = original.make_frame(inventory, metadata)[FAMILY]
    assigned = {r[key] for r in previous for key in ("sampled_rule_id", "implementation_rule_id")}
    frame = []
    with ZipFile(path) as archive:
        for row in sorted(members, key=lambda r: r["rule_id"]):
            raw = archive.read("rules/" + row["path"])
            if original.sha256(raw) != row["sha256"]:
                raise ValueError(f"Rule digest mismatch for {row['rule_id']}")
            doc, = [d for d in yaml.safe_load_all(raw) if d and d.get("id") == row["rule_id"]]
            tagged = TAG in {tag.lower() for tag in doc.get("tags", [])}
            in_roster = row["rule_id"] in assigned
            frame.append(dict(rule_id=row["rule_id"], title=row["title"], in_roster=in_roster,
                              shares_tag=tagged, eligible=tagged and not in_roster, rule_sha256=row["sha256"]))
    choices = [r for r in frame if r["eligible"]]
    if len(choices) != 1:
        raise ValueError(f"Expected a unique same-family, same-sub-technique replacement, found {len(choices)}")
    seat, = [r for r in previous if r["implementation_rule_id"] == SEAT]
    seat.update(implementation_rule_id=choices[0]["rule_id"], implementation_title=choices[0]["title"])
    return frame, previous


if __name__ == "__main__":
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--frame", action="store_true")
    args = parser.parse_args()
    frame, roster = reproduce(args.archive)
    sys.stdout.buffer.write(csv_bytes(frame, FRAME_FIELDS) if args.frame else csv_bytes(roster, roster[0].keys()))
