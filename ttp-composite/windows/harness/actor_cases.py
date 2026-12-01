"""Run source-built image fixtures and independently check their observable effects."""

import os
import secrets
import shutil
import stat
import subprocess
import uuid
from pathlib import Path

# The copy retains the runtime binary and shares its staged DLL directory.
# Only one measured process gets the fixture name. The control uses the same image.
ACTOR_NAMES = {
    "exchange_parent": "EdgeTransport.exe",
    "deployment_child": "msdeploy.exe",
    "help_parent": "hh.exe",
    "management_child": "dctask64.exe",
    "support_child": "ScreenConnect.ClientService.exe",
    "dns_timestamp": "dns.exe",
}
CHILD_CASES = {
    "exchange_parent", "help_parent", "management_child", "support_child",
    "inherited_shell", "deployment_child", "playbook_filename", "system_attribute", "fixture_service_value", "htmlhelp_marker",
}


def stage_actor(program, case, stack):
    alias = program.with_name(ACTOR_NAMES[case])
    with alias.open("xb") as output:
        stack.callback(alias.unlink)
        with program.open("rb") as source:
            shutil.copyfileobj(source, output)
    return alias


def registry_fixture(case, stack):
    import winreg
    if case == "htmlhelp_marker":
        root = winreg.HKEY_LOCAL_MACHINE
        parent = r"SOFTWARE\Microsoft\HTMLHelp"
        try:
            winreg.OpenKey(root, parent).Close()
        except FileNotFoundError:
            winreg.CreateKey(root, parent).Close()
            stack.callback(winreg.DeleteKey, root, parent)
        base = parent + "\\data-TelemetryLab-" + str(uuid.uuid4())
        parts, prefix, value = [], "HKLM", "TelemetryMarker"
    else:
        root = winreg.HKEY_CURRENT_USER
        base = r"Software\TelemetryLab-" + str(uuid.uuid4())
        parts = ["SYSTEM", "CurrentControlSet", "Services", "Fixture"]
        prefix, value = "HKCU", "ImagePath"
    try:
        winreg.OpenKey(root, base).Close()
    except FileNotFoundError:
        pass
    else:
        raise FileExistsError(base)
    winreg.CreateKey(root, base).Close()
    stack.callback(winreg.DeleteKey, root, base)
    for part in parts:
        base += "\\" + part
        winreg.CreateKey(root, base).Close()
        stack.callback(winreg.DeleteKey, root, base)
    return root, base, prefix + "\\" + base, value


def check_actor(case, mode, program, stack, work, receipt, execute):
    active = mode == "active"
    source, target = "unused", "unused"
    if case in {"fixture_service_value", "htmlhelp_marker"}:
        import winreg
        root, key, source, name = registry_fixture(case, stack)
        receipt.update(fixture_key=source, value_name=name)
        execute(program, mode, case, source, target, work, receipt)
        with winreg.OpenKey(root, key) as handle:
            try:
                observed = winreg.QueryValueEx(handle, name)
            except FileNotFoundError:
                observed = None
        receipt["registry_readback"] = observed
        if observed != (("TelemetryFixture", winreg.REG_SZ) if active else None):
            raise ValueError("Registry marker differs from fixture contract")
        return
    if case == "system_attribute":
        marker = work / "Downloads" / "fixture.bat"
        marker.parent.mkdir()
        marker.touch()
        original = marker.stat().st_file_attributes
        if original & stat.FILE_ATTRIBUTE_SYSTEM:
            raise ValueError("Fixture already has the system attribute")
        execute(program, mode, case, source, target, work, receipt)
        observed = marker.stat().st_file_attributes
        receipt.update(marker=str(marker), attributes_before=original, attributes_after=observed)
        if observed != (original | stat.FILE_ATTRIBUTE_SYSTEM if active else original):
            raise ValueError("File attribute readback differs from fixture contract")
        return
    if case in ("support_child", "playbook_filename"):
        marker = (work / "Temp" / "ScreenConnect" / "marker.txt" if case == "support_child"
                  else work / "gthread-3.6.dll")
        marker.parent.mkdir(exist_ok=True, parents=True)
        expected = secrets.token_hex(16)
        marker.write_text(expected, encoding="ascii")
        receipt["marker"] = str(marker)
    elif case in ("help_parent", "inherited_shell"):
        cmd = Path(os.environ["SystemRoot"]) / "System32" / "cmd.exe"
        expected = subprocess.check_output([cmd, "/d", "/c", "ver"], cwd=work).decode().strip()
    else:
        expected = os.environ["COMPUTERNAME"]
        if case == "deployment_child" and active:
            source, target = "-source:RunCommand=hostname", "-dest:runCommand=local-fixture"
        if case == "management_child" and active:
            source, target = "invokeexe", "hostname"
    execute(program, mode, case, source, target, work, receipt)
    if receipt["stdout"].strip().casefold() != (expected.casefold() if active else ""):
        raise ValueError("Fixed child readback differs from fixture contract")
