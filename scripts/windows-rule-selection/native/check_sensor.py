"""Verify the active Sysmon configuration using the sensor's Unicode byte stream."""
import hashlib
import re
import subprocess
import sys
from pathlib import Path


def inspection(raw):
    # Sysmon 15.22 writes UTF-16LE when its stdout is a pipe on Windows.
    text = raw.decode("utf-16-le").lstrip("\ufeff")
    hashes = re.findall(r"(?im)^\s*- Config hash:\s*SHA256=([0-9a-f]{64})[ \t]*\r?$", text)
    if len(hashes) != 1:
        raise ValueError("Expected one Sysmon configuration SHA-256")
    return text, hashes[0].lower()


if __name__ == "__main__":
    sensor, profile, output = map(Path, sys.argv[1:])
    raw = subprocess.check_output([str(sensor), "-c"])
    text, active = inspection(raw)
    output.write_text(text, encoding="utf-8")
    if active != hashlib.sha256(profile.read_bytes()).hexdigest():
        raise SystemExit("Active Sysmon configuration hash differs from the study profile")
