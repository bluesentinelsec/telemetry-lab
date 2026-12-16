"""Unit tests for the hands-off campaign controller and the host status helper."""
import json
import re
import subprocess
import sys
import unittest
from unittest import mock
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE / 'campaign'))
import campaign  # noqa: E402
import campaign_status  # noqa: E402


def write_cohort(root, cohort, planned, attempts, accepted, summary=None, done=False):
    out = root / 'evidence' / cohort
    out.mkdir(parents=True)
    plan = dict(max_retries=8, retry_delay=0, round_delay=60, attempts_per_round=3, planned_runs=planned,
                batch_size=1, slots=[dict(run_id=f'run-{i:07d}') for i in range(1, planned + 1)])
    (out / 'plan.json').write_text(json.dumps(plan, indent=2))
    (out / 'attempts.jsonl').write_text(''.join('{}\n' for _ in range(attempts)))
    (out / 'accepted.jsonl').write_text(''.join('{}\n' for _ in range(accepted)))
    if summary:
        (out / 'summary.json').write_text(json.dumps(summary))
    (root / 'state').mkdir(exist_ok=True)
    if done:
        (root / 'state' / f'{cohort}.done').touch()


class UploadTests(unittest.TestCase):
    """A dropped connection during the input upload must not end a launch."""

    def upload(self, results, size=5):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'inputs.zip'; path.write_bytes(b'x' * size)
            aws = campaign.Aws('us-west-2'); copies = []

            def call(*args, check=True):
                if args[:2] == ('s3', 'cp'):
                    copies.append(args)
                    outcome = results[len(copies) - 1]
                    if outcome == 'drop':
                        raise RuntimeError('aws s3 cp x failed: Connection was closed')
                    return ''
                return json.dumps({'ContentLength': results[len(copies) - 1]})
            with mock.patch.object(campaign.Aws, '__call__', side_effect=call, autospec=False), \
                    mock.patch.object(campaign.time, 'sleep') as sleep, mock.patch('builtins.print') as shown:
                try:
                    aws.put(path, 'bucket', 'key')
                    error = None
                except RuntimeError as raised:
                    error = raised
            return len(copies), sleep.call_count, shown.call_count, error

    def test_a_failed_upload_is_repeated_until_it_succeeds(self):
        copies, pauses, shown, error = self.upload(['drop', 5])
        self.assertIsNone(error)
        self.assertEqual((copies, pauses, shown), (2, 1, 1))

    def test_an_upload_of_the_wrong_size_is_repeated(self):
        copies, _, _, error = self.upload([3, 5])
        self.assertIsNone(error)
        self.assertEqual(copies, 2)

    def test_an_upload_that_succeeds_is_not_repeated(self):
        self.assertEqual(self.upload([5]), (1, 0, 0, None))

    def test_the_last_failure_is_raised(self):
        copies, pauses, _, error = self.upload(['drop'] * 4)
        self.assertEqual((copies, pauses), (4, 3))
        self.assertIn('Connection was closed', str(error))


class PlanningTests(unittest.TestCase):
    def test_campaign_id_matches_the_cdk_contract(self):
        cid = campaign.campaign_id('v0.4.0')
        self.assertRegex(cid, r'^\d{8}T\d{6}Z-v0-4-0$')
        self.assertRegex(cid, r'^[A-Za-z0-9-]{8,64}$')
        self.assertRegex(campaign.campaign_id('/tmp/some dir/' + 'x' * 80), r'^[A-Za-z0-9-]{8,64}$')

    def test_expected_counts_cover_every_case_build_mode_and_repetition(self):
        linux = dict(primitives=['p'] * 13, configs=['c'] * 8, composites=['k'] * 67, composite_configs=['c'] * 8)
        windows = dict(primitives=['p'] * 12, configs=['c'] * 6)
        profiles = [dict(profile='standard', cases=['s'] * 50), dict(profile='network', cases=['n'] * 3),
                    dict(profile='version', cases=['v']), dict(profile='blocking', cases=['b']),
                    dict(profile='local', cases=['l'])]
        counts = campaign.expected_counts(linux, windows, profiles, 200)
        # Linux composites: 67 cases x active/control + one negative control, per build.
        self.assertEqual(counts['linux'], {'primitives': 13 * 8 * 200, 'composites': (67 * 2 + 1) * 8 * 200})
        self.assertEqual(counts['windows'], {'composites': 56 * 2 * 8 * 200, 'primitives': 12 * 6 * 200})
        one = campaign.expected_counts(linux, windows, profiles, 1)
        self.assertEqual(sum(one['linux'].values()) + sum(one['windows'].values()), 104 + 1080 + 896 + 72)

    def test_deploy_context_selects_the_paired_single_host_campaign(self):
        context = campaign.cdk_context('Stack', 'us-west-2', Path('/x/campaign.json'), Path('/x/single-host.zip'), 'ami-1')
        self.assertEqual(context['campaignFile'], '/x/campaign.json')
        self.assertEqual(context['qualificationPayload'], '/x/single-host.zip')
        for key in ('singleHostCampaign', 'windowsQualificationOnly', 'uncommonPortFixture', 'natEgress'):
            self.assertEqual(context[key], 'true')
        self.assertEqual(context['windowsAmiId'], 'ami-1')
        self.assertNotIn('debianAmiId', context)
        self.assertNotIn('diskGiB', context)


