"""Run one measured Windows program per rule and mode; retain independent behavior receipts."""

import argparse
import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path

from system_cases import SYSTEM, check_system

ROOT = Path(__file__).resolve().parents[3]
LEDGER = ROOT / "docs/windows-rule-selection/coverage.csv"
FILES = {
    "stream_provenance": "carrier.ps1:Zone.Identifier",
    "pe_file": "copy.exe",
    "pe_directive": "copy.sed",
    "hive_filename": "NTUSER.DAT",
    "update_filename": "config.dat",
    "support_filename": r"AppData\Local\Temp\LogMeInInc\GoToAssist Remote Support Expert\marker.txt",
    "appdata_filename": "marker.ps1",
    "delete_log": "TeamViewer_fixture.log",
}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def execute(program, mode, operation, source, target, work, receipt):
    receipt.update(start_utc=utc_now(), executable=str(program), executable_sha256=digest(program))
    with subprocess.Popen([str(program), mode, operation, str(source), str(target)], cwd=work,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as process:
        receipt["pid"] = process.pid
        try:
            stdout, stderr = process.communicate(timeout=20)
        except subprocess.TimeoutExpired:
            process.kill()
            process.communicate()
            raise RuntimeError("Native operation timed out")
        finally:
            receipt["end_utc"] = utc_now()
        receipt.update(exit_code=process.returncode, stdout=stdout.decode(errors="replace"),
                       stderr=stderr.decode(errors="replace"))
        if process.returncode:
            raise RuntimeError(f"Native operation exited with {process.returncode}")


def check_file(case, mode, program, stack, work, receipt):
    parent = work
    if case == "update_filename":
        parent = Path(r"C:\ProgramData\GoogleUpdate")
        parent.mkdir()  # A collision leaves the existing directory untouched.
        stack.callback(parent.rmdir)
    elif case == "appdata_filename":
        appdata = Path(os.environ["USERPROFILE"]) / "AppData"
        parent = Path(stack.enter_context(tempfile.TemporaryDirectory(dir=appdata)))
    target = parent / FILES[case]
    target.parent.mkdir(parents=True, exist_ok=True)
    source = work / "input"
    if case == "stream_provenance":
        (work / "carrier.ps1").touch()
        source.write_bytes(b"[ZoneTransfer]\r\nZoneId=3\r\nHostUrl=https://github.com/telemetry-fixture\r\n")
    elif case in ("pe_file", "pe_directive"):
        # A system-provided PE keeps fixture bytes constant across language builds.
        source = Path(os.environ["SystemRoot"]) / "System32" / "whoami.exe"
    else:
        source.write_bytes(b"Telemetry lab inert fixture\r\n")
    operation = "delete" if case == "delete_log" else "copy"
    if target.exists():
        raise FileExistsError(target)
    if case == "update_filename":
        stack.callback(target.unlink, missing_ok=True)
    if operation == "delete":
        target.write_bytes(source.read_bytes())
    receipt.update(target=str(target), input_sha256=digest(source), before_exists=target.is_file())
    execute(program, mode, operation, source, target, work, receipt)
    exists = target.is_file()
    receipt.update(after_exists=exists, after_sha256=digest(target) if exists else None)
    should_exist = (mode == "active") == (operation == "copy")
    if exists != should_exist or (exists and receipt["after_sha256"] != receipt["input_sha256"]):
        raise ValueError("Independent file check failed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--program", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="new JSONL receipt file")
    parser.add_argument("--case", choices=sorted(FILES.keys() | SYSTEM), action="append")
    parser.add_argument("--mode", choices=("control", "active"), action="append")
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("native behavior requires Windows")
    with LEDGER.open(encoding="utf-8", newline="") as stream:
        rules = {r["case_id"]: r["rule_id"] for r in csv.DictReader(stream) if r["route"] == "native"}
    program = args.program.resolve(strict=True)
    failed = False
    with args.output.open("x", encoding="utf-8") as output:
        for case in args.case or sorted(FILES.keys() | SYSTEM):
            for mode in args.mode or ["control", "active"]:
                receipt = dict(rule_id=rules[case], case_id=case, mode=mode, behavior_ok=False)
                try:
                    with ExitStack() as stack:
                        work = Path(stack.enter_context(tempfile.TemporaryDirectory()))
                        if case in SYSTEM:
                            check_system(case, mode, program, stack, work, receipt, execute)
                        else:
                            check_file(case, mode, program, stack, work, receipt)
                    receipt["behavior_ok"] = True
                except (OSError, ValueError, RuntimeError) as error:
                    receipt["error"] = str(error)
                    failed = True
                print(json.dumps(receipt), file=output, flush=True)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
