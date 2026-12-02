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
    "service_mode_fixture": "wmic.exe",
    "component_image": "rundll32.exe",
    "exchange_parent": "EdgeTransport.exe",
    "deployment_child": "msdeploy.exe",
    "help_parent": "hh.exe",
    "management_child": "dctask64.exe",
    "support_child": "ScreenConnect.ClientService.exe",
    "dns_timestamp": "dns.exe",
}
CHILD_CASES = {
    "service_mode_fixture", "classes_marker",
    "exchange_parent", "help_parent", "management_child", "support_child",
    "inherited_shell", "deployment_child", "playbook_filename", "system_attribute", "fixture_service_value", "htmlhelp_marker",
}


def stage_actor(program, case, stack, disposable_dir=None, dlls=()):
    if disposable_dir is None:
        alias = program.with_name(ACTOR_NAMES[case])
    else:
        directory = disposable_dir / "actor"
        directory.mkdir()
        for dep in dlls:
            name = dep["name"]
            if Path(name).name != name or Path(name).suffix.lower() != ".dll":
                raise ValueError("Expected a staged runtime DLL basename")
            os.link(program.parent / name, directory / name)
        alias = directory / ACTOR_NAMES[case]
    with alias.open("xb") as output:
        if disposable_dir is None:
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
    if case == "service_mode_fixture":
        record = work / "TelemetryLabFixture.start-mode"
        record.write_bytes(b"Automatic\n")
        execute(program, mode, case, source, target, work, receipt)
        observed = record.read_bytes()
        receipt.update(service_fixture=str(record), initial_mode="Automatic",
                       observed_mode=observed.decode("ascii").strip())
        if observed != (b"Manual\n" if active else b"Automatic\n"):
            raise ValueError("Fixture startup mode differs from its requested value")
        return
    if case == "classes_marker":
        import winreg
        parent = r"Software\Classes\ms-msdt"
        try:
            winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, parent).Close()
        except FileNotFoundError:
            winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, parent).Close()
            def remove_empty_parent():
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, parent) as key:
                    subkeys, values, _ = winreg.QueryInfoKey(key)
                if subkeys or values:
                    raise RuntimeError("Registry fixture parent gained unrelated entries")
                winreg.DeleteKey(winreg.HKEY_LOCAL_MACHINE, parent)
            stack.callback(remove_empty_parent)
        token = uuid.uuid4().hex
        leaf = "TelemetryLab-" + token
        private_key = parent + "\\" + leaf
        try:
            winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, private_key).Close()
        except FileNotFoundError:
            pass
        else:
            raise FileExistsError(private_key)
        winreg.CreateKey(winreg.HKEY_LOCAL_MACHINE, private_key).Close()
        stack.callback(winreg.DeleteKey, winreg.HKEY_LOCAL_MACHINE, private_key)
        merged_key = "ms-msdt\\" + leaf
        # Verify that the merged classes view actually exposes the owned key.
        winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, merged_key).Close()
        receipt.update(requested_registry_path="HKCR\\" + merged_key, value_name="TelemetryMarker")
        execute(program, mode, case, token, target, work, receipt)
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, private_key) as key:
            try:
                observed = winreg.QueryValueEx(key, "TelemetryMarker")
            except FileNotFoundError:
                observed = None
        receipt["registry_readback"] = observed
        if observed != (("TelemetryFixture", winreg.REG_SZ) if active else None):
            raise ValueError("Merged classes marker did not resolve to its owned backing key")
        return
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
