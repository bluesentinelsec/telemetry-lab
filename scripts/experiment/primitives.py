"""Fresh tmon process per attempt on Linux or Windows; no detector-based selection."""
import json
import os
import signal
import subprocess
from pathlib import Path
from engine import MeasurementError


# Use the same released child for every launcher, even in a filtered plan.
EXEC_TARGET = ('windows-c-ucrt', 'empty')


def classify(raw, returncode):
    try:
        rows = [json.loads(line) for line in Path(raw).read_text(encoding='utf-8-sig').splitlines() if line.strip()]
        summaries = [r for r in rows if r.get('record') == 'summary']
        if len(summaries) != 1:
            raise ValueError('Expected exactly one summary')
        s = summaries[0]
        if s['target_exit_code'] != 0:
            return dict(status='behavior-failure', reason='Target exited unsuccessfully', summary=s)
        loss = s.get('dropped', s.get('lost'))
        if loss is None or loss != 0 or s['total_events'] <= 0 or returncode != 0:
            raise ValueError('Collector exit, loss counter, or event count failed')
        if not any(r.get('record') == 'event' for r in rows):
            raise ValueError('No event records')
        return dict(status='valid', summary=s, raw='telemetry.jsonl')
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        return dict(status='measurement-failure', reason=f'Invalid telemetry: {error}', raw='telemetry.jsonl')


WARM_UP = ('Windows: every primitive executable is created suspended and terminated before the first '
           'measurement, so the system has seen each file but none of its code has run')


def load_without_running(executable):
    """Create a Windows process suspended and terminate it before its first instruction.

    Windows checks every executable file against its application-compatibility database the
    first time the file is started and caches the answer. That first start loads apphelp.dll
    into the new process and adds registry and file activity that later starts do not have:
    in the v0.7.1 campaign a host's first run of a program emitted up to 1.5 times the events
    of its second for five of the eight builds. Creating the process is enough to fill the
    cache; flushing the cache or copying the file brings the heavier first start back.
    """
    import ctypes
    from ctypes import wintypes as w

    class StartupInfo(ctypes.Structure):
        _fields_ = [('cb', w.DWORD), ('reserved', w.LPWSTR), ('desktop', w.LPWSTR), ('title', w.LPWSTR),
                    ('x', w.DWORD), ('y', w.DWORD), ('x_size', w.DWORD), ('y_size', w.DWORD),
                    ('x_chars', w.DWORD), ('y_chars', w.DWORD), ('fill', w.DWORD), ('flags', w.DWORD),
                    ('show', w.WORD), ('reserved2', w.WORD), ('reserved3', ctypes.c_void_p),
                    ('stdin', w.HANDLE), ('stdout', w.HANDLE), ('stderr', w.HANDLE)]

    class ProcessInformation(ctypes.Structure):
        _fields_ = [('process', w.HANDLE), ('thread', w.HANDLE), ('pid', w.DWORD), ('tid', w.DWORD)]

    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateProcessW.argtypes = [w.LPCWSTR, w.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, w.BOOL, w.DWORD,
                                      ctypes.c_void_p, w.LPCWSTR, ctypes.POINTER(StartupInfo),
                                      ctypes.POINTER(ProcessInformation)]
    kernel.TerminateProcess.argtypes = [w.HANDLE, w.UINT]
    kernel.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]
    kernel.CloseHandle.argtypes = [w.HANDLE]
    startup = StartupInfo(); startup.cb = ctypes.sizeof(StartupInfo)
    created = ProcessInformation()
    CREATE_SUSPENDED, CREATE_NO_WINDOW = 0x4, 0x08000000
    if not kernel.CreateProcessW(str(executable), None, None, None, False, CREATE_SUSPENDED | CREATE_NO_WINDOW,
                                 None, None, ctypes.byref(startup), ctypes.byref(created)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        # The initial thread was never resumed, so no instruction of the program has run.
        if not kernel.TerminateProcess(created.process, 0):
            raise ctypes.WinError(ctypes.get_last_error())
        kernel.WaitForSingleObject(created.process, 5000)
    finally:
        kernel.CloseHandle(created.thread); kernel.CloseHandle(created.process)


class Primitives:
    def __init__(self, bundle, os_name, host, verify):
        self.bundle=Path(bundle); self.os=os_name; self.host=host; self.verify=verify

    def warm_up(self, slots, load=load_without_running):
        """Before any measurement, let Windows see every executable of the plan once.

        Done on every start of the runner, including a resume: it is cheap, and a host that
        rebooted or lost its cache is brought to the same state. Linux shows no such effect
        (first and second runs agree within 0.3%), so nothing is done there.
        """
        if self.os != 'windows':
            return []
        names = {(slot['config'], slot['case']) for slot in slots}
        if any(case == 'process_exec' for _, case in names):
            names.add(EXEC_TARGET)
        names = sorted(names)
        for config, case in names:
            load(self.bundle/'ttp-primitives'/config/(case+'.exe'))
        return [f'{config}/{case}.exe' for config, case in names]

    def prepare(self, slot, folder, retry=False):
        # A new tmon process/session is created for every attempt; frozen files are
        # rechecked before launch. Its summary certifies the new session's health.
        self.verify(slot)

    def execute(self, slot, folder):
        suffix = '.exe' if self.os == 'windows' else ''
        exe = self.bundle/'ttp-primitives'/slot['config']/(slot['case']+suffix)
        cmd = [str(self.bundle/'tmon'/('tmon'+suffix)), '--format','json','-o',str(folder/'telemetry.jsonl')]
        meta = dict(os=self.os, config=slot['config'], primitive=slot['case'], iteration=slot['repetition'],
                    host=self.host, language=slot['config'].split('-')[1], runtime='-'.join(slot['config'].split('-')[2:]))
        for key,value in meta.items(): cmd += ['--meta',f'{key}={value}']
        cmd += ['--', str(exe)]
        if self.os == 'windows' and slot['case'] == 'process_exec':
            config, case = EXEC_TARGET
            cmd.append(str(self.bundle/'ttp-primitives'/config/(case+'.exe')))
        # An ambiguous timeout is not automatically attributed to infrastructure.
        # Preserve it as a behavior failure rather than hide a possible runtime hang.
        try:
            with (folder/'stdout.txt').open('w') as stdout, (folder/'stderr.txt').open('w') as stderr:
                process = subprocess.Popen(cmd, stdout=stdout, stderr=stderr, start_new_session=os.name!='nt')
                try:
                    code = process.wait(timeout=180)
                except subprocess.TimeoutExpired:
                    if os.name == 'nt':
                        subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'],capture_output=True,timeout=30,check=True)
                    else:
                        os.killpg(process.pid,signal.SIGKILL)
                    process.wait(timeout=30)
                    raise
        except subprocess.TimeoutExpired:
            return dict(status='behavior-failure', reason='Timed out; target/collector cause requires investigation')
        except OSError as error:
            raise MeasurementError(f'Cannot start collector: {error}') from error
        self.verify(slot)
        return dict(classify(folder/'telemetry.jsonl', code), collector_exit_code=code)
