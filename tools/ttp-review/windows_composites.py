"""Map the amended Windows sample to editable rule copies and native sources."""
import csv
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
from tempfile import NamedTemporaryFile, TemporaryFile
from urllib.request import urlopen
from uuid import UUID
from zipfile import ZipFile

from walkthrough import Case, Source


LANGUAGES = (("C", "c", "c"), ("C++", "cpp", "cpp"),
             ("Go", "go", "go"), ("Rust", "rust", "rs"))


def rows_by_id(path):
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    index = {row["rule_id"]: row for row in rows}
    if len(index) != len(rows):
        raise ValueError(f"Duplicate rule ID in {path}")
    return index


def helper_locations(entry, case_id):
    """Follow local C/Rust includes or the Go package used by this entry point."""
    code = entry.read_text(encoding="utf-8")
    # The shared dispatchers switch on the wrapper's second string argument.
    match = re.search(r'"' + re.escape(case_id) + r'"\s*,\s*L?"(\w+)"', code)
    operation = f'"{match[1]}"' if match else None
    visited = {entry}
    locations = []

    def dependencies(path, contents):
        if path.suffix == ".go" and path == entry:
            yield from sorted(path.parent.glob("*.go"))
            if '"telemetry-lab/windows-composites/internal/native"' in contents:
                yield from sorted((path.parents[1] / "internal/native").glob("*.go"))
        for relative in re.findall(r'^\s*(?:#include\s+|#\[path\s*=\s*)"([^"]+)"',
                                   contents, re.MULTILINE):
            yield (path.parent / relative).resolve()

    def visit(path, contents):
        for helper in dependencies(path, contents):
            if helper in visited:
                continue
            visited.add(helper)
            body = helper.read_text(encoding="utf-8")
            line = next((n for n, value in enumerate(body.splitlines(), 1)
                         if operation and operation in value), 0)
            locations.append({"filename": str(helper), "lnum": line or 1,
                              "text": operation if line else helper.name})
            visit(helper, body)

    visit(entry, code)
    return tuple(sorted(locations, key=lambda item: item["text"] != operation))


@contextmanager
def verified_archive(local, provenance):
    with (local.open("rb") if local else TemporaryFile()) as stream:
        if local is None:
            print(f"Downloading {provenance['asset_url']}", flush=True)
            with urlopen(provenance["asset_url"], timeout=60) as response:
                shutil.copyfileobj(response, stream)
            stream.seek(0)
        digest = sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
        if digest.hexdigest() != provenance["asset_sha256"]:
            raise ValueError("Hayabusa archive checksum mismatch")
        with ZipFile(stream) as archive:
            yield archive


def publish_copy(path, contents):
    """Publish a complete copy, preserving an existing reviewer's annotations."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with tmp:
            tmp.write(contents)
        try:
            os.link(tmp.name, path)
        except FileExistsError:
            pass
    finally:
        Path(tmp.name).unlink()



class Catalog:
    def __init__(self, root, state):
        selection = root / "docs/windows-rule-selection"
        native = root / "ttp-composite/windows"
        with (selection / "amendment-04/implementation-roster.csv").open(encoding="utf-8", newline="") as stream:
            selected = {r["implementation_rule_id"]: dict(title=r["implementation_title"], family=r["family"])
                        for r in csv.DictReader(stream)}
        scope = rows_by_id(selection / "native-scope.csv")
        self.inventory = rows_by_id(native / "harness/rule-inventory.csv")
        manifest = json.loads((native / "harness/selection.json").read_text(encoding="utf-8"))
        self.provenance = manifest["provenance"]
        if selected.keys() != scope.keys():
            raise ValueError("Amended sample and native scope have different rule IDs")
        implemented = {key: row["case_id"] for key, row in scope.items()
                       if row["disposition"] == "native"}
        if implemented != {row["rule_id"]: row["case_id"] for row in manifest["candidates"]}:
            raise ValueError("Native case directories disagree with the Windows harness manifest")
        self.cases = []
        for rule_id, row in selected.items():
            if str(UUID(rule_id)) != rule_id:
                raise ValueError(f"Invalid rule ID: {rule_id}")
            inventory = self.inventory[rule_id]
            rule = state / "rules" / inventory["sha256"] / (rule_id + ".yml")
            case = scope[rule_id]
            case_id = case["case_id"]
            sources = []
            if case["disposition"] == "native":
                if not re.fullmatch(r"[a-z0-9_]+", case_id):
                    raise ValueError(f"Invalid case directory for {rule_id}")
                for label, folder, ext in LANGUAGES:
                    path = native / folder / case_id / ("main." + ext)
                    sources.append(Source(label, path, helper_locations(path, case_id)))
            elif case["disposition"] != "unimplemented" or case_id:
                raise ValueError(f"Unknown scope entry for {rule_id}")
            self.cases.append(Case(rule_id, row["title"], row["family"], rule, tuple(sources),
                                   "" if sources else case["contract"]))

    def prepare_rules(self, local):
        missing = [case for case in self.cases if not case.rule.is_file()]
        if not missing:
            return
        with verified_archive(local, self.provenance) as archive:
            for case in missing:
                row = self.inventory[case.id]
                data = archive.read("rules/" + row["path"])
                if sha256(data).hexdigest() != row["sha256"]:
                    raise ValueError(f"Rule checksum mismatch for {case.id}")
                publish_copy(case.rule, data)
