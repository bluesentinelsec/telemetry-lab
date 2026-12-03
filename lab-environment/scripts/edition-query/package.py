"""Build the CDK boot payload for the amendment-03 read-only DISM pilot."""
import argparse
import hashlib
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
HARNESS = ROOT / "ttp-composite/windows/harness"
PINS = {
    "sysmon.zip": "00ecf1b46aec99299d3ae0bca79dc621458bd014b20b509d7c5c8e8c8611aa54",
    "python.zip": "4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3",
    "detector.zip": "4d304cc5baaa750ed08cc24b7b89c58ea058740c7e344502d7b82554637543a8",
}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    for name, expected in PINS.items():
        if hashlib.sha256((args.inputs / name).read_bytes()).hexdigest() != expected:
            parser.error(f"Unexpected {name} SHA-256")
    with ZipFile(args.output, "x", ZIP_DEFLATED) as archive:
        for name in PINS:
            archive.write(args.inputs / name, name, compress_type=ZIP_STORED)
        for f in [HERE / "qualify_lab.ps1", HERE / "evaluate.py", HARNESS / "check_sensor.py"]:
            archive.write(f, "harness/" + f.name)
        archive.writestr("sysmon.xml", (ROOT / "lab-environment/config/sysmon.xml").read_bytes().replace(b"\r\n", b"\n"))
