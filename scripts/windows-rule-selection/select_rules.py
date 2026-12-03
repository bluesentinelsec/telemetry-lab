"""Reproduce the stratified Windows rule draw from the pinned Hayabusa 4.1.0 corpus."""

import argparse
import csv
import hashlib
import io
import sys
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
INVENTORY = ROOT / "ttp-composite/windows/harness/rule-inventory.csv"
METADATA = ROOT / "docs/windows-rule-selection/event-metadata.csv"
METADATA_SHA256 = "c4dfb38f5a08858780551776b54658ef5ecce58c384e1e53402296857a7f1b60"
INVENTORY_SHA256 = "ada9f35a9e2c179f05f84f842fe73f01d1e45f64f171b3328eb218c82f564035"
ARCHIVE_SHA256 = "4d304cc5baaa750ed08cc24b7b89c58ea058740c7e344502d7b82554637543a8"
SEED = "b63c4fff8dcf47a372a1c39c385a037c367c2fc3dae6575ad3ef4af9b1f2e445"
BUDGET = 56
SYSMON = "Microsoft-Windows-Sysmon/Operational"
FAMILIES = {
    "Process creation": {1}, "Timestamp change": {2}, "Network connection": {3},
    "Driver load": {6}, "Image load": {7}, "Remote thread": {8}, "Raw access": {9},
    "Process access": {10}, "File creation": {11}, "Registry": {12, 13, 14},
    "Alternate stream": {15}, "Named pipe": {17, 18}, "WMI": {19, 20, 21},
    "DNS": {22}, "File deletion": {23, 26}, "Clipboard": {24},
    "Process tampering": {25}, "Blocking": {27, 28}, "Executable detection": {29},
}
OTHER = "Other/mixed/unspecified event IDs"
OUTPUT_FIELDS = ("family", "family_size", "quota", "rank", "selected", "rule_id", "title", "digest")


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def read_pinned_csv(path, checksum):
    raw = path.read_bytes()
    if sha256(raw) != checksum:
        raise ValueError(f"Pinned {path.name} checksum mismatch")
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))


def candidates(inventory):
    return [r for r in inventory if r["origin"] == "sigma" and r["static_scope_eligible"] == "True"]


def references(node, fields):
    """Collect literal Channel and EventID values, including alternatives and filters."""
    if isinstance(node, list):
        for child in node:
            references(child, fields)
    elif isinstance(node, dict):
        for key, value in node.items():
            field = key.split("|")[0]
            if field in fields:
                values = value if isinstance(value, list) else [value]
                fields[field].update(str(item) for item in values)
            else:
                references(value, fields)


def archive_metadata(path, inventory):
    import yaml  # Only needed to audit the vendored metadata against upstream YAML.

    if sha256(path.read_bytes()) != ARCHIVE_SHA256:
        raise ValueError("Hayabusa 4.1.0 archive checksum mismatch")
    metadata = []
    with ZipFile(path) as archive:
        for row in candidates(inventory):
            raw = archive.read("rules/" + row["path"])
            if sha256(raw) != row["sha256"]:
                raise ValueError(f"Rule checksum mismatch: {row['path']}")
            docs = [doc for doc in yaml.safe_load_all(raw) if doc and doc.get("id") == row["rule_id"]]
            if len(docs) != 1:
                raise ValueError(f"Expected one document for {row['rule_id']}")
            fields = {"EventID": set(), "Channel": set()}
            references(docs[0]["detection"], fields)
            metadata.append(dict(rule_id=row["rule_id"], channels="|".join(sorted(fields["Channel"])),
                                 event_ids="|".join(sorted(fields["EventID"]))))
    return sorted(metadata, key=lambda r: r["rule_id"])


def event_family(event_ids):
    tokens = event_ids.split("|")
    if all(token.isdecimal() for token in tokens):
        ids = {int(token) for token in tokens}
        for family, members in FAMILIES.items():
            if ids <= members:
                return family
    return OTHER


def make_frame(inventory, metadata):
    by_id = {row["rule_id"]: row for row in metadata}
    eligible = candidates(inventory)
    ids = {row["rule_id"] for row in eligible}
    if len(by_id) != len(metadata) or len(ids) != len(eligible) or ids != by_id.keys():
        raise ValueError("Metadata must match each eligible Sigma ID exactly once")
    frame = defaultdict(list)
    for rule in eligible:
        row = by_id[rule["rule_id"]]
        if row["channels"] == SYSMON:
            frame[event_family(row["event_ids"])].append(rule)
    return frame


def quotas(sizes, budget):
    seats = {family: min(2, size) for family, size in sizes.items()}
    remaining = budget - sum(seats.values())
    capacity = sum(sizes.values()) - sum(seats.values())
    if not 0 <= remaining <= capacity:
        raise ValueError("Budget outside family floors and total population")
    if remaining == 0:
        return seats
    remainders = {}
    for family, size in sizes.items():
        extra, remainders[family] = divmod(remaining * (size - seats[family]), capacity)
        seats[family] += extra
    order = sorted(sizes, key=lambda family: (-remainders[family], family))
    for family in order[:budget - sum(seats.values())]:
        seats[family] += 1
    return seats


def rank_family(rules, seed):
    ranked = []
    for rule in rules:
        rule_id = rule["rule_id"].lower()
        digest = sha256(f"{seed}|{rule_id}".encode("utf-8"))
        ranked.append((digest, rule_id, rule["title"]))
    return sorted(ranked)


def rank_rules(frame, budget):
    seats = quotas({family: len(rules) for family, rules in frame.items()}, budget)
    for family in sorted(frame):
        ranked = rank_family(frame[family], SEED)
        for rank, (digest, rule_id, title) in enumerate(ranked, start=1):
            yield dict(family=family, family_size=len(ranked), quota=seats[family], rank=rank,
                       selected=rank <= seats[family], rule_id=rule_id, title=title, digest=digest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--all", action="store_true", help="include every eligible rule with its rank")
    parser.add_argument("--verify-archive", type=Path, metavar="ZIP",
                        help="also reconstruct and check the event metadata from the original archive (PyYAML)")
    args = parser.parse_args()
    inventory = read_pinned_csv(INVENTORY, INVENTORY_SHA256)
    metadata = read_pinned_csv(METADATA, METADATA_SHA256)
    if args.verify_archive:
        verified = archive_metadata(args.verify_archive, inventory)
        if verified != sorted(metadata, key=lambda r: r["rule_id"]):
            raise ValueError("Stored event metadata differs from the pinned Hayabusa archive")
    frame = make_frame(inventory, metadata)
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, OUTPUT_FIELDS, lineterminator="\n")
    writer.writeheader()
    for row in rank_rules(frame, BUDGET):
        if args.all or row["selected"]:
            writer.writerow(row)
    sys.stdout.buffer.write(output.getvalue().encode("utf-8"))


if __name__ == "__main__":
    main()
