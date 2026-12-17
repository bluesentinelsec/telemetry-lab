"""Run against one staged release directory. See ttp-primitives/README.md."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import unittest

WINDOWS = sys.platform == "win32"
if WINDOWS:
    import windows
else:
    import linux

PAYLOAD = b"telemetry-lab\n"
REPLY = b"HTTP/1.0 200 OK\r\nContent-Length: 2\r\n\r\nok"
GET = b"GET / HTTP/1.0\r\nHost: localhost\r\n\r\n"
POST = b"POST / HTTP/1.0\r\nHost: localhost\r\nContent-Length: 14\r\n\r\n" + PAYLOAD


class PrimitiveTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.files = self.work / "temp files"
        self.files.mkdir()
        self.env = dict(os.environ, TMPDIR=str(self.files), TMP=str(self.files), TEMP=str(self.files))

    def binary(self, name):
        return self.dist / (name + (".exe" if WINDOWS else ""))

    def observe(self, name, *args):
        observer = windows if WINDOWS else linux
        return observer.observe(self, self.binary(name), args, self.env, self.work)

    def must_fail(self, name, *args, **env):
        p = subprocess.run([self.binary(name), *args], env=self.env | env,
                           cwd=self.work, capture_output=True, timeout=15)
        self.assertIn(p.returncode, range(1, 256), (name, args, p.stderr))

    def test_empty(self):
        trace = self.observe("empty")
        self.assertEqual(list(self.files.iterdir()), [])
        if WINDOWS:
            self.assertEqual(trace.children, [])
        else:
            self.assertEqual(len(linux.images(trace)), 1)
            self.assertNotRegex(trace, r'\b(?:listen|connect|unlinkat|unlink|bind)\(')

    def test_file_io(self):
        trace = self.observe("file_io")
        self.assertEqual(list(self.files.iterdir()), [], "file was not removed")
        if not WINDOWS:
            linux.check_file(self, trace, PAYLOAD)
        else:
            self.assertGreaterEqual(trace.written, len(PAYLOAD))
            self.assertGreaterEqual(trace.read, len(PAYLOAD))
        # No permission assumptions (CI can run as root).
        self.files.rmdir()
        self.files.touch()
        self.must_fail("file_io")

    def test_spawn(self):
        trace = self.observe("spawn")
        if WINDOWS:
            self.assertEqual(trace.children, ["cmd.exe"])
            self.must_fail("spawn", COMSPEC=str(self.work / "absent.exe"))
            # This substitute launches but rejects the shell arguments.
            self.must_fail("spawn", COMSPEC=str(self.binary("process_exec")))
        else:
            linux.check_spawn(self, trace)

    def test_process_exec(self):
        if WINDOWS:
            trace = self.observe("process_exec", self.binary("empty"))
            self.assertEqual(trace.children, ["empty.exe"])
            self.must_fail("process_exec")
            self.must_fail("process_exec", self.work / "missing child.exe")
            # With no arguments process_exec itself is a known failing child.
            self.must_fail("process_exec", self.binary("process_exec"))
        else:
            trace = self.observe("process_exec")
            launches = linux.images(trace)
            self.assertEqual(len(launches), 2, launches)
            self.assertEqual(launches[0][0], launches[1][0])
            self.assertEqual(Path(launches[1][1]).name, "true")
            self.must_fail("process_exec", PATH=str(self.work))
            target = self.work / "true"
            target.write_text("#!/bin/sh\nexit 23\n")
            target.chmod(0o755)
            p = subprocess.run([self.binary("process_exec")], env=self.env | {"PATH": str(self.work)}, timeout=15)
            self.assertEqual(p.returncode, 23)

    def test_memory_allocate(self):
        if WINDOWS:
            peak = self.observe("memory_allocate").peak
        else:
            # wait4 measures this child only. Measuring the Python runner's
            # cumulative child peak would let an earlier allocation mask a no-op.
            with subprocess.Popen([self.binary("memory_allocate")], cwd=self.work, env=self.env) as child:
                deadline = time.monotonic() + 15
                while True:
                    pid, status, usage = os.wait4(child.pid, os.WNOHANG)
                    if pid:
                        break
                    if time.monotonic() > deadline:
                        child.kill()
                        self.fail("memory_allocate timed out")
                    time.sleep(0.01)
                child.returncode = os.waitstatus_to_exitcode(status)
                self.assertEqual(child.returncode, 0)
                peak = usage.ru_maxrss * 1024
        self.assertGreaterEqual(peak, 63 * 1024**2, "64 MiB buffer was not made resident")

    def test_directory_enumeration(self):
        trace = self.observe("directory_enumeration")
        if not WINDOWS:
            linux.check_directory(self, trace, "/")

    def test_process_enumeration(self):
        trace = self.observe("process_enumeration")
        if not WINDOWS:
            linux.check_directory(self, trace, "/proc")

    def test_dns_lookup(self):
        trace = self.observe("dns_lookup")
        if not WINDOWS:
            self.assertRegex(trace, r'\breadv?\(\d+</etc/hosts>, .*localhost')

    def test_thread_create(self):
        trace = self.observe("thread_create")
        # The Go unit test exercises the goroutine itself. Scheduler threads
        # already exist in the empty control and cannot identify that worker.
        if "-go-" not in self.dist.name:
            if WINDOWS:
                self.assertGreaterEqual(trace.threads, 1)
            else:
                self.assertEqual(len(re.findall(r'\bclone3?\(.*CLONE_THREAD', trace)), 1)

    def test_pipe_ipc(self):
        trace = self.observe("pipe_ipc")
        if WINDOWS:
            self.assertGreaterEqual(trace.written, len(PAYLOAD))
            self.assertGreaterEqual(trace.read, len(PAYLOAD))
        else:
            linux.check_pipe(self, trace, PAYLOAD)

    def network(self, name, *exchanges):
        if WINDOWS:
            windows.check_network(self, self.binary(name), self.env, self.work, exchanges)
        else:
            linux.check_network(self, self.observe(name), exchanges)

    def test_tcp_client(self):
        self.network("tcp_client", (PAYLOAD, b""))

    def test_tcp_server(self):
        self.network("tcp_server", (PAYLOAD, PAYLOAD))

    def test_http_client(self):
        self.network("http_client", (GET, REPLY), (POST, REPLY))

    def test_roster(self):
        cases = {name[5:] for name in dir(self) if name.startswith("test_")} - {"roster"}
        sources = {p.parent.name for p in Path(__file__).resolve().parents[1].glob("c/*/main.c")}
        self.assertEqual(cases, sources)
        self.assertEqual({self.binary(name).name for name in cases},
                         {f.name for f in self.dist.iterdir() if f.is_file() and f.suffix != ".dll"})


if __name__ == "__main__":
    PrimitiveTests.dist = Path(sys.argv.pop(1)).resolve()
    unittest.main(verbosity=2)
