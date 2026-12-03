"""Editor sequence shared by review catalogs."""
from dataclasses import dataclass
import json
import os
from pathlib import Path
import subprocess
import sys

PROJECT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Source:
    label: str
    path: Path
    helpers: tuple = ()


@dataclass(frozen=True)
class Case:
    id: str
    title: str
    family: str
    rule: Path
    sources: tuple
    reason: str = ""


def show_roster(cases):
    for number, case in enumerate(cases, 1):
        status = ", ".join(source.label for source in case.sources) or "unimplemented"
        print(f"{number:2}. {case.id}  [{case.family}] {case.title}  ({status})")
    print(f"{len(cases)} selected, {sum(bool(c.sources) for c in cases)} implemented")


def walk(cases, vim):
    for case in cases:
        for source in (Source("Rule", case.rule), *case.sources):
            print(f"\n{case.id}  {case.title}  [{source.label}]", flush=True)
            if case.reason:
                print(case.reason, flush=True)
            env = dict(os.environ, TTP_REVIEW_HELPERS=json.dumps(source.helpers))
            status = subprocess.run([vim, "-S", str(PROJECT / "helpers.vim"),
                                     "--", str(source.path)], env=env).returncode
            if status:
                print(f"Review stopped. Restart this rule with --from-rule {case.id}", file=sys.stderr)
                return status if status > 0 else 128 - status
    return 0
