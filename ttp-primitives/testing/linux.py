"""Observe the staged binary, including its descendants, without changing it."""
import ast
import re
import subprocess


def observe(test, binary, args, env, folder):
    log = folder / "calls"
    # -z prints successful calls on completion, avoiding split unfinished/resumed
    # lines across goroutines. -yy associates descriptors with files and peers.
    result = subprocess.run(
        ["strace", "-f", "-qq", "-z", "-yy", "-s", "256", "-o", log, binary, *args],
        cwd=folder, capture_output=True, env=env, timeout=30)
    test.assertEqual(result.returncode, 0, result.stderr)
    test.assertEqual((result.stdout, result.stderr), (b"", b""))
    return log.read_text(errors="replace")


def images(trace):
    return re.findall(r'^(\d+)\s+execve\("([^"]+)", \[(.*?)\]', trace, re.M)


def check_spawn(test, trace):
    launches = images(trace)
    test.assertEqual(len(launches), 2, launches)
    child, path, args = launches[1]
    test.assertNotEqual(child, launches[0][0])
    test.assertEqual(path, "/bin/sh")
    test.assertRegex(args, r'^"(?:/bin/)?sh", "-c", (?:"--", )?"true"$')
    test.assertRegex(trace, rf'wait4\({child}, .*WEXITSTATUS.* == 0|waitid\(.*si_pid={child}, .*si_status=0')


def check_directory(test, trace, path):
    reads = re.findall(r'getdents(?:64)?\(\d+<' + path + r'>, .* = (\d+)', trace)
    test.assertTrue(reads and int(reads[0]) > 0, f"No entries read from {path}")
    test.assertEqual(reads[-1], "0", "stopped before end of directory")


def transfers(trace, descriptor):
    """Return actual bytes by direction, including vectored stdio on musl."""
    calls = re.compile(r'\b(readv?|writev?|sendto|recvfrom)\(\d+<(' + descriptor +
                       r')>, (.*)\)\s+= (\d+)$', re.M)
    for op, fd, args, size in calls.findall(trace):
        if int(size):
            data = b"".join(ast.literal_eval('b' + s) for s in re.findall(r'"(?:[^"\\]|\\.)*"', args))
            yield ("send" if op.startswith(("write", "send")) else "recv", fd, data[:int(size)])


def check_file(test, trace, payload):
    pattern = r'[^>]*?/ttp_file_io[^>]*\.dat'
    ops = list(transfers(trace, pattern))
    test.assertTrue(ops, "no temp file I/O")
    path = ops[0][1]
    test.assertEqual(ops, [("send", path, payload), ("recv", path, payload)])
    opens = [line for line in trace.splitlines() if path in line and re.search(r'\bopen(at)?\(', line)]
    test.assertEqual(len(opens), 2, opens)
    test.assertIn("O_CREAT", opens[0])
    test.assertIn("O_RDONLY", opens[1])
    test.assertRegex(trace, r'unlink(at)?\(.*"' + re.escape(path) + '"')


def check_pipe(test, trace, payload):
    ops = list(transfers(trace, r'pipe:\[\d+\]'))
    test.assertTrue(ops, "no pipe I/O")
    pipe = ops[0][1]
    test.assertRegex(trace, r'\bpipe2?\(.*' + re.escape(pipe))
    test.assertEqual(ops, [("send", pipe, payload), ("recv", pipe, payload)])


def check_network(test, trace, exchanges):
    test.assertRegex(trace, r'bind\(.*sin_port=htons\(0\).*127\.0\.0\.1')
    listener = re.search(r'listen\(\d+<TCP:\[(127\.0\.0\.1:\d+)\]', trace)
    test.assertIsNotNone(listener, "missing loopback listener")
    test.assertEqual(len(re.findall(r'\baccept4?\(', trace)), len(exchanges))
    # Each connection has two views. Compare both byte streams, allowing
    # segmentation and partial reads without losing the endpoints.
    streams = {}
    for op, fd, data in transfers(trace, r'TCP:\[127\.0\.0\.1:\d+->127\.0\.0\.1:\d+\]'):
        src, dst = fd[5:-1].split("->")
        test.assertIn(listener[1], (src, dst))
        client = src if dst == listener[1] else dst
        direction = "request" if (src == client) == (op == "send") else "reply"
        stream = streams.setdefault(client, {})
        key = (direction, op)
        stream[key] = stream.get(key, b"") + data
    test.assertEqual(len(streams), len(exchanges), streams)
    for actual, (request, reply) in zip(streams.values(), exchanges):
        expected = {("request", op): request for op in ("send", "recv")}
        if reply:
            expected.update({("reply", op): reply for op in ("send", "recv")})
        test.assertEqual(actual, expected)
