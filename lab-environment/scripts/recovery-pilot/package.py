"""Build the local editor and assemble a standalone, offline feasibility payload."""
import argparse
import hashlib
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

SOURCE = Path(__file__).resolve().parent
DIGESTS = {
    "sysmon.zip": "00ecf1b46aec99299d3ae0bca79dc621458bd014b20b509d7c5c8e8c8611aa54",
    "detector.zip": "4d304cc5baaa750ed08cc24b7b89c58ea058740c7e344502d7b82554637543a8",
    "config.xml": "e7eac2830897792eb7621ae0fd6b5ccfa6827db532c8e51940dddcf182fedb21",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("qualification_zip", type=Path, help="existing frozen-profile CDK input ZIP")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with ZipFile(args.qualification_zip) as archive:
        parts = {name: archive.read(name) for name in DIGESTS}
    for name, data in parts.items():
        if hashlib.sha256(data).hexdigest() != DIGESTS[name]:
            parser.error(f"Unexpected {name} digest")
    with tempfile.TemporaryDirectory() as build:
        editor = Path(build) / "notepad.exe"
        subprocess.run(["x86_64-w64-mingw32-gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                        "-Wl,--no-insert-timestamp", str(SOURCE / "editor.c"), "-o", str(editor)], check=True)
        with ZipFile(args.output, "x", ZIP_DEFLATED) as payload:
            for name, data in parts.items():
                payload.writestr(name, data, compress_type=ZIP_STORED)
            payload.write(editor, "notepad.exe")
            payload.write(SOURCE / "qualify_lab.ps1", "harness/qualify_lab.ps1")


if __name__ == "__main__":
    main()
