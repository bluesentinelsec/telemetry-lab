"""Stage a unique copy of the CDK-qualified inbox driver for one measured service start."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time

SERVICE = "TelemetryLabDriver93"
BEEP_SHA256 = "98cdbd998cf136fbbb9ecce829717b917374d0af20780bfd02767303c2756d85"


def sc(*args):
    binary = Path(os.environ["SystemRoot"]) / "System32/sc.exe"
    return subprocess.run([binary, *args], capture_output=True, text=True, check=True).stdout


def driver_state():
    state = re.search(r"STATE\s*:\s*(\d+)", sc("query", SERVICE))
    if not state:
        raise ValueError("Cannot read fixture driver service state")
    return int(state[1])


def unregister():
    try:
        if driver_state() != 1:  # SERVICE_STOPPED
            sc("stop", SERVICE)
            deadline = time.monotonic() + 15
            while driver_state() != 1:
                if time.monotonic() >= deadline:
                    raise TimeoutError("Fixture driver did not unload")
                time.sleep(0.1)
    finally:
        sc("delete", SERVICE)


def check_driver(case, mode, program, stack, work, receipt, execute):
    root = Path(os.environ["ProgramFiles"]) / SERVICE
    provenance = json.loads((root / "provenance.json").read_text(encoding="utf-8-sig"))
    source = root / "fixture.sys"
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    if digest != BEEP_SHA256 or digest != provenance["sha256"].lower():
        raise ValueError("CDK-provisioned driver digest mismatch")
    # Sysmon signs asynchronously. Keep the image until teardown on the one-use
    # collection VM; on hosted behavior-only runs, remove it after unloading.
    if "attempt_workspace" in receipt:
        attempt = Path(tempfile.mkdtemp(dir=root))
    else:
        attempt = Path(stack.enter_context(tempfile.TemporaryDirectory(dir=root)))
    temp_path = case == "driver_temp" and mode == "active"
    directory = attempt / ("Temp" if temp_path else "Control")
    directory.mkdir()
    named = case == "driver_name" and mode == "active"
    image = directory / ("SystemInformer.sys" if named else "fixture.sys")
    shutil.copyfile(source, image)
    if hashlib.sha256(image.read_bytes()).hexdigest() != digest:
        raise ValueError("Staged driver digest mismatch")
    # A service-name collision fails before we acquire ownership or arrange deletion.
    sc("create", SERVICE, "type=", "kernel", "start=", "demand", "binPath=", str(image))
    stack.callback(unregister)
    if driver_state() != 1:
        raise ValueError("Fixture service was already running")
    receipt.update(driver_path=str(image), driver_sha256=digest, driver_provenance=provenance)
    execute(program, mode, case, "unused", "unused", work, receipt)
    if driver_state() != 4:  # SERVICE_RUNNING
        raise ValueError("Measured process did not start the fixture driver")
