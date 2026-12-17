"""Collect process, thread and resource evidence for a single Windows test run."""
import ctypes as ct
from ctypes import wintypes as w
from dataclasses import dataclass, field
from pathlib import PureWindowsPath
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
        while True:
            event = Event()
            check(kernel.WaitForDebugEvent(ct.byref(event), max(1, int((deadline - time.monotonic()) * 1000))))
            data = event.data
            resume = DBG_CONTINUE
            if event.kind == CREATE_PROCESS:
                live.add(event.pid)
                if data[0]:
                    kernel.CloseHandle(w.HANDLE(data[0]))
                if event.pid != proc.pid:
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
                    handle = w.HANDLE(int(proc._handle))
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
        output = proc.communicate(timeout=5)
        test.assertEqual(proc.returncode, 0, output)
        test.assertEqual(output, (b"", b""))
    return result
