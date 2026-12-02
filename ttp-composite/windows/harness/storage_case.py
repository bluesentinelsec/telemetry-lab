"""Own one attachment of the CDK scratch VHD and verify the read-only receipt."""
import hashlib
import os
from pathlib import Path
import subprocess


def fixture(action):
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    result = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-File",
                             r"C:\lab\study-probes\storage.ps1", "-Action", action],
                            text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(f"Scratch fixture {action}: {result.stderr.strip()}")
    return result.stdout.strip()


def check_storage(mode, program, stack, work, receipt, execute):
    reference = Path(os.environ["ProgramFiles"]) / "TelemetryLabReadProbe/reference.bin"
    before = reference.read_bytes()
    device = fixture("Mount")
    stack.callback(fixture, "Dismount")
    if len(before) != 4096 or not device.lower().startswith("\\device\\harddisk"):
        raise ValueError("Unexpected scratch device identity")
    receipt.update(scratch_device=device, marker_sha256=hashlib.sha256(before).hexdigest())
    execute(program, mode, "scratch_read", "unused", "unused", work, receipt)
    if receipt["stdout"].strip() != "matched" or reference.read_bytes() != before:
        raise ValueError("Scratch device readback failed")
