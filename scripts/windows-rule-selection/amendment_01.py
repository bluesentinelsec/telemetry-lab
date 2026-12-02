"""Reproduce the one authorized replacement for the external Dropbox dependency."""
import argparse
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

import select_rules as original

DIRECTORY = original.ROOT / "docs/windows-rule-selection/amendment-01"
RANK_FIELDS = ("rank", "rule_id", "title", "digest")
ROSTER_FIELDS = ("family", "rule_id", "title", "draw", "rank", "digest")


def derive(frame, original_rows, record):
    family = record["family"]
    prior = [row for row in original_rows if row["selected"]]
    previous_ids = {row["rule_id"] for row in prior if row["family"] == family}
    family_rows = {r["rule_id"]: r for r in original_rows if r["family"] == family}
    if len(frame) != len(family_rows) or {r["rule_id"] for r in frame} != family_rows.keys():
        raise ValueError("Replacement frame must cover every original family member exactly once")
    if {r["rule_id"] for r in frame if r["decision"] == "original-selection"} != previous_ids:
        raise ValueError("The original selections must all be reserved")
    if record["original_rule_id"] not in previous_ids or record["seed"] == original.SEED:
        raise ValueError("Invalid excluded rule or reused seed")
    ranked = []
    for r in frame:
        if r["title"] != family_rows[r["rule_id"]]["title"]:
            raise ValueError("Replacement title differs from the pinned inventory")
        if r["decision"] not in {"original-selection", "external-destination", "eligible"}:
            raise ValueError("Unknown eligibility decision")
        if r["decision"] == "eligible":
            data = (record["seed"] + "|" + r["rule_id"].lower()).encode("utf-8")
            ranked.append(dict(rule_id=r["rule_id"], title=r["title"], digest=hashlib.sha256(data).hexdigest()))
    ranked.sort(key=lambda r: (r["digest"], r["rule_id"]))
    if not ranked:
        raise ValueError("No remaining eligible replacement")
    for rank, row in enumerate(ranked, 1):
        row["rank"] = rank
    roster = []
    for row in prior:
        if row["rule_id"] == record["original_rule_id"]:
            roster.append(dict(family=family, draw="amendment-01", **ranked[0]))
        else:
            roster.append({k: row[k] for k in ROSTER_FIELDS if k != "draw"} | {"draw": "original"})
    return ranked, roster


def csv_bytes(rows, fields):
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def reproduce():
    record = json.loads((DIRECTORY / "draw.json").read_text(encoding="utf-8"))
    frame = original.read_pinned_csv(DIRECTORY / "frame.csv", record["frame_sha256"])
    inventory = original.read_pinned_csv(original.INVENTORY, original.INVENTORY_SHA256)
    metadata = original.read_pinned_csv(original.METADATA, original.METADATA_SHA256)
    originals = list(original.rank_rules(original.make_frame(inventory, metadata), original.BUDGET))
    return derive(frame, originals, record)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ranking", action="store_true", help="emit all eligible replacement ranks")
    opts = parser.parse_args()
    ranked, roster = reproduce()
    sys.stdout.buffer.write(csv_bytes(ranked, RANK_FIELDS) if opts.ranking else csv_bytes(roster, ROSTER_FIELDS))
