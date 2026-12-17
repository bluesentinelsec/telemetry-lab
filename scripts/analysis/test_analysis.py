"""Tests for the campaign analysis: the archive readers in measure.py and an end-to-end run of analyze.py on synthetic rows."""
import io, json, subprocess, sys, tarfile, tempfile, unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import measure  # noqa: E402
from provenance import validate

LCFG = ['linux-c-musl', 'linux-c-glibc', 'linux-rust-musl', 'linux-rust-gnu', 'linux-cpp-libstdcxx', 'linux-cpp-libcxx', 'linux-go-static', 'linux-go-cgo']
WCFG = ['windows-c-msvcrt', 'windows-c-ucrt', 'windows-rust-gnu', 'windows-rust-msvc-dynamic', 'windows-cpp-libstdcxx', 'windows-cpp-libcxx', 'windows-go-static', 'windows-go-cgo']
WB = ['msvcrt', 'ucrt', 'rust-gnu', 'rust-msvc-dynamic', 'libstdcxx', 'libcxx', 'go-static', 'go-cgo']


def tar_of(files):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w:gz') as t:
        for name, data in files.items():
            data = data if isinstance(data, bytes) else data.encode()
            info = tarfile.TarInfo(name); info.size = len(data); t.addfile(info, io.BytesIO(data))
    return buf.getvalue()


def jl(rows): return '\n'.join(json.dumps(r) for r in rows) + '\n'


class Readers(unittest.TestCase):
    def fetch(self, archives):
        def fake(key, dst): Path(dst).write_bytes(archives[key.rsplit('/', 2)[-2]])
        return mock.patch.object(measure, 'fetch', fake)

    def test_linux_primitive_rows_count_events_types_and_teardown(self):
        events = [dict(record='meta'), dict(record='event', kind='exec', ts_ns=1_000_000),
                  dict(record='event', kind='syscall', syscall='mmap', ts_ns=2_000_000), dict(record='event', kind='syscall', syscall='rt_sigaction', ts_ns=3_000_000),
                  dict(record='event', kind='syscall', syscall='exit_group', ts_ns=4_000_000), dict(record='event', kind='exit', ts_ns=5_000_000), dict(record='summary')]
        acc = [dict(attempt_id='run-1-attempt-01', attempt_number=1, config='linux-c-musl', case='empty', repetition=1)]
        archive = tar_of({'evidence/primitives/accepted.jsonl': jl(acc), 'evidence/primitives/accepted/run-1-attempt-01/telemetry.jsonl': jl(events)})
        with tempfile.TemporaryDirectory() as tmp, self.fetch({'primitives': archive}):
            measure.PFX = 'campaigns/x'
            row, = measure.primitives(dict(id='linux-000', path='linux/hosts/000'), 'linux', tmp)
        self.assertEqual(row['events'], 5)
        self.assertEqual(row['types'], {'process (exec/exit)': 2, 'memory': 1, 'signals': 1, 'process': 1})
        self.assertEqual(row['teardown'], 2)  # exit_group and the exit record
        self.assertEqual(row['span_ms'], 4.0)
        self.assertEqual(row['seq'], ['exec', 'mmap', 'rt_sigaction', 'exit_group', 'exit'])

    def composites(self, journal_container):
        def attempt(i, case, fired, start, cid):
            return dict(attempt_id=f'run-{i}-attempt-01', attempt_number=1, config='linux-go-cgo', case=case, mode='active', repetition=1,
                        measurement=dict(target_rule='Launch Privileged Container', target_fired=fired, valid=True, behavior_ok=True, batch='batches/b1',
                                         container_id=cid, started_ns=start, ended_ns=start + 5, matched_rules=[]))
        acc = [attempt(1, 'privileged_container_launch', False, 1_000_000_000, 'aaaaaaaaaaaa1111'), attempt(2, 'file_read', True, 3_000_000_000, 'bbbbbbbbbbbb2222')]
        journal = [dict(rule='Launch Privileged Container', time='1970-01-01T00:00:02.000000000Z', output_fields={'container.id': journal_container})]
        archive = tar_of({'evidence/composites/accepted.jsonl': jl(acc), 'evidence/composites/batches/b1/journal.jsonl': jl(journal),
                          'evidence/composites/accepted/run-2-attempt-01/measurement/alerts.json': json.dumps([dict(rule='Launch Privileged Container')])})
        with tempfile.TemporaryDirectory() as tmp, self.fetch({'composites': archive}):
            measure.PFX = 'campaigns/x'
            return measure.linux_composites(dict(id='linux-000', path='linux/hosts/000'), tmp)

    def test_container_launch_alert_on_a_child_container_is_rescored(self):
        launch, other = self.composites('cccccccccccc')  # the alert names a container the launch created
        self.assertIs(launch['fired'], False); self.assertIs(launch['rescored'], True)
        self.assertIsNone(other['rescored']); self.assertEqual(other['n_target'], 1)

    def test_container_launch_alert_on_a_measured_container_is_not_rescored(self):
        launch, _ = self.composites('bbbbbbbbbbbb')  # the alert belongs to another measured run's container
        self.assertIs(launch['rescored'], False)

    def test_falco_timestamps_parse_to_nanoseconds(self):
        self.assertEqual(measure.ns('1970-01-01T00:00:01.5Z'), 1_500_000_000)


