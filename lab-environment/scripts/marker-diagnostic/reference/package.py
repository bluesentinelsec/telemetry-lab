"""Assemble an isolated Sysmon prevention comparison from the approved diagnostic ZIP."""
import argparse
import hashlib
import json
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent


def profile(broad):
    # Appendix B log categories, archive name, schema and two prevention policies.
    root = ET.Element("Sysmon", schemaversion="4.83")
    for tag, value in [("HashAlgorithms", "*"), ("DnsLookup", "False"), ("ArchiveDirectory", "MasterThesis")]:
        ET.SubElement(root, tag).text = value
    filters = ET.SubElement(root, "EventFiltering")
    for tag in ("ProcessCreate FileCreateTime NetworkConnect ProcessTerminate DriverLoad ImageLoad "
                "CreateRemoteThread RawAccessRead ProcessAccess FileCreate RegistryEvent FileCreateStreamHash "
                "PipeEvent WmiEvent DnsQuery FileDelete ClipboardChange ProcessTampering FileDeleteDetected").split():
        ET.SubElement(filters, tag, onmatch="exclude")
    group = ET.SubElement(filters, "RuleGroup", name="FileBlock", groupRelation="or")
    pe = ET.SubElement(group, "FileBlockExecutable", onmatch="include")
    ET.SubElement(pe, "TargetFilename", condition="end with").text = "KnownRansomware.exe"
    shred = ET.SubElement(filters, "FileBlockShredding", onmatch="exclude" if broad else "include")
    if not broad:
        ET.SubElement(shred, "TargetFilename", condition="is").text = r"C:\lab\blocking-probe\marker.txt"
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("diagnostic_zip", type=Path)
    parser.add_argument("qualification_zip", type=Path, help="study ZIP containing the pinned Windows Hayabusa release")
    parser.add_argument("published_jsonl", type=Path, help="verified output of published_record.py")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    pins = json.loads((HERE.parent / "members.json").read_text())
    with ZipFile(args.diagnostic_zip) as archive:
        inputs = {name: archive.read(name) for name in ("sysmon.zip", "sdelete64.exe")}
    if any(hashlib.sha256(data).hexdigest() != pins[name] for name, data in inputs.items()):
        parser.error("The approved sensor or vendor input differs")
    with ZipFile(args.qualification_zip) as archive:
        detector = archive.read("detector.zip")
    if hashlib.sha256(detector).hexdigest() != "4d304cc5baaa750ed08cc24b7b89c58ea058740c7e344502d7b82554637543a8":
        parser.error("Unexpected Windows detector release")
    published = args.published_jsonl.read_bytes()
    if hashlib.sha256(published).hexdigest() != "7fb7deb0b130809efce20ea8b43cdf2cd20f765d82bfe88dbfbc1ac0f629f38d":
        parser.error("Unexpected offline reference record")
    with ZipFile(args.output, "x", ZIP_DEFLATED) as archive:
        archive.writestr("detector.zip", detector)
        archive.writestr("published.jsonl", published)
        for name, data in inputs.items():
            archive.writestr(name, data)
        for broad, name in [(False, "marker"), (True, "reference")]:
            archive.writestr(name + ".xml", profile(broad))
        archive.write(HERE / "qualify_lab.ps1", "harness/qualify_lab.ps1")


if __name__ == "__main__":
    main()
