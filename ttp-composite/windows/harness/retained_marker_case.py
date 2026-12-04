"""Check the retained file identity on both sides of the measured child launch."""
import hashlib
import os
import time
from uuid import uuid4
from pathlib import Path

ROOT = Path(r"C:\lab\study-probes")


def archive_fixture_link(source, destination, identity):
    if not os.path.samestat(identity, source.stat()):
        raise ValueError("Unexpected retained fixture identity")
    for retry in range(51):
        try:
            source.rename(destination)
            break
        except PermissionError as error:
            if retry == 50 or getattr(error, "winerror", None) not in (5, 32):
                raise
            time.sleep(0.1)
    if source.exists() or not os.path.samestat(identity, destination.stat()):
        raise ValueError("Fixture archive postcondition failed")


def check_marker(mode, program, work, receipt, execute):
    backing = ROOT / "RetainedMarker.exe"
    marker = ROOT / "DailyMarker.exe"
    digest = (ROOT / "retained.sha256").read_text().strip().lower()
    template = ROOT / "RetainedMarker.template.exe"
    original = template.read_bytes()
    if hashlib.sha256(original).hexdigest() != digest:
        raise ValueError("Installed template digest mismatch")
    archive = ROOT / "retained-attempts"
    archive.mkdir(exist_ok=True)
    saved = archive / (uuid4().hex + ".exe")
    with backing.open("xb") as stream:
        stream.write(original)
        stream.flush()
        before = os.fstat(stream.fileno())
    created_link = False
    try:
        if before.st_nlink != 1:
            raise ValueError("Expected a unique per-attempt backing file")
        os.link(backing, marker)
        created_link = True
        if not marker.samefile(backing) or marker.stat().st_nlink != 2:
            raise ValueError("Fixture hard link has the wrong identity")
        actor = marker if mode == "active" else backing
        receipt.update(marker_path=str(marker), fixture_actor=str(actor), fixture_sha256=digest,
                       retained_path=str(saved), backing_file_id=str(before.st_ino))
        execute(program, mode, "retained_marker", "unused", "unused", work, receipt)
        after = backing.stat()
        receipt["backing_links_after"] = after.st_nlink
        if (marker.exists() or not os.path.samestat(before, after)
                or hashlib.sha256(backing.read_bytes()).hexdigest() != digest):
            raise ValueError("Marker release or retained identity mismatch")
    finally:
        # A failed control can leave both names alive even after a successful
        # unlink request to the storage filter. Retire both owned names by
        # identity while preserving the failed attempt and its original result.
        if created_link and marker.exists():
            archive_fixture_link(marker, saved.with_suffix(".alias"), before)
        archive_fixture_link(backing, saved, before)
        if hashlib.sha256(saved.read_bytes()).hexdigest() != digest:
            raise ValueError("Archived backing digest mismatch")
