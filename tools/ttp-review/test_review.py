from contextlib import redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import review
from walkthrough import Case, walk
from windows_composites import Catalog


class ReviewTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory(prefix="ttp review ")
        self.addCleanup(directory.cleanup)
        self.state = Path(directory.name)
        self.catalog = Catalog(review.PROJECT.parents[1], self.state)

    def test_actual_amended_roster_and_source_order(self):
        cases = self.catalog.cases
        self.assertEqual(56, len(cases))
        self.assertEqual(41, sum(bool(c.sources) for c in cases))
        self.assertIn("97ba1a2d-776f-ce9c-7573-ca9ae9d0dcb5", [c.id for c in cases])
        for case in cases:
            if case.sources:
                self.assertEqual(["C", "C++", "Go", "Rust"], [s.label for s in case.sources])
                for source in case.sources:
                    self.assertIn(case.id, source.path.read_text())
            else:
                self.assertTrue(case.reason)

    def test_list_offline_and_resume_at_unimplemented_rule(self):
        with patch.object(review.windows, "Catalog", return_value=self.catalog), \
             patch.object(self.catalog, "prepare_rules") as prepare, \
             patch.object(review, "walk", return_value=0) as editor, \
             redirect_stdout(io.StringIO()) as output:
            self.assertEqual(0, review.main(["--list"]))
            prepare.assert_not_called()
            editor.assert_not_called()
            self.assertIn("56 selected, 41 implemented", output.getvalue())
            last = self.catalog.cases[-1]
            self.assertFalse(last.sources)
            self.assertEqual(0, review.main(["--all", "--from-rule", last.id]))
            editor.assert_called_once_with([last], "vim")

    def test_shared_dispatch_location_and_standalone_go_companion(self):
        case = next(c for c in self.catalog.cases if c.sources and
                    c.sources[0].path.parent.name == "office_network")
        for source in case.sources:
            location = source.helpers[0]
            line = Path(location["filename"]).read_text().splitlines()[location["lnum"] - 1]
            self.assertIn('"office_echo"', line)
        teams = next(c for c in self.catalog.cases if c.sources and
                     c.sources[0].path.parent.name == "teams_storage_marker")
        self.assertEqual(["crt.go"], [Path(h["filename"]).name for h in teams.sources[2].helpers])

    def test_vim_sequence_and_stop_status(self):
        case = self.catalog.cases[0]
        with patch("walkthrough.subprocess.run") as run, redirect_stdout(io.StringIO()), \
             redirect_stderr(io.StringIO()):
            run.return_value.returncode = 0
            self.assertEqual(0, walk([case], "my vim"))
            self.assertEqual([case.rule, *(s.path for s in case.sources)],
                             [Path(call.args[0][-1]) for call in run.call_args_list])
            self.assertEqual(list(case.sources[0].helpers),
                             json.loads(run.call_args_list[1].kwargs["env"]["TTP_REVIEW_HELPERS"]))
            run.reset_mock()
            run.return_value.returncode = 17
            self.assertEqual(17, walk([case], "my vim"))
            run.assert_called_once()

    @unittest.skipUnless(shutil.which("vim"), "Vim is needed for the editor integration test")
    def test_vim_opens_and_annotates_helper_in_place(self):
        entry = self.state / "entry.c"
        helper = self.state / "shared helper.c"
        entry.write_text("// entry\n")
        helper.write_text("// shared\n")
        locations = [{"filename": str(helper), "lnum": 1, "text": "implementation"}]
        subprocess.run(["vim", "-Nu", "NONE", "-i", "NONE", "-n", "-es",
                        "-S", str(review.PROJECT / "helpers.vim"),
                        "-c", "ReviewHelpers", "-c", "lfirst",
                        "-c", "call append(0, '// REVIEW: verify this path')", "-c", "wqa",
                        "--", str(entry)], check=True,
                       env=dict(os.environ, TTP_REVIEW_HELPERS=json.dumps(locations)))
        self.assertEqual("// entry\n", entry.read_text())
        self.assertEqual("// REVIEW: verify this path\n// shared\n", helper.read_text())

    def test_rule_copy_verification_and_preserving_inline_notes(self):
        archive = self.state / "local archive.zip"
        rule = self.state / "copies" / "rule.yml"
        raw = b"title: Known rule\n"
        with ZipFile(archive, "w") as z:
            z.writestr("rules/source.yml", raw)
        self.catalog.cases = [Case("id", "Known rule", "Process", rule, ())]
        row = {"path": "source.yml", "sha256": "wrong"}
        self.catalog.inventory = {"id": row}
        self.catalog.provenance = {"asset_sha256": "wrong"}
        with self.assertRaisesRegex(ValueError, "archive checksum"):
            self.catalog.prepare_rules(archive)
        self.catalog.provenance["asset_sha256"] = sha256(archive.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError, "Rule checksum"):
            self.catalog.prepare_rules(archive)
        self.assertFalse(rule.exists())
        row["sha256"] = sha256(raw).hexdigest()
        self.catalog.prepare_rules(archive)
        self.assertEqual(raw, rule.read_bytes())
        note = b"# REVIEW: inspect the filter\n"
        rule.write_bytes(raw + note)
        archive.unlink()
        self.catalog.prepare_rules(archive)
        self.assertEqual(raw + note, rule.read_bytes())


if __name__ == "__main__":
    unittest.main()
