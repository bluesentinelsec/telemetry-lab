"""Read back a fixed log-only WMI subscription and release its three named objects.

Sysmon sometimes misreports the consumer's creation (a second event 19, no event 20). The
attempt is then rejected and the host retries after a reboot. It is a sensor fault, not a
defect in these cases: see "Known sensor fault: misreported WMI events" in README.md.
"""
import base64
from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
from uuid import uuid4

MARKERS = {"wmi_log_text": "WScript.Shell", "wmi_log_encoded":
           base64.b64encode(b"This program cannot be run in DOS mode").decode("ascii")}


def subscription(action, token):
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    result = subprocess.run([shell, "-NoProfile", "-NonInteractive", "-File",
                             r"C:\lab\study-probes\log-receipt.ps1", action, token],
                            capture_output=True, text=True, timeout=30)
    if result.returncode:
        raise RuntimeError(f"Log consumer {action}: {result.stderr.strip()}")
    return result.stdout.strip()


def check_log(case, mode, program, stack, work, receipt, execute):
    token = uuid4().hex
    marker = MARKERS[case] if mode == "active" else "neutral"
    destination = fr"C:\lab\{marker}-{token}.txt"
    subscription("Before", token)
    stack.callback(subscription, "Release", token)
    receipt.update(consumer_name="TelemetryLog" + token, log_destination=destination)
    execute(program, mode, case, token, "unused", work, receipt)
    observed = subscription("Inspect", token)
    receipt["registration_checked_utc"] = datetime.now(timezone.utc).isoformat()
    if observed != destination or Path(destination).exists():
        raise ValueError("Log consumer destination, binding or idle filter mismatch")
