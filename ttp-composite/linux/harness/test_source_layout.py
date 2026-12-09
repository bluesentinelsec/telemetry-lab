"""Guard the public one-case/one-rule source layout across both platforms."""
import csv
import json
import re
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def header_text(source):
    """The lines of an entry point's leading comment block, without the comment markers."""
    lines = []
    for line in source.splitlines():
        if line in ('/*', ' */'):
            continue
        match = re.fullmatch(r'(?:///?!?| \*)(?: (.*))?', line) if not line.startswith('//go:build') else None
        if match is None:
            break
        lines.append(match[1] or '')
    return lines


class SourceLayoutTests(unittest.TestCase):
    def test_every_primitive_entry_point_carries_the_same_description(self):
        base = ROOT / 'ttp-primitives'
        names = sorted(d.name for d in (base / 'c').iterdir() if (d / 'main.c').is_file())
        self.assertEqual(len(names), 13)
        for name in names:
            shared = None
            for language, extension in [('c', 'c'), ('cpp', 'cpp'), ('go', 'go'), ('rust', 'rs')]:
                sources = sorted(p for p in (base / language / name).glob('main*.' + extension) if not p.name.endswith('_test.go'))
                self.assertTrue(sources, f'{language}/{name}')
                for source in sources:
                    header = header_text(source.read_text())
                    self.assertEqual(header[0], 'TTP primitive: ' + name, str(source))
                    self.assertIn('Behavior', header, str(source))
                    # Purpose and behavior are the same text in every language; only Remarks may differ.
                    common = header[:header.index('Remarks')] if 'Remarks' in header else header + ['']
                    shared = shared or common
                    self.assertEqual(common, shared, str(source))

    def test_every_public_composite_is_a_cataloged_rule_target(self):
        for platform in ('linux', 'windows'):
            base = ROOT / 'ttp-composite' / platform
            harness = base / 'harness'
            windows = platform == 'windows'
            catalog = json.loads((harness / ('selection.json' if windows else 'manifest.json')).read_text())
            cases = catalog['candidates' if windows else 'cases']
            id_key, rule_key = ('case_id', 'rule_id') if windows else ('id', 'rule')
            ids = {c[id_key] for c in cases}
            self.assertEqual(len(ids), len(cases))
            self.assertEqual(len({c[rule_key] for c in cases}), len(cases))
            with (harness / 'rule-inventory.csv').open() as stream:
                inventory = {r[rule_key]: r for r in csv.DictReader(stream)}
            for case in cases:
                self.assertIn(case[rule_key], inventory)
                if windows:
                    for field in ('path', 'sha256', 'title'):
                        self.assertEqual(case[field], inventory[case[rule_key]][field])
            headers = {}
            for language, extension in [('c', 'c'), ('cpp', 'cpp'), ('go', 'go'), ('rust', 'rs')]:
                lang = base / language
                if windows and not lang.is_dir():
                    continue
                with self.subTest(platform=platform, language=language):
                    self.assertFalse((lang / 'coverage').exists())
                    # No extra pilots or unclassified public case directories.
                    public = {d.name for d in lang.iterdir() if d.is_dir() and d.name not in
                              ('internal', 'toolchains', 'build', 'target', '__pycache__') and not d.name.startswith('target-')}
                    self.assertEqual(public, ids)
                    for case in cases:
                        source = lang / case[id_key] / ('main.' + extension)
                        text = source.read_text()
                        title = case['title' if windows else 'rule']
                        header = header_text(text)
                        self.assertEqual(header[0], 'TTP composite: ' + case[id_key], str(source))
                        fields = ' '.join(' '.join(header).split())
                        self.assertIn('Rule under test Name: ' + title + ' ', fields, str(source))
                        if windows:
                            self.assertIn(' Rule ID: ' + case['rule_id'] + ' Ruleset: ', fields, str(source))
                        for section in ('Ruleset:', 'Fires on:', 'Behavior 1. '):
                            self.assertIn(' ' + section, fields, str(source))
                        if not windows:
                            # The catalog's behavior text is the header's Behavior steps, so the two cannot drift.
                            end = header.index('Remarks') if 'Remarks' in header else len(header)
                            # A step starts at a two-space indent ("  1. "); continuation lines are indented further.
                            steps = [re.sub(r'^  \d+\. ', '', line).strip() for line in header[header.index('Behavior') + 1:end]]
                            self.assertEqual(' '.join(filter(None, steps)), case['behavior'], str(source))
                        # The description is the same text in every language.
                        self.assertEqual(headers.setdefault(case[id_key], header), header, str(source))
                        self.assertIn('main(', text)
                        if language in ('c', 'cpp'):
                            for include in re.findall(r'#include \"([^\"]+)\"', text):
                                self.assertTrue((source.parent / include).is_file(), str(source) + ': ' + include)
            if windows:
                continue  # Windows builds each catalog entry directly with rustc.
            # Cargo must build the public entry points, rather than stale src/bin files.
            cargo = tomllib.loads((base / 'rust/Cargo.toml').read_text())
            paths = {b['path'] for b in cargo['bin']}
            expected = {name + '/main.rs' for name in ids}
            if not windows:
                expected |= {'internal/negative/main.rs', 'internal/fixture_prepare/main.rs'}
            self.assertEqual(paths, expected)

    def test_composites_reach_the_os_through_library_apis(self):
        # Composites perform behaviors through the language standard library or the OS-native
        # API (libc/POSIX wrappers, x/sys/unix, the Rust libc crate, WinAPI), never by issuing a
        # syscall number themselves. Behaviors reachable only by a direct syscall are out of
        # scope: every toolchain would issue the same call, so the runtime cannot vary the telemetry.
        raw = re.compile(r'\bsyscall\s*\(|\b(?:unix|syscall)\.(?:Raw)?Syscall6?\s*\(|libc::syscall\s*\(|\basm!?\s*\(|__asm__')
        found = []
        for platform in ('linux', 'windows'):
            for path in (ROOT / 'ttp-composite' / platform).rglob('*'):
                if path.suffix not in ('.c', '.h', '.cpp', '.hpp', '.go', '.rs') or 'harness' in path.parts:
                    continue
                for number, line in enumerate(path.read_text(errors='replace').splitlines(), 1):
                    if raw.search(line):
                        found.append(f'{path.relative_to(ROOT)}:{number}')
        self.assertEqual(found, [])

    def test_primitive_rust_entry_points_are_in_case_directories(self):
        root = ROOT / 'ttp-primitives/rust'
        workspace = tomllib.loads((root / 'Cargo.toml').read_text())
        for name in workspace['workspace']['members']:
            case = root / name
            with self.subTest(case=name):
                self.assertTrue((case / 'main.rs').is_file())
                self.assertFalse((case / 'src/main.rs').exists())
                package = tomllib.loads((case / 'Cargo.toml').read_text())
                self.assertEqual(package['bin'], [{'name': name, 'path': 'main.rs'}])


if __name__ == '__main__':
    unittest.main()
