"""Build the CDK boot payload for the amendment-03 read-only DISM pilot."""
import argparse
import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZIP_STORED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
HARNESS = ROOT / "ttp-composite/windows/harness"
sys.path.insert(0, str(HERE.parent))
from qualification_inputs import verified_tools

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    tools = verified_tools(args.inputs)
    with ZipFile(args.output, "x", ZIP_DEFLATED) as archive:
        for name, data in tools.items():
            archive.writestr(name, data, compress_type=ZIP_STORED)
        for f in [HERE / "qualify_lab.ps1", HERE / "evaluate.py", HARNESS / "check_sensor.py"]:
            archive.write(f, "harness/" + f.name)
        archive.writestr("sysmon.xml", (ROOT / "lab-environment/config/sysmon-pre-event29.xml").read_bytes().replace(b"\r\n", b"\n"))