class SourceTests(unittest.TestCase):
    def test_branch_only_selects_ci_artifacts(self):
        from unittest import mock
        with mock.patch.object(sys, 'argv', ['campaign.py', 'start', '--release', 'v0.5.1', '--branch', 'feat/x']), \
                mock.patch('sys.stderr'), self.assertRaises(SystemExit):
            campaign.main()
        import ci_components
        # Only the workflow absent from the feature branch should use main.
        with mock.patch.object(ci_components, 'WORKFLOWS', ('build-c', 'build-go')), \
                mock.patch.object(subprocess, 'check_output', side_effect=[
                    '[{"databaseId": 11}]', '[]', '[{"databaseId": 22}]']) as gh:
            runs = ci_components.select_runs(campaign.REPO, 'feat/x', {})
        self.assertEqual(runs, {'build-c': 11, 'build-go': 22})
        commands = [call.args[0] for call in gh.call_args_list]
        self.assertEqual([cmd[cmd.index('--branch') + 1] for cmd in commands], ['feat/x', 'feat/x', 'main'])
        for cmd in commands:
            self.assertNotIn('--status', cmd)
        self.assertIn('ci_run_branches=branches', (HERE / 'campaign.py').read_text())


class DestroyTests(unittest.TestCase):
    def test_destroy_does_not_need_local_staging(self):
        source = (HERE / 'campaign.py').read_text()
        body = source[source.index('def destroy('):source.index('def main(')]
        self.assertNotIn("cdk('destroy'", body)
        self.assertIn("'delete-stack'", body)
        self.assertIn("'stack-delete-complete'", body)


