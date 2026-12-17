"""Collect process, thread and resource evidence for a single Windows test run."""
import ctypes as ct
from ctypes import wintypes as w
from dataclasses import dataclass, field
from pathlib import PureWindowsPath
import os
import subprocess
import time

kernel = ct.WinDLL("kernel32", use_last_error=True)
psapi = ct.WinDLL("psapi", use_last_error=True)
DEBUG_PROCESS = 1
EXCEPTION, CREATE_THREAD, CREATE_PROCESS, EXIT_THREAD, EXIT_PROCESS, LOAD_DLL = range(1, 7)
DBG_CONTINUE = 0x10002
DBG_EXCEPTION_NOT_HANDLED = 0x80010001


class Event(ct.Structure):
    # DEBUG_EVENT's union starts at a pointer-aligned offset. Only the
    # initial fields of each event type are needed. EXCEPTION_RECORD is
    # the largest union member.
    _fields_ = [("kind", w.DWORD), ("pid", w.DWORD), ("tid", w.DWORD),
                ("data", ct.c_size_t * 40)]


class Memory(ct.Structure):
    _fields_ = [("cb", w.DWORD), ("faults", w.DWORD), ("peak", ct.c_size_t),
                ("remaining", ct.c_size_t * 7)]


@dataclass
class Observations:
    children: list = field(default_factory=list)
    threads: int = 0
    peak: int = 0
    read: int = 0
    written: int = 0


def check(ok):
    if not ok:
        raise ct.WinError(ct.get_last_error())


def observe(test, binary, args, env, folder):
    # Debug events arrive even for a shell or worker that exits before a
    # process snapshot could see it. Only follow the test's own process tree.
    result = Observations()
    deadline = time.monotonic() + 30
    with subprocess.Popen([binary, *args], cwd=folder, env=env, creationflags=DEBUG_PROCESS,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
        live = set()
        try:
            while True:
                event = Event()
                check(kernel.WaitForDebugEvent(ct.byref(event), max(1, int((deadline - time.monotonic()) * 1000))))
                data = event.data
                resume = DBG_CONTINUE
                if event.kind == CREATE_PROCESS:
                    live.add(event.pid)
                    if data[0]:
                        kernel.CloseHandle(w.HANDLE(data[0]))
                    if event.pid == proc.pid:
                        handle = w.HANDLE(data[1])
                    else:
                        name = ct.create_unicode_buffer(32768)
                        length = w.DWORD(len(name))
                        check(kernel.QueryFullProcessImageNameW(w.HANDLE(data[1]), 0, name, ct.byref(length)))
                        result.children.append(PureWindowsPath(name.value).name.lower())
                elif event.kind == LOAD_DLL and data[0]:
                    kernel.CloseHandle(w.HANDLE(data[0]))
                elif event.kind == CREATE_THREAD and event.pid == proc.pid:
                    result.threads += 1
                elif event.kind == EXIT_PROCESS:
                    live.remove(event.pid)
                    if event.pid == proc.pid:
                        test.assertFalse(live, "parent exited with a live child")
                        mem = Memory(ct.sizeof(Memory))
                        check(psapi.GetProcessMemoryInfo(handle, ct.byref(mem), mem.cb))
                        result.peak = mem.peak
                        counters = (ct.c_uint64 * 6)()
                        check(kernel.GetProcessIoCounters(handle, ct.byref(counters)))
                        result.read, result.written = counters[3:5]
                elif event.kind == EXCEPTION and data[0] & 0xffffffff != 0x80000003:
                    resume = DBG_EXCEPTION_NOT_HANDLED
                check(kernel.ContinueDebugEvent(event.pid, event.tid, resume))
                if not live:
                    break
        except BaseException:
            # A debuggee cannot finish exiting until its debugger releases it.
            for pid in live | {proc.pid}:
                kernel.DebugActiveProcessStop(pid)
            proc.kill()
            raise
        output = proc.communicate(timeout=5)
        test.assertEqual(proc.returncode, 0, output)
        test.assertEqual(output, (b"", b""))
    return result


def check_network(test, binary, env, folder, exchanges):
    # Process I/O counters omit Winsock traffic. Capture only network metadata
    # for the duration of this case and select TCP/IPv4 sends by payload PID.
    session = f"PrimitiveTest-{os.getpid()}"
    subprocess.run(["logman", "start", session, "-ets", "-p", "Microsoft-Windows-Kernel-Network",
                    "-o", "network.etl"], cwd=folder, check=True, timeout=15)
    try:
        with subprocess.Popen([binary], cwd=folder, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE) as child:
            try:
                output = child.communicate(timeout=15)
            except subprocess.TimeoutExpired:
                child.kill()
                raise
            test.assertEqual(child.returncode, 0, output)
            test.assertEqual(output, (b"", b""))
    finally:
        subprocess.run(["logman", "stop", session, "-ets"], check=True, timeout=15)

    # Event 10 fields are PID, size, destination/source IPv4 and ports.
    script = r"""
    $ErrorActionPreference = 'Stop'
    Get-WinEvent -Oldest -Path .\network.etl | Where-Object Id -eq 10 | ForEach-Object {
        $_.Properties.Value[0..5] -join ' '
    }
    """
    rows = subprocess.check_output(["powershell", "-NoProfile", "-Command", script],
                                   cwd=folder, timeout=20, text=True)
    streams = {}
    listener = None
    for line in rows.splitlines():
        pid, size, dst, src, dport, sport = line.split()
        if int(pid) == child.pid:
            test.assertEqual((src, dst), ("16777343", "16777343"))  # 127.0.0.1
            if listener is None:
                listener = dport
            test.assertIn(listener, (sport, dport))
            request = dport == listener
            client = sport if request else dport
            totals = streams.setdefault(client, [0, 0])
            totals[0 if request else 1] += int(size)
    test.assertEqual(list(streams.values()), [[len(req), len(resp)] for req, resp in exchanges])
