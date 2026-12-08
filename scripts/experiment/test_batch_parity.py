"""The batch path must prepare, attribute and clean up every case exactly as the single path does.

Both paths run against a fake Docker/host that records every command. For each manifest case
and mode, the commands that set up fixtures, peers and containers, find deployed children and
clean up must be identical, so a fixture added to the single path cannot be skipped by batches.
"""
import json
import os
import re
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from batch_composites import LinuxBatch
from composites import load

HARNESS = Path(__file__).resolve().parents[2]/'ttp-composite/linux/harness'
FUTURE = '2099-01-01T00:00:00.000000000Z'


class FakeHost:
    def __init__(self, root, cov, children=(), log=''):
        self.root, self.cov, self.children, self.log = root, cov, list(children), log
        self.calls, self.ids, self.count = [], {}, 0

    def new_id(self, kind):
        self.count += 1
        value = f'{self.count:012x}'.ljust(64, 'f' if kind == 'PEER' else 'a')
        self.ids[value] = f'{kind}{self.count}'
        return value

    def run(self, args, **kwargs):
        args = [str(a) for a in args]
        self.calls.append(args)
        out = ''
        if kwargs.get('timeout') == 20:  # the measured execution
            case = getattr(self, 'case_id', None) or next(c for c in self.cases if c in ' '.join(args))
            out = ('CONTROL_OK ' if '--control' in args or args[-1] == 'control' else 'CASE_OK ') + case + '\n'
        elif args[:2] == ['docker', 'create']:
            out = self.new_id('CID')
        elif args[:3] == ['docker', 'run', '-d']:
            out = self.new_id('PEER')
        elif args[:3] == ['docker', 'image', 'inspect']:
            out = 'sha256:base'
        elif args[:2] == ['docker', 'events']:
            self.event_reads = getattr(self, 'event_reads', 0) + 1
            # A daemon whose history has rolled over no longer reports the earlier children.
            forgotten = getattr(self, 'history_reads', None) is not None and self.event_reads > self.history_reads
            out = '\n'.join(list(self.ids) + ([] if forgotten else self.children))
        elif args[0] == 'journalctl':
            out = self.log if '--after-cursor' in args else '-- cursor: c'
        elif args[:2] == ['modinfo', '-n']:
            module = self.root/'ts_kmp.ko'
            module.write_bytes(b'module')
            out = str(module)
        elif args[0] == 'losetup' and '--find' in args:
            out = '/dev/loop9'
        if not kwargs.get('text'):
            out = out.encode()
        return subprocess.CompletedProcess(args, 0, out, b'' if isinstance(out, bytes) else '')

    def normalized(self, outputs):
        """Setup/cleanup commands with run-specific identifiers replaced by stable tokens."""
        result = []
        for args in self.calls:
            if args[0] in ('journalctl', 'systemctl'):
                continue
            text = ' \x00'.join(args)
            for path in outputs:
                text = text.replace(str(path.resolve()), 'OUT').replace(str(path), 'OUT')
            for value, token in self.ids.items():
                text = text.replace(value, token)
            text = re.sub(r'(labcov|full)-[0-9a-f]{16}', 'NAME', text)
            text = re.sub(r'--(since|until) \x00\S+', r'--\1 T', text)
            parts = text.split(' \x00')
            if parts[:3] == ['docker', 'rm', '-f']:
                parts = parts[:3] + sorted(parts[3:])
            result.append(tuple(parts))
        # Identifiers are numbered in creation order, which matches between paths.
        return sorted(result)


def batch_adapter(cov, manifest):
    adapter = object.__new__(LinuxBatch)
    adapter.cov, adapter.image, adapter.verify = cov, 'sha256:image', lambda slot: None
    adapter.cases = {c['id']: c for c in manifest['cases']}
    adapter.cases['negative'] = {'id': 'negative'}
    return adapter


