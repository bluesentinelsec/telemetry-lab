"""Validate a full runtime qualification while retaining genuine detection misses."""
import sys
from pathlib import Path
from analyze import analyze, read_json


def validate(folder):
    result = analyze(folder)
    cases = read_json(Path(__file__).with_name("selection.json"))["candidates"]
    expected = {(r["case_id"], mode) for r in cases for mode in ("active", "control")}
    rows = result["attempts"]
    return (result["healthy"] and len(rows) == len(expected)
            and {(r["case_id"], r["mode"]) for r in rows} == expected
            and all(r["valid"] and r["outcome"] in {"alert", "valid-miss", "control-pass"} for r in rows))


if __name__ == "__main__":
    raise SystemExit(0 if validate(Path(sys.argv[1])) else 1)
