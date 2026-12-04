"""Run one measured Windows program per rule and mode; retain independent behavior receipts."""

import argparse
import hashlib
import json
import os
import secrets
import shutil
import subprocess
import sys
import tempfile
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path

from actor_cases import ACTOR_NAMES, CHILD_CASES, check_actor, stage_actor
from system_cases import SYSTEM, check_system

SELECTION = Path(__file__).with_name("selection.json")
CALENDAR = {"future_dated_fixture", "dns_timestamp"}
CHILDREN = CHILD_CASES | {"defaultpack_child", "local_identity", "mof_syntax", "teams_storage_marker"}
FILES = {
    "visible_pe_zone": "carrier.exe:Zone.Identifier",
    "stream_provenance": "carrier.ps1:Zone.Identifier",
    "pe_file": "copy.exe",
    "pe_directive": "copy.sed",
    "hive_filename": "NTUSER.DAT",
    "update_filename": "config.dat",
    "support_filename": r"AppData\Local\Temp\LogMeInInc\GoToAssist Remote Support Expert\marker.txt",
    "appdata_filename": "marker.ps1",
    "module_file": r"WindowsPowerShell\Modules\TelemetryFixture\TelemetryFixture.psm1",
    "delete_log": "TeamViewer_fixture.log",
}


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def execute(program, mode, operation, source, target, work, receipt):
    receipt.update(start_utc=utc_now(), executable=str(program), executable_sha256=digest(program))
    mode_arg = "-verb:sync" if operation == "deployment_child" and mode == "active" else mode
    arguments = [mode_arg, str(source), str(target)]
    if operation == "service_mode_fixture" and mode == "active":
        arguments = ["service", "where", "Name='TelemetryLabFixture'", "call", "ChangeStartMode", "Manual"]
    flags = subprocess.CREATE_NEW_CONSOLE if operation == "keepass_console" else 0
    with subprocess.Popen([str(program), *arguments], cwd=work, creationflags=flags,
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
        if not appdata.is_relative_to(Path(r"C:\Users")):
            appdata = Path(r"C:\Users\Administrator\AppData")
        parent = Path(stack.enter_context(tempfile.TemporaryDirectory(dir=appdata)))
    target = parent / FILES[case]
    target.parent.mkdir(parents=True, exist_ok=True)
    source = work / "input"
    if case == "visible_pe_zone":
        carrier = work / "carrier.exe"
        original = Path(os.environ["SystemRoot"]) / "System32" / "hostname.exe"
        shutil.copyfile(original, carrier)
        baseline = digest(original)
        if digest(carrier) != baseline or target.exists():
            raise ValueError("Visible executable fixture setup failed")
        execute(program, mode, case, "unused", "unused", work, receipt)
        content = target.read_bytes() if target.exists() else None
        receipt.update(target=str(target), carrier_sha256=baseline, after_carrier_sha256=digest(carrier),
                       zone_text=content.decode("ascii") if content is not None else None)
        if digest(carrier) != baseline or content != (b"[ZoneTransfer]\r\nZoneId=3\r\n" if mode == "active" else None):
            raise ValueError("Unexpected carrier bytes or zone marker")
        return
    if case == "stream_provenance":
        (work / "carrier.ps1").touch()
        source.write_bytes(b"[ZoneTransfer]\r\nZoneId=3\r\nHostUrl=https://github.com/telemetry-fixture\r\n")
    elif case == "module_file":
        source.write_bytes(b"# Empty lab module\r\n")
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


def check_child(case, mode, program, work, receipt):
    if case == "defaultpack_child":
        actor = Path(r"C:\lab\fixtures\defaultpack-mock\DefaultPack.exe")
        provenance = json.loads(actor.with_name("provenance.json").read_text(encoding="utf-8-sig"))
        receipt.update(parent_fixture=str(actor), fixture_sha256=digest(actor))
        if provenance["identity"] != "telemetry-lab-defaultpack-parent" or provenance["binary_sha256"].lower() != receipt["fixture_sha256"]:
            raise ValueError("DefaultPack fixture identity mismatch")
        execute(program, mode, case, "unused", "unused", work, receipt)
        expected = os.environ["COMPUTERNAME"] if mode == "active" else ""
        if receipt["stdout"].strip().casefold() != expected.casefold():
            raise ValueError("DefaultPack child hostname readback mismatch")
        return
    if case == "teams_storage_marker":
        marker = work / "fixture" / "Microsoft" / "Teams" / "Local Storage" / "leveldb" / "telemetry-marker.txt"
        marker.parent.mkdir(parents=True)
        expected = secrets.token_hex(16)
        marker.write_bytes(expected.encode("ascii"))
        receipt.update(marker=str(marker), marker_sha256=digest(marker))
        execute(program, mode, case, "unused", "unused", work, receipt)
        if receipt["stdout"] != (expected if mode == "active" else ""):
            raise ValueError("Child readback differs from the test-owned storage marker")
        return
    system32 = Path(os.environ["SystemRoot"]) / "System32"
    if case == "mof_syntax":
        # Exercise the stock rule's command-line path predicate with the measured
        # program as the direct parent. Syntax-checking leaves WMI unchanged.
        with tempfile.TemporaryDirectory(prefix="TelemetryLab-mof-", dir=Path(os.environ["SystemRoot"]) / "Temp") as folder:
            source = Path(folder) / "fixture.mof"
            source.write_text("class TelemetryLabSyntaxFixture { string Label; };", encoding="ascii")
            receipt["fixture_path"] = str(source)
            execute(program, mode, case, source, "unused", work, receipt)
    else:
        if not program.is_relative_to(Path(r"C:\Temp")):
            raise ValueError("The identity rule requires the parent image in C:\\Temp")
        expected = subprocess.check_output([str(system32 / "whoami.exe")], cwd=work)
        execute(program, mode, case, work / "fixture.mof", "unused", work, receipt)
    stdout = receipt["stdout"].strip().casefold()
    if mode == "control":
        valid = not stdout
    elif case == "local_identity":
        valid = stdout == expected.decode(errors="replace").strip().casefold()
    else:
        valid = "parsed" in stdout and "success" in stdout
    if not valid:
        raise ValueError("Child output differs from the behavior contract")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--programs", type=Path, required=True)
    parser.add_argument("--disposable-stage", action="store_true", help="retain per-attempt files in the one-use VM stage until stack teardown")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--case", choices=sorted(FILES.keys() | SYSTEM | CHILDREN | CALENDAR), action="append")
    parser.add_argument("--mode", choices=("control", "active"), action="append")
    parser.add_argument("--plan", type=Path, help="ordered JSON array of case_id/mode pairs")
    args = parser.parse_args()
    if sys.platform != "win32":
        parser.error("native behavior requires Windows")
    candidates = json.loads(SELECTION.read_text())["candidates"]
    rules = {c["case_id"]: c["rule_id"] for c in candidates}
    frozen = sorted(c["case_id"] for c in candidates if c.get("profile", "frozen") == "frozen")
    directory = args.programs.resolve(strict=True)
    manifest = json.loads((directory / "build-manifest.json").read_text())
    hashes = {p["case_id"]: p["sha256"] for p in manifest["programs"]}
    if set(hashes) != set(rules) or len(hashes) != len(manifest["programs"]):
        parser.error("Build roster differs from the catalog")
    slots = [(case, mode) for case in args.case or frozen
             for mode in args.mode or ["control", "active"]]
    if args.plan:
        slots = [(s["case_id"], s["mode"]) for s in json.loads(args.plan.read_text(encoding="utf-8-sig"))]
    if not slots or len(slots) != len(set(slots)) or any(
            c not in rules or m not in ("active", "control") for c, m in slots):
        parser.error("Invalid or duplicate planned slot")
    if args.disposable_stage:
        attempts_root = directory / "attempt-workspaces"
        attempts_root.mkdir()
    failed = False
    with args.output.open("x", encoding="utf-8") as output:
        for case, mode in slots:
            program = directory / (case + ".exe")
            receipt = dict(rule_id=rules[case], case_id=case, mode=mode, behavior_ok=False,
                           runtime=manifest["runtime"], sha256=hashes[case])
            try:
                if digest(program) != hashes[case]:
                    raise ValueError("Staged executable digest mismatch")
                with ExitStack() as stack:
                    if args.disposable_stage:
                        work = Path(tempfile.mkdtemp(prefix=case + "-" + mode + "-", dir=attempts_root))
                        receipt["attempt_workspace"] = str(work)
                    else:
                        # PE destinations must be inside the monitored run directory in both modes.
                        parent = directory if case in ("pe_file", "pe_directive") else None
                        work = Path(stack.enter_context(tempfile.TemporaryDirectory(dir=parent)))
                    if case in ACTOR_NAMES:
                        program = stage_actor(program, case, stack, work if args.disposable_stage else None,
                                              manifest["dependent_dlls"])
                        receipt["actor_image"] = str(program)
                    if case in CALENDAR:
                        target = work / "calendar-fixture.txt"
                        if target.exists():
                            raise FileExistsError(target)
                        execute(program, mode, "calendar", "unused", "unused", work, receipt)
                        created = target.stat().st_birthtime_ns if target.exists() else None
                        receipt.update(target=str(target), creation_time_ns=created)
                        expected = 1924992000 * 10**9 if mode == "active" else None
                        if created != expected:
                            raise ValueError("NTFS creation time differs from the calendar fixture contract")
                    elif case in SYSTEM:
                        check_system(case, mode, program, stack, work, receipt, execute)
                    elif case in CHILD_CASES:
                        check_actor(case, mode, program, stack, work, receipt, execute)
                    elif case in CHILDREN:
                        check_child(case, mode, program, work, receipt)
                    else:
                        check_file(case, mode, program, stack, work, receipt)
                receipt["behavior_ok"] = True
            except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
                receipt["error"] = str(error)
                failed = True
            print(json.dumps(receipt), file=output, flush=True)
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