@unittest.skipIf(os.name == 'nt', 'The Linux harness verifies LF checksums of its pinned rules; it runs on Linux only')
class BatchParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cov = load(HARNESS/'run.py', 'linux_coverage_parity')
        cls.manifest = cls.cov.validate()  # verified once; every call below reuses it

    def patched(self, host, root):
        cov = self.cov
        return [patch.object(subprocess, 'run', side_effect=host.run), patch.object(time, 'sleep'),
                patch.object(cov, 'detector_state', return_value={}), patch.object(cov, 'health_ok', return_value=True),
                patch.object(cov, 'LAB_STATE', root/'lab-state'), patch.object(cov, 'validate', return_value=self.manifest)]

    def run_paths(self, case_id, mode, root):
        adapter = batch_adapter(self.cov, self.manifest)
        case = dict(adapter.cases[case_id], control=mode == 'control')
        single_host, batch_host = FakeHost(root, self.cov), FakeHost(root, self.cov)
        for host in (single_host, batch_host):
            host.case_id = case_id
        single_out = root/'single'/f'{case_id}-{mode}'
        mocks = self.patched(single_host, root)
        for m in mocks: m.start()
        try:
            self.cov.execute(case, 'linux-c-glibc', single_out, 'sha256:image')
        finally:
            for m in mocks: m.stop()
        folder = root/'runs'/f'{case_id}-{mode}'; folder.mkdir(parents=True)
        batch = root/'batches'/f'{case_id}-{mode}'; batch.mkdir(parents=True)
        slot = dict(case=case_id, config='linux-c-glibc', mode=mode, repetition=1)
        mocks = self.patched(batch_host, root)
        for m in mocks: m.start()
        try:
            results = adapter.execute_batch([slot], [folder], batch)
        finally:
            for m in mocks: m.stop()
        self.assertEqual(results[0]['status'], 'valid', (case_id, mode, results[0]))
        return single_host.normalized([single_out]), batch_host.normalized([folder/'measurement'])

    def test_every_case_is_prepared_and_cleaned_identically(self):
        cases = [c['id'] for c in self.manifest['cases']] + ['negative']
        for case_id in cases:
            for mode in (('active',) if case_id == 'negative' else ('active', 'control')):
                with self.subTest(case=case_id, mode=mode), tempfile.TemporaryDirectory() as temp:
                    single, batch = self.run_paths(case_id, mode, Path(temp))
                    self.assertEqual(batch, single)

    def test_fixture_case_sets_reach_the_batch_path(self):
        # The case sets this PR fixes; each must issue its own fixture command in a batch.
        expectations = {'netcat_exec': ('docker', 'run', '-d'), 'ssh_nonstandard': ('docker', 'run', '-d'),
                        'kernel_module_load': ('modinfo', '-n'), 'block_device_read': ('losetup', '--find'),
                        'root_container_launch': ('docker', 'events')}
        self.assertLessEqual({'netcat_exec', 'ssh_nonstandard'}, self.cov.PEER_CASES)
        self.assertIn('root_container_launch', self.cov.DEPLOY_CASES)
        for case_id, prefix in expectations.items():
            with self.subTest(case=case_id), tempfile.TemporaryDirectory() as temp:
                _, batch = self.run_paths(case_id, 'active', Path(temp))
                self.assertTrue(any(call[:len(prefix)] == prefix for call in batch), batch)

    def test_shared_batch_attributes_children_and_peers_to_their_own_runs(self):
        cov = self.cov
        adapter = batch_adapter(cov, self.manifest)
        rule = {c['id']: c.get('rule') for c in self.manifest['cases']}
        child = 'c' * 64
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            host = FakeHost(root, cov, children=[child])
            host.cases = sorted(adapter.cases, key=len, reverse=True)
            slots = [dict(case=c, config='linux-c-glibc', mode='active', repetition=1)
                     for c in ('root_container_launch', 'netcat_exec', 'dev_file')]
            folders = []
            for slot in slots:
                folder = root/'runs'/slot['case']; folder.mkdir(parents=True); folders.append(folder)
            batch = root/'batches'/'b'; batch.mkdir(parents=True)
            # Container IDs are issued in order: measured deploy (1), measured netcat (2), its peer (3), dev_file (4).
            ids = {'deploy': f'{1:012x}'.ljust(64, 'a'), 'peer': f'{3:012x}'.ljust(64, 'f'), 'other': f'{4:012x}'.ljust(64, 'a')}
            def alert(cid, name):
                return json.dumps({'rule': name, 'time': FUTURE, 'output_fields': {'container.id': cid[:12]}})
            host.log = '\n'.join([alert(child, rule['root_container_launch']), alert(ids['peer'], rule['netcat_exec']),
                                  alert(ids['other'], rule['root_container_launch'])])
            mocks = self.patched(host, root)
            for m in mocks: m.start()
            try:
                results = adapter.execute_batch(slots, folders, batch)
            finally:
                for m in mocks: m.stop()
            deploy, netcat, other = (r['measurement'] for r in results)
            self.assertTrue(all(r['status'] == 'valid' for r in results), results)
            self.assertTrue(deploy['target_fired'])
            self.assertEqual(deploy['child_container_ids'], [child])
            self.assertFalse(netcat['target_fired'])
            self.assertEqual(netcat['peer_container_id'], ids['peer'])
            peer_alerts = json.loads((folders[1]/'measurement/peer-alerts.json').read_text())
            self.assertEqual([a['rule'] for a in peer_alerts], [rule['netcat_exec']])
            self.assertEqual(other['matched_rules'], [rule['root_container_launch']])
            self.assertEqual(other['child_container_ids'], [])
            cleanup = json.loads((batch/'cleanup.json').read_text())
            self.assertEqual(cleanup['errors'], [])
            self.assertEqual(cleanup['peers'], [ids['peer']])
            removed = {a for call in host.calls if call[:3] == ['docker', 'rm', '-f'] for a in call[3:]}
            self.assertLessEqual({ids['deploy'], ids['peer'], ids['other'], child}, removed)

    def test_children_are_read_before_the_daemon_history_rolls_over(self):
        # Docker keeps only its latest events. A sixteen-run capture can push an early run's
        # create event out before the capture ends, so the child is read as soon as its run ends.
        cov = self.cov
        adapter = batch_adapter(cov, self.manifest)
        rule = {c['id']: c.get('rule') for c in self.manifest['cases']}
        child = 'c' * 64
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            host = FakeHost(root, cov, children=[child])
            host.history_reads = 1  # only the read made right after the run still sees the child
            host.cases = sorted(adapter.cases, key=len, reverse=True)
            slots = [dict(case=c, config='linux-c-glibc', mode='active', repetition=1) for c in ('root_container_launch', 'dev_file')]
            folders = []
            for slot in slots:
                folder = root/'runs'/slot['case']; folder.mkdir(parents=True); folders.append(folder)
            batch = root/'batches'/'b'; batch.mkdir(parents=True)
            host.log = json.dumps({'rule': rule['root_container_launch'], 'time': FUTURE, 'output_fields': {'container.id': child[:12]}})
            mocks = self.patched(host, root)
            for m in mocks: m.start()
            try:
                results = adapter.execute_batch(slots, folders, batch)
            finally:
                for m in mocks: m.stop()
            deploy = results[0]['measurement']
            self.assertTrue(deploy['target_fired'])
            self.assertEqual(deploy['child_container_ids'], [child])
            removed = {a for call in host.calls if call[:3] == ['docker', 'rm', '-f'] for a in call[3:]}
            self.assertIn(child, removed)  # cleanup does not depend on the history either


if __name__ == '__main__':
    unittest.main()
