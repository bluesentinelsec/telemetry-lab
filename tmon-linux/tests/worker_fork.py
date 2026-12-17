"""Exercise the live kernel path with a non-leader fork and a child that never execs."""
import json
import subprocess
import sys

target = """
import os, threading
def worker():
    child = os.fork()
    if not child:
        os._exit(0)
    os.waitpid(child, 0)
t = threading.Thread(target=worker)
t.start()
t.join()
"""
for follow in (True, False):
    flags = [] if follow else ['--no-follow']
    raw = subprocess.check_output([sys.argv[1], '--format', 'json', *flags, '--',
                                   sys.executable, '-c', target], timeout=30)
    rows = [json.loads(line) for line in raw.splitlines()]
    events = [r for r in rows if r['record'] == 'event']
    parent = next(r['pid'] for r in events if r['kind'] == 'exec')
    forks = [r for r in events if r['kind'] == 'fork']
    thread, child = forks
    assert thread['pid'] == child['pid'] == parent, forks
    assert thread['child_pid'] == child['tid'] != parent, forks
    expected = {parent, child['child_pid']} if follow else {parent}
    assert {e['pid'] for e in events} == expected
    assert {e['pid'] for e in events if e['kind'] == 'exit'} == expected
    assert rows[-1]['processes'] == len(expected) and rows[-1]['dropped'] == 0, rows[-1]
