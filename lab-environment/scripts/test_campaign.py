"""Unit tests for the hands-off campaign controller and the host status helper."""
import json
import re
import subprocess
import sys
import unittest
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
        source = (HERE / 'campaign.py').read_text()
        # Workflows the branch did not run fall back to main, and the bundle records which run came from where.
        self.assertIn("args.branch if args.branch and green_run(workflow, args.branch) else 'main'", source)
        self.assertIn('ci_run_branches=branches', source)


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

    def test_controller_table_reads_both_hosts(self):
        report = dict(expected={'linux': {'primitives': 104, 'composites': 1080}, 'windows': {'composites': 896, 'primitives': 72}},
                      hosts={'linux': {'status': {'cohorts': {'primitives': {'state': 'complete', 'accepted': 104}}}},
                             'windows': {'status': None, 'composites': {'accepted': 100, 'by_profile': {'standard': 100},
                                                                        'receipts': {}}}})
        rows = campaign.cohort_rows(report)
        self.assertEqual([(r[0], r[1]) for r in rows], [('linux', 'primitives'), ('linux', 'composites'),
                                                       ('windows', 'composites'), ('windows', 'primitives')])
        self.assertEqual(rows[0][2:4], (104, 104))
        self.assertIn('standard 100', rows[2][4])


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

    def test_windows_controller_routes_every_object_through_the_key_prefix(self):
        text = (HERE / 'run-single-host-study.ps1').read_text()
        self.assertIn('$prefix = "${KeyPrefix}studies/$StudyId"', text)
        self.assertIn('KeyPrefix=$KeyPrefix', text)
        self.assertEqual(len(re.findall(r'Clear-CompletedStages "\$root/stage-cleanup.jsonl"', text)), 2)

    def test_only_the_windows_queue_reboots_and_only_after_marking_the_boot(self):
        # EC2Launch once skipped the study after a reboot requested from inside its script list.
        self.assertNotIn('Restart-Computer', (HERE / 'run-single-host-study.ps1').read_text())
        queue = (HERE / 'single-host-queue.ps1').read_text()
        # Two planned reboots (Defender removal, build boundary), each after marking the boot.
        self.assertEqual(queue.count('Restart-Computer'), 2)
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
        self.assertIn('Uninstall-WindowsFeature -Name Windows-Defender', text)
        self.assertLess(text.index('Uninstall-WindowsFeature'), text.index("Start-ScheduledTask -TaskName 'TelemetryLab-Queue'"))
        self.assertIn("TelemetryLab-Queue", campaign.WINDOWS_RESUME)


if __name__ == '__main__':
    unittest.main()
