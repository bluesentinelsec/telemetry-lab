"""Reproduce the single seeded replacement of the EditionUpgradeManager working case."""
import argparse
import json
import re
import sys

import select_rules as original
from amendment_01 import csv_bytes, RANK_FIELDS

DOCS = original.ROOT / "docs/windows-rule-selection"
DIRECTORY = DOCS / "amendment-04"
PRIOR_ROSTER = DOCS / "amendment-03/implementation-roster.csv"
PRIOR_SHA = "bf5cb695e395e1549e2fa3cd9546bba61d2f3072588a5ef244927d12ba88dde7"
OUTGOING = "802d822e-40ea-c4d1-273d-32cc37aa88cb"
FAMILY = "Process access"
FRAME_FIELDS = ("rule_id", "title", "decision")


def inputs():
    roster = original.read_pinned_csv(PRIOR_ROSTER, PRIOR_SHA)
    inventory = original.read_pinned_csv(original.INVENTORY, original.INVENTORY_SHA256)
    metadata = original.read_pinned_csv(original.METADATA, original.METADATA_SHA256)
    members = original.make_frame(inventory, metadata)[FAMILY]
    assigned = {r[key] for r in roster for key in ("sampled_rule_id", "implementation_rule_id")}
    frame = []
    for rule in sorted(members, key=lambda r: r["rule_id"]):
        uid = rule["rule_id"]
        decision = "eligible"
        if uid == OUTGOING:
            decision = "outgoing-case"
        elif uid in assigned:
            decision = "reserved-sampled-id"
        frame.append(dict(rule_id=uid, title=rule["title"], decision=decision))
    return roster, frame


def reproduce():
    record = json.loads((DIRECTORY / "draw.json").read_text())
    roster, frame = inputs()
    published = original.read_pinned_csv(DIRECTORY / "frame.csv", record["frame_sha256"])
    if frame != published:
        raise ValueError("Published frame differs from the pinned corpus and prior roster")
    seed = record["seed"]
    if not re.fullmatch("[0-9a-f]{64}", seed):
        raise ValueError("Expected a lowercase hexadecimal 32-byte seed")
    eligible = [r for r in frame if r["decision"] == "eligible"]
    ranked = [dict(rank=i, rule_id=uid, title=title, digest=digest)
              for i, (digest, uid, title) in enumerate(original.rank_family(eligible, seed), start=1)]
    seat, = [r for r in roster if r["implementation_rule_id"] == OUTGOING and r["family"] == FAMILY]
    seat.update(implementation_rule_id=ranked[0]["rule_id"], implementation_title=ranked[0]["title"])
    return ranked, roster


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--frame", action="store_true")
    mode.add_argument("--ranking", action="store_true")
    opts = parser.parse_args()
    if opts.frame:
        _, frame = inputs()
        sys.stdout.buffer.write(csv_bytes(frame, FRAME_FIELDS))
    else:
        ranking, roster = reproduce()
        sys.stdout.buffer.write(csv_bytes(ranking, RANK_FIELDS) if opts.ranking else csv_bytes(roster, roster[0].keys()))
