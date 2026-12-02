"""Independent readbacks for the CDK-provisioned Windows command actors."""
from hashlib import sha256
from pathlib import Path

ROOT = Path(r"C:\lab\fixtures\command-actors")
ACTORS = {
    "descriptor_actor": ("sc",), "registry_actor": ("rundll32",),
    "unc_actor": ("rundll32",), "package_actor": ("cmd", "msiexec"),
    "owned_process": ("calc",),
}


def check_command(case, mode, program, work, receipt, execute):
    expected_hash = (ROOT / "actor.sha256").read_text().strip().lower()
    actors = [ROOT / (name + ".exe") for name in ACTORS[case]]
    if case == "owned_process" and mode == "control":
        actors = [ROOT / "TelemetryCalculator.exe"]
    if any(sha256(p.read_bytes()).hexdigest() != expected_hash for p in actors):
        raise ValueError("Installed command actor differs from its CDK receipt")
    receipt.update(fixture_actors=[str(p) for p in actors], fixture_sha256=expected_hash)
    execute(program, mode, case, "unused", "unused", work, receipt)
    output = receipt["stdout"].strip()
    if case == "owned_process":
        pid = int(output)
        if pid <= 0 or pid == receipt["pid"]:
            raise ValueError("Invalid child process identity")
        receipt["fixture_pid"] = pid
    elif case == "descriptor_actor":
        # Parse the serialized self-relative DACL, including the entry mask and SID.
        import struct
        sd = (work / "mock-service.sd").read_bytes()
        offset, = struct.unpack_from("<I", sd, 16)
        count, = struct.unpack_from("<H", sd, offset + 4)
        ace = sd[offset+8:]
        kind, flags, size, mask = struct.unpack_from("<BBHI", ace)
        denied = mode == "active"
        if (count, kind, flags, size, mask, ace[8:].hex(), output) != (
                1, int(denied), 0, 20, 16, "010100000000000504000000",
                "AccessDenied" if denied else "AccessAllowed"):
            raise ValueError("Mock service security descriptor mismatch")
        receipt["descriptor_hex"] = sd.hex()
    elif case == "registry_actor":
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\TelemetryLab\CommandActor") as key:
            expected, _ = winreg.QueryValueEx(key, "Marker")
        if output != expected:
            raise ValueError("Registry marker readback failed")
    elif output != (ROOT / "share/marker.txt").read_text():
        raise ValueError("Local package/share marker readback failed")
