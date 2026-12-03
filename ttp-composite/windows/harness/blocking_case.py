"""A single disposable file under the independently verified prevention profile."""
import hashlib
import os
from pathlib import Path
import re
import secrets
import subprocess

ROOT = Path(r"C:\lab\blocking-probe")
VENDOR_SHA256 = "a371980f5893f4ecf3b06b6cde388dc9c6ac2d311b7b5708d61eafa84c5c0b41"
PROFILE_SHA256 = "e9844c4ba1991a1ea918a66c4a1ca44c1da3fe9cfcee3270fc7d91581e2aa700"


def check_blocking(mode, program, work, receipt, execute):
    from check_sensor import inspection
    profile = Path(r"C:\lab\sysmon\config.xml")
    if hashlib.sha256(profile.read_bytes()).hexdigest() != PROFILE_SHA256:
        raise ValueError("The disposable blocking profile is required")
    sensor = profile.with_name("Sysmon64.exe")
    _, active_profile = inspection(subprocess.check_output([str(sensor), "-c"]))
    tool = ROOT / "sdelete64.exe"
    if (active_profile != PROFILE_SHA256 or ROOT.resolve() != ROOT
            or tool.resolve() != tool or hashlib.sha256(tool.read_bytes()).hexdigest() != VENDOR_SHA256):
        raise ValueError("Blocking fixture identity or active sensor configuration mismatch")
    marker = ROOT / "marker.txt"
    content = secrets.token_bytes(8192)
    with marker.open("xb") as stream:
        stream.write(content)
        identity = os.fstat(stream.fileno())
    try:
        if marker.is_symlink() or marker.stat().st_nlink != 1 or not os.path.samestat(identity, marker.stat()):
            raise ValueError("Expected a new single-link regular marker")
        receipt.update(marker_path=str(marker), fixture_actor=str(tool), fixture_sha256=VENDOR_SHA256,
                       profile_sha256=active_profile, marker_before=hashlib.sha256(content).hexdigest())
        execute(program, mode, "blocked_marker", "unused", "unused", work, receipt)
        matches = re.findall(r"^vendor_exit=(-?\d+)$", receipt["stdout"].replace("\r", ""), re.MULTILINE)
        if len(matches) != 1:
            raise ValueError("Missing vendor completion receipt")
        receipt["vendor_exit"] = int(matches[0])
        receipt["marker_after"] = hashlib.sha256(marker.read_bytes()).hexdigest() if marker.exists() else None
        if mode == "control" and (receipt["marker_after"] != receipt["marker_before"]
                                  or "usage: sdelete" not in receipt["stdout"].replace("\x00", "").casefold()):
            raise ValueError("Usage output or unchanged control marker was missing")
    finally:
        if marker.exists() and os.path.samestat(identity, marker.stat()):
            marker.unlink()