def synthetic(root, hosts=4, reps=None, uniform=False):
    """Rows shaped like measure.py output: every build differs in volume, Go misses one Linux rule, Rust misses one Windows rule."""
    for sub in ('lp', 'lc', 'wp', 'wc'): (root / sub).mkdir(parents=True)
    reps = reps or [2] * hosts
    plan = dict(id='test-campaign', created='2026-10-01T11:30:00Z', seed=17,
                source={'release': 'v0.42.1'}, controller_commit='e' * 40,
                repetitions=sum(reps), expected={}, hosts={})
    for os in ('linux', 'windows'):
        plan[os] = dict(sha256='a' * 64)
        plan[os + '_version'] = '0.42.1'
        plan['hosts'][os] = []
    for h, count in enumerate(reps):
        lp, wp, lc, wc = [], [], [], []
        for rep in range(1, count + 1):
            for i, g in enumerate(LCFG):
                for case, extra in (('empty', 0), ('file_io', 9), ('tcp_client', 14), ('process_exec', 30)):
                    n = 10 * (i + 1) + extra + (h % 2 if 'go' in g else 0)
                    lp.append(dict(os='linux', host=f'linux-{h:03}', rep=rep, attempt=1, config=g, case=case, events=n, bytes=n * 200, types={'memory': n - 2, 'process': 2},
                                   type_bytes={'memory': (n - 2) * 200, 'process': 400}, names={'mmap': n - 2 - i, f'sys{i}': i, 'exit_group': 1, 'exit': 1}, span_ms=1.0,
                                   teardown=2, seq=['exec', 'exit'] if case == 'empty' and rep == 1 else None))
                for case, rule in (('reverse_shell', 'Redirect STDOUT/STDIN to Network Connection in Container'), ('file_read', 'Read sensitive file')):
                    hit = uniform or not (case == 'reverse_shell' and 'go' in g)
                    for mode in ('active', 'control'):
                        fired = hit if mode == 'active' else None
                        lc.append(dict(host=f'linux-{h:03}', rep=rep, attempt=1, config=g, case=case, mode=mode, target_rule=rule, fired=fired, rescored=None, batch='b', valid=True,
                                       behavior_ok=True, matched=[], alerts=int(bool(fired)), rules=[rule] if fired else [], n_target=int(bool(fired)), alert_bytes=900 * int(bool(fired)), duration_ms=5))
            for i, (g, b) in enumerate(zip(WCFG, WB)):
                for case, extra in (('empty', 0), ('file_io', 40)):
                    n = 300 + 60 * i + extra + (50 if rep == 1 and i > 3 else 0) + h % 3
                    wp.append(dict(os='windows', host=f'windows-{h:03}', rep=rep, attempt=1, config=g, case=case, events=n, bytes=n * 150, types={'syscall': n - 6, 'image': 5, 'process_stop': 1},
                                   type_bytes={'syscall': (n - 6) * 150}, names={'NtClose': n - 6 - i, f'Nt{i}': i, 'image:ntdll.dll': 1, f'image:rt{i}.dll': 1}, span_ms=8.0, teardown=None, seq=None))
                for case in ('local_identity', 'help_parent'):
                    for mode in ('active', 'control'):
                        alert = mode == 'active' and (uniform or 'rust' not in b or case != 'local_identity')
                        wc.append(dict(host=f'windows-{h:03}', rep=rep, profile='standard', build=b, case=case, mode=mode, outcome='alert' if alert else 'control-pass' if mode == 'control' else 'valid-miss',
                                       rule_id='r-' + case, capture=0, recovery=False, processes=1, events=20 + i, bytes=(20 + i) * 500, by_id={'1': 1, '5': 1, '7': 18 + i}, bytes_by_id={'1': 700, '5': 300, '7': (18 + i) * 500},
                                       image_loads=18 + i, n_dlls=18 + i, dlls=None, target_records=int(alert), target_ids={'1': 1} if alert else {}, target_bytes=700 * int(alert), alerts=int(alert),
                                       alert_rules=['Rule ' + case] if alert else [], alert_levels={'high': 1} if alert else {}))
        for sub, rows, name in (('lp', lp, 'linux'), ('lc', lc, 'linux'), ('wp', wp, 'windows'), ('wc', wc, 'windows')):
            host = name if len(reps) == 1 else f'{name}-{h:03}'
            for row in rows:
                row['host'] = host
            (root / sub / f'{host}.jsonl').write_text(jl(rows))
            if sub.endswith('p'):
                plan['hosts'][name].append(dict(id=host, repetitions=count, complete=True, accepted={}))
            group = 'primitives' if sub.endswith('p') else 'composites'
            plan['hosts'][name][h]['accepted'][group] = len(rows)
            plan['expected'].setdefault(name, {})[group] = len(rows) // count * sum(reps)
        (root / 'wc' / f'{host}.dll.json').write_text(json.dumps({b: {'ntdll.dll': 4, f'rt{i}.dll': 4} for i, b in enumerate(WB)}))


    (root / 'campaign.json').write_text(json.dumps(plan))
    (root / 'index.json').write_text(json.dumps(dict(plan, verified='2026-10-01T13:01:00Z', complete=True)))


