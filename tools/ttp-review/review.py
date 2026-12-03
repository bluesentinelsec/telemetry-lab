#!/usr/bin/env python3
"""Review the Windows composite roster one editable file at a time."""
import argparse
from pathlib import Path
import sys
from zipfile import BadZipFile

import windows_composites as windows
from walkthrough import show_roster, walk

PROJECT = Path(__file__).resolve().parent


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="list every selected rule offline")
    parser.add_argument("--all", action="store_true", help="also open rules with no implementations")
    parser.add_argument("--from-rule", metavar="UUID", help="start at this rule in roster order")
    parser.add_argument("--archive", type=Path, help="use a local copy of the pinned Hayabusa ZIP")
    parser.add_argument("--vim", default="vim", metavar="EXECUTABLE", help="Vim executable")
    args = parser.parse_args(argv)
    try:
        catalog = windows.Catalog(PROJECT.parents[1], PROJECT / ".review")
        cases = catalog.cases
        if args.list:
            show_roster(cases)
            return 0
        if not args.all:
            cases = [case for case in cases if case.sources]
        if args.from_rule:
            ids = [case.id for case in cases]
            if args.from_rule not in ids:
                parser.error("starting rule absent from this walkthrough (see --list and --all)")
            cases = cases[ids.index(args.from_rule):]
        catalog.prepare_rules(args.archive)
        return walk(cases, args.vim)
    except (OSError, ValueError, KeyError, BadZipFile) as error:
        print(f"Review failed: {error}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nReview interrupted.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
