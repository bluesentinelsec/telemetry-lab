import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path

from actor_cases import check_actor, stage_actor


class ActorCasesTest(unittest.TestCase):
    def test_staged_name_and_binary_identity_and_collision(self):
        with tempfile.TemporaryDirectory() as tmp:
            program = Path(tmp) / "exchange_parent.exe"
            program.write_bytes(b"measured image")
            with ExitStack() as stack:
                alias = stage_actor(program, "exchange_parent", stack)
                self.assertEqual(alias.name, "EdgeTransport.exe")
                self.assertEqual(alias.read_bytes(), program.read_bytes())
                with self.assertRaises(FileExistsError):
                    stage_actor(program, "exchange_parent", stack)
            self.assertFalse(alias.exists())
            self.assertTrue(program.exists())

    def test_disposable_attempts_have_independent_names_and_verified_dependency_sources(self):
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            root = Path(tmp)
            program = root / "exchange_parent.exe"
            program.write_bytes(b"measured image")
            dll = root / "example-runtime.dll"
            dll.write_bytes(b"runtime dependency")
            aliases = []
            for mode in ("control", "active"):
                work = root / mode
                work.mkdir()
                alias = stage_actor(program, "exchange_parent", stack, work, [{"name": dll.name}])
                self.assertEqual(alias.read_bytes(), program.read_bytes())
                self.assertTrue(dll.samefile(alias.with_name(dll.name)))
                aliases.append(alias)
            self.assertNotEqual(*aliases)
            self.assertTrue(all(path.exists() for path in aliases))

    def test_startup_mode_requires_a_real_change_and_checks_the_control(self):
        def no_change(*args):
            pass
        with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
            with self.assertRaisesRegex(ValueError, "startup mode"):
                check_actor("service_mode_fixture", "active", None, stack, Path(tmp), {}, no_change)
            receipt = {}
            check_actor("service_mode_fixture", "control", None, stack, Path(tmp), receipt, no_change)
            self.assertEqual(receipt["observed_mode"], "Automatic")

    def test_marker_readback_rejects_a_successful_exit_without_the_nonce(self):
        def no_read(program, mode, case, source, target, work, receipt):
            receipt["stdout"] = ""
        for case in ("support_child", "playbook_filename"):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
                with self.assertRaisesRegex(ValueError, "readback"):
                    check_actor(case, "active", None, stack, Path(tmp), {}, no_read)
