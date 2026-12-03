"""Verify and package the Windows study tools shared by CDK pilot payloads."""
import hashlib

PINS = {
    "sysmon.zip": "00ecf1b46aec99299d3ae0bca79dc621458bd014b20b509d7c5c8e8c8611aa54",
    "python.zip": "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3",
    "detector.zip": "4d304cc5baaa750ed08cc24b7b89c58ea058740c7e344502d7b82554637543a8",
}


def verified_tools(directory):
    inputs = {}
    for name, expected in PINS.items():
        data = (directory / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"Unexpected {name} SHA-256")
        inputs[name] = data
    return inputs