class CampaignReport(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.m = root / 'm'
        self.out = root / 'out'

    def stage(self, script, *args):
        run = subprocess.run([sys.executable, str(HERE / script), *args], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr[-2000:])
        self.assertNotIn('RuntimeWarning', run.stderr)

    def report(self, reps, uniform=False):
        from pypdf import PdfReader
        synthetic(self.m, reps=reps, uniform=uniform)
        self.stage('analyze.py', self.m, self.out, 'test-campaign')
        self.stage('figs.py', self.out)
        (self.out / 'mechanisms.json').write_text(json.dumps(dict(campaign_id='test-campaign', sampled_hosts=['windows'])))
        pdf = self.out / 'paper.pdf'
        self.stage('paper.py', self.out, pdf)
        data = json.loads((self.out / 'facts.json').read_text())
        pages = PdfReader(pdf).pages
        self.assertEqual(len(pages), 6)
        content = ' '.join(page.extract_text() for page in pages)
        for value in ('test-campaign', 'v0.42.1', '2026-10-01T11:30:00Z',
                      f'{sum(reps)} repetitions', data['campaign']['manifest_sha256'],
                      f"{sum(data['rows'].values()):,} accepted measurements"):
            self.assertIn(value, content)
        self.assertNotIn('v0.9.0', content)
        self.assertNotIn('200 repetitions', content)
        return data

    def test_quick_start(self):
        facts = self.report([2], uniform=True)
        self.assertIsNone(facts['linux_primitives']['fingerprint'])
        self.assertIsNone(facts['windows_primitives']['icc_median'])
        self.assertTrue(facts['windows_first_run_effect'])
        self.assertEqual(facts['windows_detection']['differing'], {})

        image = self.out / 'fig/f2_floor.png'
        image.write_bytes(image.read_bytes() + b'changed')
        run = subprocess.run([sys.executable, str(HERE / 'paper.py'), self.out, self.out / 'other.pdf'],
                             text=True, capture_output=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('Figure digest mismatch', run.stderr)

    def test_one_observation_omits_variance(self):
        synthetic(self.m, reps=[1])
        self.stage('analyze.py', self.m, self.out)
        facts = json.loads((self.out / 'facts.json').read_text())
        self.assertIsNone(facts['linux_primitives']['cv'])
        self.assertIsNone(facts['windows_primitives']['kruskal'])
        self.assertIsNone(facts['sysmon']['cv'])

    def test_three_hosts_one_run_each(self):
        facts = self.report([1, 1, 1])
        self.assertIsNone(facts['windows_first_run_effect'])
        self.assertIsNone(facts['sysmon']['events_per_run_by_rep'])
        self.assertIsNone(facts['linux_primitives']['kruskal'])
        self.assertIsNone(facts['linux_primitives']['rep1_over_rep2'])
        self.assertEqual(facts['linux_primitives']['fingerprint']['test_runs'], 32)

    def test_uneven_pool_compares_only_paired_hosts(self):
        synthetic(self.m, reps=[2, 1])
        self.stage('analyze.py', self.m, self.out)
        facts = json.loads((self.out / 'facts.json').read_text())
        self.assertEqual(facts['windows_first_primitives']['runs_per_cell'], 1)
        self.assertEqual(facts['windows_first_run_effect']['C msvcrt']['first'], 300)
        self.assertIsNone(facts['windows_first_primitives']['cv'])
        self.assertIsNone(facts['windows_primitives']['icc_median'])

    def test_wrong_campaign_incomplete_index_and_duplicate_rows_are_rejected(self):
        synthetic(self.m, reps=[1])
        rows = [json.loads(line) for line in (self.m / 'lp/linux.jsonl').read_text().splitlines()]
        cohort = {'linux': {'primitives': rows}}
        with self.assertRaisesRegex(ValueError, 'requested campaign'):
            validate(self.m, cohort, 'some-other-campaign')
        with self.assertRaisesRegex(ValueError, 'row counts'):
            validate(self.m, {'linux': {'primitives': rows[:-1]}})
        rows[1] = rows[0]
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            validate(self.m, cohort)
        index = self.m / 'index.json'
        index.write_text(json.dumps(dict(json.loads(index.read_text()), complete=False)))
        with self.assertRaisesRegex(ValueError, 'verification failed'):
            validate(self.m, cohort)


class Analyze(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(); root = Path(cls.tmp.name)
        synthetic(root / 'm')
        run = subprocess.run([sys.executable, str(HERE / 'analyze.py'), str(root / 'm'), str(root / 'out')], capture_output=True, text=True)
        assert run.returncode == 0, run.stderr[-2000:]
        cls.facts = json.loads((root / 'out' / 'facts.json').read_text())
        cls.out = root / 'out'

    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()

    def test_repetitions_and_hosts_come_from_the_data(self):
        self.assertEqual(self.facts['repetitions'], 8); self.assertEqual(self.facts['hosts'], {'linux': 4, 'windows': 4})
        self.assertEqual(self.facts['linux_primitives']['runs_per_cell'], 8)

    def test_floor_is_the_median_empty_program_and_ratio_spans_builds(self):
        lp = self.facts['linux_primitives']
        self.assertEqual(lp['floor']['C musl'], 10); self.assertEqual(lp['floor']['C++ libcxx'], 60)
        self.assertEqual(lp['floor_ratio'], round(lp['floor']['Go cgo'] / 10, 1))

    def test_a_rule_missed_by_one_language_is_reported_as_differing(self):
        d = self.facts['linux_detection']
        self.assertEqual(list(d['differing_rules']), ['reverse_shell'])
        self.assertEqual(d['differing_rules']['reverse_shell']['fired'], {'C musl': 8, 'C glibc': 8, 'Rust musl': 8, 'Rust gnu': 8, 'C++ libstdcxx': 8, 'C++ libcxx': 8, 'Go static': 0, 'Go cgo': 0})
        self.assertEqual(d['rules_uniform_all_fire'], 1); self.assertEqual(d['control_alerts'], 0)
        w = self.facts['windows_detection']
        self.assertEqual(list(w['differing']), ['standard/local_identity'])
        self.assertEqual(w['differing']['standard/local_identity']['alerts']['Rust gnu'], 0)

    def test_windows_first_execution_effect_is_separated_by_repetition(self):
        fr = self.facts['windows_first_run_effect']
        self.assertEqual(fr['C msvcrt']['first'], fr['C msvcrt']['second'])
        self.assertEqual(fr['Go cgo']['first'] - fr['Go cgo']['second'], 50)

    def test_build_is_recoverable_from_the_event_name_histogram(self):
        self.assertEqual(self.facts['linux_primitives']['fingerprint']['histogram_accuracy'], 1.0)

    def test_figures_render_from_the_facts(self):
        try:
            import matplotlib  # noqa: F401
        except ImportError:
            self.skipTest('matplotlib is not installed')
        run = subprocess.run([sys.executable, str(HERE / 'figs.py'), str(self.out)], capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stderr[-2000:])
        self.assertEqual(len(list((self.out / 'fig').glob('f*.png'))), 7)

    def test_sysmon_build_specific_modules_exclude_the_common_ones(self):
        self.assertEqual(self.facts['sysmon']['runtime_dlls']['C ucrt'], ['rt1.dll'])


if __name__ == '__main__':
    unittest.main()
