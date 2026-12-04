"""Read and prepare historical twenty-repetition network payloads."""

import json
from pathlib import Path
import shutil
from zipfile import ZIP_DEFLATED, ZipFile

APP = Path(__file__).resolve().parents[1]
RUNTIMES = (
    "msvcrt",
    "ucrt",
    "libstdcxx",
    "libcxx",
    "go-static",
    "go-cgo",
    "rust-msvc-static",
    "rust-msvc-dynamic",
)
CASES = {"uncommon_port", "office_network", "azure_hostname"}


def blocks(total):
    if total < 1:
        raise ValueError("Positive repetition count required")
    return [(start, min(total, start + 19)) for start in range(1, total + 1, 20)]


def prepare(source, destination, first, last):
    if first < 1 or not first <= last < first + 20:
        raise ValueError("Block must contain one to twenty positive repetition IDs")
    with ZipFile(source) as src:
        if sorted(json.loads(src.read("cases.json"))) != sorted(CASES):
            raise ValueError("Expected the three local network qualifications")
        with ZipFile(destination, "x", ZIP_DEFLATED) as dest:
            for member in src.infolist():
                if member.filename != "repetitions.json":
                    with src.open(member) as r, dest.open(member, "w") as w:
                        shutil.copyfileobj(r, w)
            dest.writestr(
                "repetitions.json",
                json.dumps(dict(first=first, count=last - first + 1)),
            )


if __name__ == "__main__":
    raise SystemExit("Use windows-release.py to run the network profile on the single campaign host.")