class StatusTests(unittest.TestCase):
    def test_running_cohort_counts_ledgers_without_loading_the_plan(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_cohort(root, 'primitives', 104, attempts=60, accepted=57)
            report = campaign_status.build('linux', root, 'primitives', ['primitives', 'composites'])
            row = report['cohorts']['primitives']
            self.assertEqual((row['state'], row['planned'], row['accepted'], row['suspect']), ('running', 104, 57, 3))
            self.assertEqual(report['cohorts']['composites']['state'], 'pending')
            self.assertFalse(report['complete'])

    def test_finished_cohorts_report_the_runner_summary(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            complete = dict(accepted=104, total_attempts=106, suspect=2, unresolved=[], complete=True, aborted=None, retries=2)
            partial = dict(accepted=1079, total_attempts=1100, suspect=21, unresolved=[{}], complete=False, aborted=None, retries=20)
            write_cohort(root, 'primitives', 104, 106, 104, complete, done=True)
            write_cohort(root, 'composites', 1080, 1100, 1079, partial, done=True)
            report = campaign_status.build('linux', root, 'done', ['primitives', 'composites'])
            self.assertEqual(report['cohorts']['primitives']['state'], 'complete')
            self.assertEqual(report['cohorts']['composites']['state'], 'incomplete')
            self.assertEqual(report['cohorts']['composites']['unresolved'], 1)
            self.assertFalse(report['complete'])

    def test_windows_composite_receipts_gate_completion(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            summary = dict(accepted=72, total_attempts=72, suspect=0, unresolved=[], complete=True, aborted=None, retries=0)
            write_cohort(root, 'primitives', 72, 72, 72, summary, done=True)
            extra = root / 'extra.json'
            extra.write_text('﻿' + json.dumps({'extra_complete': False, 'composites': {'generation': 1}}), encoding='utf-8')
            report = campaign_status.build('windows', root, 'done', ['primitives'], extra)
            self.assertTrue(report['cohorts']['primitives']['complete'])
            self.assertFalse(report['complete'])
            extra.write_text(json.dumps({'extra_complete': True}))
            self.assertTrue(campaign_status.build('windows', root, 'done', ['primitives'], extra)['complete'])

    EXPECTED = {'linux': {'primitives': 104, 'composites': 1080}, 'windows': {'composites': 896, 'primitives': 72}}

    def test_controller_table_reads_both_hosts(self):
        report = dict(expected=self.EXPECTED, hosts={
            'linux': [dict(id='linux', expected=self.EXPECTED['linux'],
                           status={'cohorts': {'primitives': {'state': 'complete', 'accepted': 104}}})],
            'windows': [dict(id='windows', expected=self.EXPECTED['windows'], status=None,
                             composites={'accepted': 100, 'by_profile': {'standard': 100}, 'receipts': {}})]})
        rows = campaign.cohort_rows(report)
        self.assertEqual([(r[0], r[1]) for r in rows], [('linux', 'primitives'), ('linux', 'composites'),
                                                       ('windows', 'composites'), ('windows', 'primitives')])
        self.assertEqual(rows[0][2:4], (104, 104))
        self.assertIn('standard 100', rows[2][4])

    def test_controller_table_sums_a_host_pool(self):
        share = {'primitives': 52, 'composites': 540}
        hosts = [dict(id=f'linux-{i:03d}', expected=share,
                      status={'cohorts': {'primitives': {'state': state, 'accepted': n}}})
                 for i, (state, n) in enumerate([('complete', 52), ('running', 20)])]
        windows = [dict(id='windows', expected=self.EXPECTED['windows'], status=None, composites={})]
        rows = campaign.cohort_rows(dict(expected=self.EXPECTED, hosts={'linux': hosts, 'windows': windows}))
        self.assertEqual(rows[0][2:], (72, 104, '1 complete, 1 running'))
        self.assertEqual(rows[1][2:], (0, 1080, '2 pending'))


class PoolTests(unittest.TestCase):
    def test_a_single_host_keeps_the_original_layout_and_seed(self):
        self.assertEqual(campaign.plan_hosts('linux', 1, 200, 7),
                         [dict(id='linux', path='linux', index=0, repetitions=200, seed=7)])

    def test_a_pool_shares_every_repetition_with_distinct_seeds_and_folders(self):
        hosts = campaign.plan_hosts('windows', 40, 200, 7)
        self.assertEqual(sum(h['repetitions'] for h in hosts), 200)
        self.assertEqual({h['repetitions'] for h in hosts}, {5})
        uneven = campaign.plan_hosts('linux', 67, 200, 7)
        self.assertEqual(sum(h['repetitions'] for h in uneven), 200)
        self.assertEqual(sorted({h['repetitions'] for h in uneven}), [2, 3])
        self.assertEqual(len({h['seed'] for h in uneven}), 67)
        self.assertEqual(uneven[3], dict(uneven[3], id='linux-003', path='linux/hosts/003', index=3))
        self.assertEqual(uneven, campaign.plan_hosts('linux', 67, 200, 7))  # reproducible from the campaign seed
        self.assertNotEqual(uneven[0]['seed'], campaign.plan_hosts('windows', 67, 200, 7)[0]['seed'])

    def test_a_pool_cannot_have_idle_hosts(self):
        for count in (0, 11, 201):
            with self.assertRaises(SystemExit):
                campaign.plan_hosts('linux', count, 10, 1)

    def test_each_host_expects_its_share_of_the_plan(self):
        expected = {'linux': {'primitives': 104 * 200, 'composites': 1432 * 200}}
        share = campaign.host_expected(expected, 'linux', dict(repetitions=3), 200)
        self.assertEqual(share, {'primitives': 312, 'composites': 4296})

    def test_campaigns_that_predate_pools_have_one_host_per_os(self):
        hosts = campaign.state_hosts(dict(repetitions=10))
        self.assertEqual([h['path'] for h in hosts['linux'] + hosts['windows']], ['linux', 'windows'])


class StallTests(unittest.TestCase):
    WHEN = campaign.datetime.datetime(2026, 12, 7, 12, 0, tzinfo=campaign.datetime.timezone.utc)

    def beat(self, minutes_ago, idle_minutes=0, **extra):
        stamp = lambda m: (self.WHEN - campaign.datetime.timedelta(minutes=m)).isoformat()
        return dict(time=stamp(minutes_ago), last_progress=stamp(idle_minutes), queue='Running', **extra)

    def test_finished_and_progressing_hosts_are_not_stalled(self):
        self.assertIsNone(campaign.stall_reason('windows', dict(done={'complete': True}, state='stopped'), self.WHEN))
        self.assertIsNone(campaign.stall_reason('windows', dict(done=None, state='running', heartbeat=self.beat(3, 20)), self.WHEN))
        self.assertIsNone(campaign.stall_reason('windows', dict(done=None, state='running', heartbeat=None), self.WHEN))
        linux = dict(done=None, state='running', status=dict(updated=(self.WHEN - campaign.datetime.timedelta(minutes=4)).isoformat()))
        self.assertIsNone(campaign.stall_reason('linux', linux, self.WHEN))

    def test_silent_idle_or_stopped_unfinished_hosts_are_stalled(self):
        self.assertIn('no heartbeat', campaign.stall_reason('windows', dict(done=None, state='running', heartbeat=self.beat(40)), self.WHEN))
        self.assertIn('no measurement progress', campaign.stall_reason(
            'windows', dict(done=None, state='running', heartbeat=self.beat(2, 75)), self.WHEN))
        self.assertIn('limit', campaign.stall_reason('windows', dict(done=None, state='running', heartbeat=self.beat(
            2, 5, action='stalled: watchdog reboot limit reached')), self.WHEN))
        self.assertEqual(campaign.stall_reason('linux', dict(done=None, state='stopped', status=None), self.WHEN), 'instance is stopped')
        linux = dict(done=None, state='running', status=dict(updated=(self.WHEN - campaign.datetime.timedelta(minutes=30)).isoformat()))
        self.assertIn('no heartbeat', campaign.stall_reason('linux', linux, self.WHEN))


class HostScriptTests(unittest.TestCase):
    def test_linux_queue_is_valid_bash_and_never_skips_the_archive(self):
        script = HERE / 'campaign' / 'linux-host.sh'
        subprocess.run(['bash', '-n', str(script)], check=True)
        text = script.read_text()
        # Primitives run before the composite collector replaces the boot-time Falco service.
        self.assertLess(text.index('run_cohort primitives'), text.index('setup_detector\n'))
        self.assertLess(text.index('setup_detector\n'), text.index('run_cohort composites'))
        self.assertIn('--resume', text)
        self.assertIn('upload_verified "$cohort.tgz"', text)

    def test_linux_queue_restarts_at_boot_and_stops_before_docker(self):
        # Ordering after cloud-final.service (which runs after multi-user.target) made systemd
        # delete this unit's start job at boot and its stop job at shutdown.
        unit = (HERE / 'campaign' / 'telemetry-lab-campaign.service').read_text()
        after = next(line for line in unit.splitlines() if line.startswith('After='))
        self.assertNotIn('cloud-final', after)
        self.assertIn('docker.service', after)
        self.assertIn('WantedBy=multi-user.target', unit)
        self.assertIn('KillMode=control-group', unit)
        script = (HERE / 'campaign' / 'linux-host.sh').read_text()
        self.assertLess(script.index('flock -n 9'), script.index('cloud-init status --wait'))
        self.assertLess(script.index('docker rm -f $stale'), script.index('run_cohort composites'))

    def test_pool_hosts_run_their_own_share_under_their_own_folder(self):
        linux = (HERE / 'campaign' / 'linux-host.sh').read_text()
        self.assertIn('PREFIX="$(cfg prefix)/$(host path)"', linux)
        self.assertIn('--host-id "$HOST_ID"', linux)
        self.assertNotIn('--host-id linux', linux)
        queue = (HERE / 'single-host-queue.ps1').read_text()
        self.assertIn('$study_args.Repetitions = [int]$c.Host.Repetitions', queue)
        self.assertIn('$study_args.RuntimeOffset = [int]$c.Host.Index', queue)
        controller = (HERE / 'run-single-host-study.ps1').read_text()
        self.assertIn('$runs[($i+$block+$RuntimeOffset) % $runs.Count]', controller)
        self.assertNotIn('$manifest.repetitions;', controller)
        self.assertEqual(controller.count('$manifest.repetitions'), 1)  # only the default for a single host
        tail = (HERE / 'campaign' / 'windows-primitives.ps1').read_text()
        self.assertIn('$prefix = "$($c.prefix)/$HostPath"', tail)
        self.assertIn("'--host-id', $HostId", tail)

    def test_an_image_holds_no_campaign_and_provisions_again_at_first_boot(self):
        linux, windows = campaign.LINUX_BAKE, campaign.WINDOWS_BAKE
        subprocess.run(['bash', '-n'], input=linux, text=True, check=True)
        for path in ('/opt/campaign', '/etc/telemetry-lab', '/usr/local/lib/telemetry-lab-campaign'):
            self.assertIn(path, linux[linux.index('rm -rf'):linux.index('systemctl daemon-reload')])
        self.assertIn('cloud-init clean', linux)
        self.assertNotIn('rm -rf /opt/telemetry-lab', linux)  # the built collector fix is the point of the image
        for text in ("'s-*'", 'C:\\lab\\campaign', 'TelemetryLabStudy', 'EC2Launch.exe" reset'):
            self.assertIn(text, windows)
        self.assertLess(windows.index('WinDefend'), windows.index('Remove-Item'))
        # Images only skip Windows provisioning when baked from the same commands.
        stack = (HERE.parent / 'lib' / 'lab-environment-stack.ts').read_text()
        self.assertIn("provisioned.txt -ErrorAction SilentlyContinue) -ne '${provisioned}'", stack)

    def test_windows_host_retries_unresolved_work_itself_before_reporting_done(self):
        tail = (HERE / 'campaign' / 'windows-primitives.ps1').read_text()
        retry = tail.index('$generation -lt $maxGenerations')
        # The retry decision reads the final status, and comes before the done receipt and the stop.
        self.assertLess(tail.index('Publish-Status done'), retry)
        self.assertLess(retry, tail.index('Copy-Item "$root\\status.json" "$root\\done-$generation.json"'))
        self.assertLess(retry, tail.index('Stop-Computer'))
        block = tail[retry:tail.index('Copy-Item "$root\\status.json" "$root\\done-$generation.json"')]
        for step in ("Remove-Item 'state\\primitives.done'", 'Publish-Status retrying', 'Set-Content $generationFile ($generation + 1)',
                     "Set-Content 'state\\retry-boot.txt'", 'return'):
            self.assertIn(step, block)
        self.assertNotIn('Restart-Computer', tail)  # the queue owns every reboot
        queue = (HERE / 'single-host-queue.ps1').read_text()
        after_tail = queue[queue.index('windows-primitives.ps1" @tail'):]
        self.assertLess(after_tail.index('retry-boot.txt'), after_tail.index('Restart-Computer -Force'))
        self.assertIn('(Get-Content $retry) -eq "$boot"', after_tail)  # one reboot per request, never a loop
        self.assertLess(after_tail.index('Set-Content $rebooting'), after_tail.index('Restart-Computer -Force'))

    def test_a_retrying_windows_host_is_reported_as_retrying(self):
        receipts = dict(admin=dict(complete=False, accepted=1596, planned=1600, error=None), version=dict(complete=True, accepted=32, planned=32))
        host = dict(status=dict(phase='retrying', cohorts={}), done=None, expected=dict(composites=1792, primitives=192),
                    composites=dict(accepted=1788, by_profile={}, receipts=receipts))
        self.assertEqual(campaign.host_rows('windows', host)[0][3], 'retrying unresolved work')
        host['status']['phase'] = 'done'
        self.assertTrue(campaign.host_rows('windows', host)[0][3].startswith('incomplete: admin 1596/1600'))

    def test_resume_waits_for_the_agent_of_a_host_that_just_started(self):
        calls = []

        class Aws:
            def json(self, *args):
                calls.append(args[1])
                if args[1] == 'send-command':
                    if calls.count('send-command') < 3:
                        raise RuntimeError('aws ssm send-command failed: An error occurred (InvalidInstanceId): Instances not in a valid state')
                    return {'Command': {'CommandId': 'c'}}
                return {'Status': 'Success', 'StandardOutputContent': 'ok'}
        with mock.patch.object(campaign.time, 'sleep'):
            self.assertEqual(campaign.ssm(Aws(), 'i-1', 'doc', 'script')['Status'], 'Success')
            self.assertEqual(calls.count('send-command'), 3)
            calls.clear()
            with mock.patch.object(campaign.time, 'monotonic', side_effect=[0, 700]), self.assertRaises(RuntimeError):
                campaign.ssm(Aws(), 'i-1', 'doc', 'script')

            class Denied:
                def json(self, *args):
                    raise RuntimeError('aws ssm send-command failed: AccessDenied')
            with self.assertRaises(RuntimeError):
                campaign.ssm(Denied(), 'i-1', 'doc', 'script')

    def test_windows_composites_run_in_an_order_drawn_from_the_host_seed(self):
        queue = (HERE / 'single-host-queue.ps1').read_text()
        self.assertIn('$study_args.Seed = [long]$c.Host.Seed', queue)
        controller = (HERE / 'run-single-host-study.ps1').read_text()
        # The seed survives the hand-off to the administrator task and reaches the harness.
        self.assertIn('RuntimeOffset=$RuntimeOffset; Seed=$Seed}', controller)
        self.assertIn('$Seed = if ($null -eq $request.Seed) {-1} else {[long]$request.Seed}', controller)
        self.assertIn('$env:TELEMETRY_STUDY_SEED = "$Seed"', controller)
        # Build order: drawn per profile and block, so a reboot or a retry meets the same order.
        self.assertIn('Get-SeededOrder $runs "$Seed/$name/$block"', controller)
        # A profile with one run (blocking) must keep a one-item list: an `if` expression would
        # unroll it into a string, and indexing that names the run by its first letter.
        self.assertIn('[object[]]$order = @(Get-SeededOrder $runs "$Seed/$name/$block")', controller)
        self.assertNotIn('$order = if (', controller)
        harness = (HERE.parents[1] / 'ttp-composite/windows/harness/qualification-trials.ps1').read_text()
        rounds = harness[harness.index('function Invoke-MeasurementRounds'):]
        draw = rounds.index('Get-SeededOrder $pending "$env:TELEMETRY_STUDY_PROFILE/$BuildName/$rep/$number"')
        self.assertLess(draw, rounds.index('Set-Content $plan'))  # the plan records the order that ran
        self.assertIn('order_seed=(Get-StudySeed)', rounds)
        # Each attempt draws from the same canonical order, whatever was accepted before.
        self.assertEqual(rounds.count('Sort-Object { $_.case_id },{ $_.mode }'), 2)

    def test_windows_controller_routes_every_object_through_the_key_prefix(self):
        text = (HERE / 'run-single-host-study.ps1').read_text()
        self.assertIn('$prefix = "${KeyPrefix}studies/$StudyId"', text)
        self.assertIn('KeyPrefix=$KeyPrefix', text)
        self.assertEqual(len(re.findall(r'Clear-CompletedStages "\$root/stage-cleanup.jsonl"', text)), 2)

    def test_only_the_windows_queue_reboots_and_only_after_marking_the_boot(self):
        # EC2Launch once skipped the study after a reboot requested from inside its script list.
        self.assertNotIn('Restart-Computer', (HERE / 'run-single-host-study.ps1').read_text())
        queue = (HERE / 'single-host-queue.ps1').read_text()
        # Three planned reboots (Defender removal, build boundary, retry of unresolved work), each after marking the boot.
        self.assertEqual(queue.count('Restart-Computer'), 3)
        for reboot in re.finditer('Restart-Computer', queue):
            self.assertIn('Set-Content $rebooting', queue[queue.rindex('if (', 0, reboot.start()):reboot.start()])
        self.assertLess(queue.index('Get-Service -Name WinDefend'), queue.index('-Phase admin'))
        self.assertLess(queue.index('-Phase admin'), queue.index('-Phase version'))
        self.assertLess(queue.index('-Phase version'), queue.index('windows-primitives.ps1'))

    def test_windows_queue_restarts_itself_and_never_overlaps(self):
        text = (HERE / 'install-single-host-queue.ps1').read_text()
        self.assertIn('-MultipleInstances IgnoreNew', text)
        self.assertIn("Register-Every 'TelemetryLab-Queue' 'single-host-queue.ps1' 5 -AtStartup", text)
        self.assertIn("Register-Every 'TelemetryLab-Watch' 'single-host-watch.ps1' 10", text)
        self.assertIn('NoAutoUpdate', text)
        # Edge has its own updater: its services and scheduled tasks are disabled before the queue starts.
        for needle in ("'edgeupdate'", "'edgeupdatem'", "MicrosoftEdgeUpdateTask*", 'Policies\\Microsoft\\EdgeUpdate'):
            self.assertIn(needle, text)
        self.assertLess(text.index('MicrosoftEdgeUpdateTask*'), text.index("Start-ScheduledTask -TaskName 'TelemetryLab-Queue'"))
        self.assertIn('Uninstall-WindowsFeature -Name Windows-Defender', text)
        self.assertLess(text.index('Uninstall-WindowsFeature'), text.index("Start-ScheduledTask -TaskName 'TelemetryLab-Queue'"))
        self.assertIn("TelemetryLab-Queue", campaign.WINDOWS_RESUME)


if __name__ == '__main__':
    unittest.main()
