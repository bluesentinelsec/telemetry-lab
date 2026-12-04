"""Owned Windows fixtures and independent receipt checks for OS event cases."""

import hashlib
import json
import os
import shutil
import socket
import secrets
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from driver_case import check_driver
from command_cases import ACTORS, check_command
from storage_case import check_storage
from retained_marker_case import check_marker
from wmi_log_case import MARKERS, check_log

# Every network build gets the same interval, independent of sensor output.
ECHO_HOLD_SECONDS = 3

DNS = {"dns_indicator": "katz-panel.com.localhost", "dns_directory": "_ldap.fixture.localhost"}
PIPES = {"pipe_service": r"\\.\pipe\PSEXESVC", "pipe_indicator": r"\\.\pipe\REDSUN"}
REGISTRY = {
    "registry_display": (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\Explorer", "HideClock", "dword"),
    "registry_ime": (r"Control\Keyboard Layouts\Fixture", "Ime File", "string"),
    "registry_outlook": (r"SOFTWARE\Microsoft\Office\Fixture\Outlook\Security", "TelemetryFixture", "string"),
}
SYSTEM = set(MARKERS) | set(ACTORS) | {"driver_temp", "driver_name", "scratch_read", "retained_marker", "keepass_console", "debugger_attach"} | set(DNS) | set(PIPES) | set(REGISTRY) | {"system_library", "image_name_fixture", "component_image", "uncommon_port", "office_network", "azure_hostname"}


def receive(pipe, ready):
    deadline = time.monotonic() + 15
    while not ready.exists():
        if time.monotonic() >= deadline:
            raise TimeoutError("Native process did not acquire the pipe")
        time.sleep(0.02)
    with open(pipe, "rb", buffering=0) as client:
        return client.read(256)


def check_system(case, mode, program, stack, work, receipt, execute):
    active = mode == "active"
    if case in {"keepass_console", "debugger_attach"}:
        debugger = case == "debugger_attach"
        actor = (Path(r"C:\lab\fixtures\print-worker-mock\spoolsv.exe") if debugger else
                 Path(r"C:\lab\fixtures\keepass-mock\KeePass.exe"))
        provenance = json.loads(actor.with_name("provenance.json").read_text(encoding="utf-8-sig"))
        digest = hashlib.sha256(actor.read_bytes()).hexdigest()
        identity = "telemetry-lab-inert-print-worker" if debugger else "telemetry-lab-inert-target"
        if provenance["identity"] != identity or provenance["binary_sha256"].lower() != digest:
            raise ValueError("Console fixture identity mismatch")
        if any((work / name).exists() for name in ("ready", "result", "finish")):
            raise ValueError("Console fixture requires fresh attempt markers")
        receipt.update(fixture_actor=str(actor), fixture_sha256=digest)
        execute(program, mode, case, "unused", "unused", work, receipt)
        child = int((work / "ready").read_text(encoding="utf-8-sig"))
        result = (work / "result").read_text(encoding="utf-8-sig")
        if debugger:
            observed = "breakpoint" if active else "control"
            if (child <= 0 or receipt["stdout"].strip() != f"{child} {observed}" or
                    result != "normal-exit" or not (work / "finish").is_file()):
                raise ValueError("Worker identity, debugger observation or close receipt differed")
            receipt.update(fixture_pid=child, debugger_observation=observed, shutdown_readback=result)
            return
        if (child <= 0 or str(child) != receipt["stdout"].strip()
                or result != ("console-break" if active else "normal-exit")
                or (work / "finish").exists() == active):
            raise ValueError("Child identity or shutdown readback differed")
        receipt.update(fixture_pid=child, shutdown_readback=result)
        return
    if case == "retained_marker":
        return check_marker(mode, program, work, receipt, execute)
    if case in MARKERS:
        return check_log(case, mode, program, stack, work, receipt, execute)
    if case == "scratch_read":
        return check_storage(mode, program, stack, work, receipt, execute)
    if case in ACTORS:
        return check_command(case, mode, program, work, receipt, execute)
    if case in {"driver_temp", "driver_name"}:
        return check_driver(case, mode, program, stack, work, receipt, execute)
    if case in {"uncommon_port", "office_network", "azure_hostname"}:
        nonce = secrets.token_hex(12)
        host = "198.18.0.42"
        if case == "azure_hostname":
            host = "198.18.0.43"
            expected_name = "telemetry-fixture.azurewebsites.net"
            observed = socket.gethostbyaddr(host)[0].rstrip(".").casefold()
            if observed != expected_name or socket.gethostbyname(expected_name) != host:
                raise ValueError("Forward and reverse fixture names differ from the local mapping")
            receipt["destination_hostname"] = observed
        listener = stack.enter_context(socket.socket(socket.AF_INET, socket.SOCK_STREAM))
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        listener.bind((host, 8080))
        listener.listen(1)
        listener.settimeout(10)
        receipt.update(destination=host, port=8080, challenge=nonce, listener_scope="on-host")
        if case == "office_network":
            actor = Path(r"C:\lab\fixtures\excel-mock\Excel.exe")
            provenance = json.loads(actor.with_name("provenance.json").read_text(encoding="utf-8-sig"))
            digest = hashlib.sha256(actor.read_bytes()).hexdigest()
            if provenance["binary_sha256"].lower() != digest or provenance["identity"] != "telemetry-lab-excel-network-fixture":
                raise ValueError("Shared Excel fixture identity mismatch")
            receipt.update(socket_actor=str(actor), socket_actor_sha256=digest)
        def echo():
            client, _ = listener.accept()
            with client:
                client.settimeout(5)
                with client.makefile("rb") as stream:
                    data = stream.read(24)
                if data != nonce.encode("ascii"):
                    raise ValueError("Listener received a different challenge")
                start = time.monotonic()
                time.sleep(ECHO_HOLD_SECONDS)
                receipt["listener_hold_seconds"] = time.monotonic() - start
                client.sendall(data)
                if client.recv(1):
                    raise ValueError("Unexpected data after TCP challenge")
        with ThreadPoolExecutor(max_workers=1) as pool:
            server = pool.submit(echo) if active else None
            execute(program, mode, case, host, nonce, work, receipt)
            if server:
                server.result()
        if receipt["stdout"].strip() != (nonce if active else ""):
            raise ValueError("TCP echo readback differs from the challenge")
        return
    if case in REGISTRY:
        import winreg
        suffix, name, op = REGISTRY[case]
        base = "Software"
        for part in [f"TelemetryLab-{uuid.uuid4()}", *suffix.split("\\")]:
            base += "\\" + part
            winreg.CreateKey(winreg.HKEY_CURRENT_USER, base).Close()
            stack.callback(winreg.DeleteKey, winreg.HKEY_CURRENT_USER, base)
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, base) as key:
            receipt.update(key=base, value_name=name)
            execute(program, mode, op, base, name, work, receipt)
            try:
                observed = winreg.QueryValueEx(key, name)
            except FileNotFoundError:
                observed = None
            expected = (1, winreg.REG_DWORD) if op == "dword" else (
                r"C:\Users\Public\TelemetryFixture.txt", winreg.REG_SZ)
            receipt["registry_readback"] = observed
            if observed != (expected if active else None):
                raise ValueError("Registry readback differs from behavior contract")
        return
    if case in PIPES:
        pipe = PIPES[case]
        challenge = secrets.token_hex(12)
        ready = work / "ready"
        receipt.update(pipe=pipe, challenge=challenge)
        with ThreadPoolExecutor(max_workers=1) as pool:
            client = pool.submit(receive, pipe, ready) if active else None
            execute(program, mode, "pipe", pipe, challenge, work, receipt)
            actual = client.result().decode("utf-16-le") if client else None
        receipt["received"] = actual
        if ready.exists() != active or actual != (challenge if active else None):
            raise ValueError("Pipe readback differs from behavior contract")
        return
    if case in {"image_name_fixture", "component_image"}:
        installed, basename = ("comsvcs.dll", "component-image-fixture.dll") if case == "component_image" else ("version.dll", "ShellChromeAPI.dll")
        original = Path(os.environ["SystemRoot"]) / "System32" / installed
        if case == "component_image":
            fixture = Path(os.environ["ProgramFiles"]) / "TelemetryLabComponents" / installed
            if fixture.is_file():
                original = fixture
        image = work / basename
        shutil.copyfile(original, image)
        expected_digest = hashlib.sha256(original.read_bytes()).hexdigest()
        if hashlib.sha256(image.read_bytes()).hexdigest() != expected_digest:
            raise ValueError("Image fixture bytes differ from their system source")
        receipt.update(module_source=str(original), module_sha256=expected_digest)
        argument, op, expected = str(image), "image_fixture", str(image)
    elif case in DNS:
        argument, op, expected = DNS[case], "dns", "127.0.0.42"
        receipt["query_name"] = argument
    else:
        argument, op = "vss_ps.dll", "library"
        expected = str(Path(os.environ["SystemRoot"]) / "System32" / argument)
        if not Path(expected).is_file():
            raise FileNotFoundError(expected)
    execute(program, mode, op, argument, "unused", work, receipt)
    if receipt["stdout"].strip().casefold() != (expected.casefold() if active else ""):
        raise ValueError(f"Expected {op} receipt for {argument}")
