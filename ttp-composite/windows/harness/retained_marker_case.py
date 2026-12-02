"""Check the retained file identity on both sides of the measured child launch."""
import hashlib
import os
from pathlib import Path

ROOT = Path(r"C:\lab\study-probes")


def check_marker(mode, program, work, receipt, execute):
    backing = ROOT / "RetainedMarker.exe"
    marker = ROOT / "DailyMarker.exe"
    digest = (ROOT / "retained.sha256").read_text().strip().lower()
    before = backing.stat()
    if before.st_nlink != 1 or hashlib.sha256(backing.read_bytes()).hexdigest() != digest:
        raise ValueError("Expected the original unaliased fixture")
    os.link(backing, marker)
    try:
        if not marker.samefile(backing) or marker.stat().st_nlink != 2:
            raise ValueError("Fixture hard link has the wrong identity")
        actor = marker if mode == "active" else backing
        receipt.update(marker_path=str(marker), fixture_actor=str(actor), fixture_sha256=digest)
        execute(program, mode, "retained_marker", "unused", "unused", work, receipt)
        after = backing.stat()
        if (marker.exists() or after.st_nlink != 1 or not os.path.samestat(before, after)
                or hashlib.sha256(backing.read_bytes()).hexdigest() != digest):
            raise ValueError("Marker release or retained identity mismatch")
    finally:
        if marker.exists() and marker.samefile(backing):
            marker.unlink()
