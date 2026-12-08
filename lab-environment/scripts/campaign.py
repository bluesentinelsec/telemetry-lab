#!/usr/bin/env python3
"""Run the whole telemetry-lab experiment hands-off: deploy, measure, archive.

    campaign.py start  --repetitions 200 (--release vX.Y.Z | --from-ci | --bundles DIR)
    campaign.py status [--campaign ID] [--json]
    campaign.py resume [--campaign ID]
    campaign.py verify [--campaign ID]
    campaign.py bake [--campaign ID] [--os linux|windows|both]
    campaign.py destroy [--campaign ID] [--force]

`start` freezes the inputs (release bundles, pinned Windows tools, seed, repetitions),
uploads them to a permanent, versioned archive bucket, and deploys the measurement hosts
with CDK. It then returns: the hosts run their queues without this machine.

By default there is one Debian and one Windows host. --linux-hosts / --windows-hosts deploy
a pool of identical hosts per OS instead. A test case never shares a host with another
running test case: each host runs complete repetitions of every case, build and mode one
after another, in its own randomized order, so the pool only divides the repetitions.
Every measurement records its host, and each host archives under its own folder.

    Debian : TTP primitives -> TTP composites (systemd service; survives reboots)
    Windows: five composite profiles (single-host study controller) -> TTP primitives
             (SYSTEM scheduled task queue + watchdog; survives reboots)

Each test/build/mode collects the requested number of *accepted* measurements. Invalid
attempts are kept and replaced (bounded); valid detection misses are never re-run. Every
host writes its evidence under s3://ARCHIVE/campaigns/ID/ and publishes a heartbeat and a
done receipt there. `status` reads only S3 and EC2. `destroy` is always a separate,
explicit step; the archive bucket is never deleted by this tool.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
APP = SCRIPTS.parent
ROOT = APP.parent
REPO = 'bluesentinelsec/telemetry-lab'
HOME = Path(os.environ.get('TELEMETRY_LAB_CAMPAIGNS', Path.home() / 'telemetry-lab-campaigns'))
# Workflows whose latest green main artifacts make up a release (mirrors release.yml).
COMPONENT_WORKFLOWS = ['build-c', 'build-cpp', 'build-go', 'build-rust', 'build-composites', 'windows-native',
                       'build-tmon', 'build-tmon-windows', 'build-tap']
WINDOWS_RUNTIMES = 8
# Windows fixtures (for example the hash-pinned Beep driver copy) were qualified on this
# Server 2025 image. Other regions need --windows-ami-id; Debian always uses the latest AMI.
QUALIFIED_WINDOWS_AMI = {'us-west-2': 'ami-00ce2b1e465187776'}  # Windows_Server-2025-English-Full-Base-2026.11.19
PROFILE_ORDER = ['standard', 'network', 'blocking', 'local', 'version']
sys.path.insert(0, str(SCRIPTS))
from qualification_inputs import PINS  # noqa: E402  pinned Windows study tool digests

# The qualified Microsoft component image for the renamed-component case (see package-driver93.py).
COMPONENT = ('comsvcs.dll', '0b1990ca82e3df88ab60bd349d41a1794c4c5a5195324f1aac80e721678b1ab3',
             'https://msdl.microsoft.com/download/symbols/comsvcs.dll/6E956A421a7000/comsvcs.dll')


def sha256(path):
    with open(path, 'rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def now():
    return datetime.datetime.now(datetime.timezone.utc)


class Aws:
    def __init__(self, region):
        self.region = region

    def __call__(self, *args, check=True):
        result = subprocess.run(['aws', '--region', self.region, *args], capture_output=True, text=True)
        if check and result.returncode:
            raise RuntimeError(f"aws {' '.join(args[:3])} failed: {result.stderr.strip()}")
        return result.stdout

    def json(self, *args):
        out = self(*args, '--output', 'json')
        return json.loads(out) if out.strip() else None

    def read(self, bucket, key):
        result = subprocess.run(['aws', '--region', self.region, 's3', 'cp', f's3://{bucket}/{key}', '-'],
                                capture_output=True, text=True)
        return json.loads(result.stdout.lstrip('\ufeff')) if result.returncode == 0 and result.stdout.strip() else None

    def put(self, path, bucket, key, attempts=4, pause=10):
        """Upload one file and confirm its size. A dropped connection must not end a launch, so a failed
        upload is repeated; the last failure is raised."""
        for attempt in range(1, attempts + 1):
            try:
                self('s3', 'cp', str(path), f's3://{bucket}/{key}', '--only-show-errors')
                remote = self.json('s3api', 'head-object', '--bucket', bucket, '--key', key)['ContentLength']
                if remote != Path(path).stat().st_size:
                    raise RuntimeError(f'Upload size mismatch for s3://{bucket}/{key}')
                return
            except RuntimeError as error:
                if attempt == attempts:
                    raise
                print(f'Upload of {Path(path).name} failed (attempt {attempt} of {attempts}); retrying in '
                      f'{pause * attempt} s: {str(error).splitlines()[0][:200]}', flush=True)
                time.sleep(pause * attempt)


# --------------------------------------------------------------------------- planning

def campaign_id(label, when=None):
    stamp = (when or now()).strftime('%Y%m%dT%H%M%SZ')
    clean = re.sub(r'[^A-Za-z0-9]+', '-', label).strip('-')[:40] or 'campaign'
    return f'{stamp}-{clean}'


def plan_hosts(os_name, count, repetitions, seed):
    """Split the repetitions over `count` identical hosts (see CampaignHost in the CDK stack).

    The first hosts take the remainder. Each host shuffles with its own seed, derived from the
    campaign seed, so no two hosts run the matrix in the same order. A single host keeps the
    campaign seed and the original evidence folder.
    """
    if not 1 <= count <= min(repetitions, 200):
        raise SystemExit(f'--{os_name}-hosts must be between 1 and min(repetitions, 200)')
    if count == 1:
        return [dict(id=os_name, path=os_name, index=0, repetitions=repetitions, seed=seed)]
    base, extra = divmod(repetitions, count)
    hosts = []
    for index in range(count):
        digest = hashlib.sha256(f'{seed}:{os_name}:{index}'.encode()).digest()
        hosts.append(dict(id=f'{os_name}-{index:03d}', path=f'{os_name}/hosts/{index:03d}', index=index,
                          repetitions=base + (1 if index < extra else 0), seed=int.from_bytes(digest[:4], 'big') % 2**31))
    return hosts


def host_expected(expected, os_name, host, repetitions):
    """One host's share of the planned accepted measurements."""
    return {cohort: total // repetitions * host['repetitions'] for cohort, total in expected[os_name].items()}


def expected_counts(linux_manifest, windows_manifest, profiles, repetitions):
    """Planned accepted measurements per host cohort for the requested repetitions."""
    linux_composites = (len(linux_manifest['composites']) * 2 + 1) * len(linux_manifest['composite_configs'])
    windows_composites = sum(len(p['cases']) for p in profiles) * 2 * WINDOWS_RUNTIMES
    return {
        'linux': {'primitives': len(linux_manifest['primitives']) * len(linux_manifest['configs']) * repetitions,
                  'composites': linux_composites * repetitions},
        'windows': {'composites': windows_composites * repetitions,
                    'primitives': len(windows_manifest['primitives']) * len(windows_manifest['configs']) * repetitions},
    }


def cdk_context(stack, region, spec_file, payload, windows_ami=None, debian_ami=None, disk=None):
    context = dict(stackName=stack, region=region, natEgress='true', singleHostCampaign='true',
                   windowsQualificationOnly='true', uncommonPortFixture='true',
                   qualificationPayload=str(payload), campaignFile=str(spec_file))
    if windows_ami:
        context['windowsAmiId'] = windows_ami
    if debian_ami:
        context['debianAmiId'] = debian_ami
    if disk:
        context['diskGiB'] = str(disk)
    return context


def cdk(action, context, outputs=None):
    if not (APP / 'node_modules/.bin/cdk').exists():
        subprocess.run(['npm', 'ci'], cwd=APP, check=True)
    cmd = [str(APP / 'node_modules/.bin/cdk'), action, context['stackName'], '--require-approval', 'never']
    if action == 'destroy':
        cmd = [str(APP / 'node_modules/.bin/cdk'), 'destroy', context['stackName'], '--force']
    if outputs:
        cmd += ['--outputs-file', str(outputs)]
    for key, value in context.items():
        cmd += ['-c', f'{key}={value}']
    subprocess.run(cmd, cwd=APP, check=True)


# --------------------------------------------------------------------------- inputs

def ensure_archive(aws, bucket):
    """Create the permanent archive once: private, encrypted, versioned, never auto-deleted."""
    head = subprocess.run(['aws', '--region', aws.region, 's3api', 'head-bucket', '--bucket', bucket],
                          capture_output=True, text=True)
    if head.returncode == 0:
        return False
    if '403' in head.stderr:
        raise RuntimeError(f'Archive bucket {bucket} exists but is not accessible to these credentials')
    args = ['s3api', 'create-bucket', '--bucket', bucket]
    if aws.region != 'us-east-1':
        args += ['--create-bucket-configuration', f'LocationConstraint={aws.region}']
    aws(*args)
    aws('s3api', 'put-public-access-block', '--bucket', bucket, '--public-access-block-configuration',
        'BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true')
    aws('s3api', 'put-bucket-encryption', '--bucket', bucket, '--server-side-encryption-configuration',
        json.dumps({'Rules': [{'ApplyServerSideEncryptionByDefault': {'SSEAlgorithm': 'AES256'}}]}))
    aws('s3api', 'put-bucket-versioning', '--bucket', bucket, '--versioning-configuration', 'Status=Enabled')
    aws('s3api', 'put-bucket-tagging', '--bucket', bucket, '--tagging',
        'TagSet=[{Key=Project,Value=telemetry-lab},{Key=Purpose,Value=permanent-evidence-archive}]')
    return True


def ensure_tools(aws, bucket, tools_dir, cache):
    """Pinned Windows study tools: local cache, then the archive's tools/, then --tools."""
    cache.mkdir(parents=True, exist_ok=True)
    for name, digest in PINS.items():
        target = cache / name
        if target.exists() and sha256(target) == digest:
            continue
        aws('s3', 'cp', f's3://{bucket}/tools/{name}', str(target), '--only-show-errors', check=False)
        if target.exists() and sha256(target) == digest:
            continue
        source = Path(tools_dir) / name if tools_dir else None
        if not source or not source.exists() or sha256(source) != digest:
            raise SystemExit(f'Missing pinned {name} (sha256 {digest}). Pass --tools DIR containing it once; '
                             f'it is then kept in s3://{bucket}/tools/.')
        shutil.copy2(source, target)
        aws.put(target, bucket, f'tools/{name}')
    # The component image is public; fetch it once with curl (system trust store) and keep it.
    name, digest, url = COMPONENT
    target = cache / name
    if not (target.exists() and sha256(target) == digest):
        aws('s3', 'cp', f's3://{bucket}/tools/{name}', str(target), '--only-show-errors', check=False)
    if not (target.exists() and sha256(target) == digest):
        subprocess.run(['curl', '-fsSL', '--retry', '3', '-o', str(target), url], check=True)
        if sha256(target) != digest:
            raise SystemExit(f'{name} from {url} does not match the qualified SHA-256 {digest}')
        aws.put(target, bucket, f'tools/{name}')
    return cache


def obtain_bundles(args, work):
    """Return (linux .tar.gz, windows .zip, provenance) for the campaign."""
    out = work / 'bundles'
    out.mkdir(parents=True, exist_ok=True)
    provenance = {}
    if args.release:
        subprocess.run(['gh', 'release', 'download', args.release, '-R', REPO, '-p', '*-linux.tar.gz',
                        '-p', '*-windows.zip', '-D', str(out), '--clobber'], check=True)
        provenance['release'] = args.release
    elif args.from_ci:
        components = work / 'components'
        components.mkdir(exist_ok=True)
        runs = {}
        branches = {}

        def green_run(workflow, branch):
            return subprocess.check_output(['gh', 'run', 'list', '-R', REPO, '--workflow', workflow + '.yml', '--branch',
                                            branch, '--status', 'success', '--limit', '1', '--json', 'databaseId',
                                            '-q', '.[0].databaseId'], text=True).strip()
        for workflow in COMPONENT_WORKFLOWS:
            # A feature branch only runs the workflows its paths touch; the rest come from main.
            branch = args.branch if args.branch and green_run(workflow, args.branch) else 'main'
            rid = green_run(workflow, branch)
            if not rid:
                raise SystemExit(f'No green {branch} run for {workflow}.yml')
            runs[workflow] = int(rid)
            branches[workflow] = branch
            live = subprocess.check_output(['gh', 'api', f'repos/{REPO}/actions/runs/{rid}/artifacts', '-q',
                                            '[.artifacts[]|select(.expired|not)]|length'], text=True).strip()
            if live in ('', '0'):
                raise SystemExit(f'{workflow}.yml run {rid} has no unexpired artifacts (retention). Rebuild it on '
                                 f'main first: gh workflow run {workflow}.yml --ref main -R {REPO}')
            subprocess.run(['gh', 'run', 'download', rid, '-R', REPO, '-D', str(components)], check=True)
        head = subprocess.check_output(['gh', 'api', f'repos/{REPO}/commits/{args.branch or "main"}', '-q', '.sha'],
                                       text=True).strip()
        version = args.version or f'0.0.0-ci.{head[:8]}'
        env = dict(os.environ, GITHUB_SHA=head, BUILD_TIME=now().strftime('%Y-%m-%dT%H:%M:%SZ'))
        subprocess.run(['bash', 'scripts/assemble-release.sh', version, str(components), str(out)], cwd=ROOT, env=env, check=True)
        provenance.update(ci_runs=runs, ci_run_branches=branches, version=version,
                          **({'branch': args.branch, 'branch_commit': head} if args.branch else {'main_commit': head}))
    else:
        for item in Path(args.bundles).iterdir():
            if item.name.endswith(('-linux.tar.gz', '-windows.zip')):
                shutil.copy2(item, out / item.name)
        provenance['bundles'] = str(Path(args.bundles).resolve())
    linux = sorted(out.glob('telemetry-lab-*-linux.tar.gz'))
    windows = sorted(out.glob('telemetry-lab-*-windows.zip'))
    if len(linux) != 1 or len(windows) != 1:
        raise SystemExit(f'Expected exactly one Linux and one Windows bundle in {out}')
    return linux[0], windows[0], provenance


def extract(archive, destination):
    destination.mkdir(parents=True, exist_ok=True)
    if archive.name.endswith('.zip'):
        shutil.unpack_archive(archive, destination, 'zip')
    else:
        with tarfile.open(archive) as tar:
            tar.extractall(destination, filter='data')
    found = [p for p in destination.iterdir() if p.is_dir() and p.name.startswith('telemetry-lab-')]
    if len(found) != 1:
        raise SystemExit(f'{archive.name} does not contain one telemetry-lab-* directory')
    return found[0]


# --------------------------------------------------------------------------- state

def save_state(state):
    folder = HOME / state['id']
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'state.json').write_text(json.dumps(state, indent=2) + '\n')
    (HOME / 'latest').write_text(state['id'] + '\n')


def load_state(campaign):
    name = campaign
    if not name and (HOME / 'latest').exists():
        name = (HOME / 'latest').read_text().strip()
    if not name:
        raise SystemExit(f'No campaign found under {HOME}; pass --campaign ID')
    path = HOME / name / 'state.json'
    if not path.exists():
        raise SystemExit(f'Unknown campaign {name} (no {path})')
    return json.loads(path.read_text())


# --------------------------------------------------------------------------- commands

def start(args):
    aws = Aws(args.region)
    account = aws.json('sts', 'get-caller-identity')['Account']
    args.windows_ami_id = args.windows_ami_id or QUALIFIED_WINDOWS_AMI.get(args.region)
    if not args.windows_ami_id:
        raise SystemExit(f'No qualified Windows AMI is recorded for {args.region}; pass --windows-ami-id')
    bucket = args.archive_bucket or f'telemetry-lab-archive-{account}-{args.region}'
    if ensure_archive(aws, bucket):
        print(f'Created permanent archive s3://{bucket} (versioned, private, encrypted)')
    label = args.release or ('ci' if args.from_ci else Path(args.bundles).name)
    cid = campaign_id(label)
    work = HOME / cid
    work.mkdir(parents=True)
    tools = ensure_tools(aws, bucket, args.tools, HOME / 'tools')
    linux_bundle, windows_bundle, provenance = obtain_bundles(args, work)
    linux_release = extract(linux_bundle, work / 'linux-release')
    windows_release = extract(windows_bundle, work / 'windows-release')
    for release in (linux_release, windows_release):
        subprocess.run([sys.executable, str(ROOT / 'scripts/validate-release.py'), str(release)], check=True)
    # Package the five Windows composite profiles exactly as the qualified study does.
    packaging = work / 'windows-study'
    subprocess.run([sys.executable, str(SCRIPTS / 'windows-release.py'), str(windows_release), str(tools),
                    str(packaging), '--repetitions', str(args.repetitions), '--component-image', str(tools / COMPONENT[0])],
                   check=True)
    profiles = json.loads((packaging / 'profiles.json').read_text())
    linux_manifest = json.loads((linux_release / 'manifest.json').read_text())
    windows_manifest = json.loads((windows_release / 'manifest.json').read_text())
    prefix = f'campaigns/{cid}'
    seed = args.seed if args.seed is not None else secrets.randbelow(2**31)
    pool = dict(linux=plan_hosts('linux', args.linux_hosts, args.repetitions, seed),
                windows=plan_hosts('windows', args.windows_hosts, args.repetitions, seed))
    spec = dict(id=cid, bucket=bucket, prefix=prefix, region=args.region, repetitions=args.repetitions, seed=seed,
                stop_when_done=not args.keep_running, hosts=pool,
                linux=dict(key=f'{prefix}/inputs/{linux_bundle.name}', sha256=sha256(linux_bundle)),
                windows=dict(key=f'{prefix}/inputs/{windows_bundle.name}', sha256=sha256(windows_bundle)))
    spec_file = work / 'campaign.json'
    spec_file.write_text(json.dumps(spec, indent=2) + '\n')
    manifest = dict(spec, created=now().isoformat(timespec='seconds'), account=account, stack=args.stack,
                    windows_ami=args.windows_ami_id, debian_ami=args.debian_ami_id or 'latest',
                    source=provenance, linux_version=linux_manifest['version'], windows_version=windows_manifest['version'],
                    expected=expected_counts(linux_manifest, windows_manifest, profiles, args.repetitions),
                    windows_profiles=profiles, tools=dict(PINS, **{COMPONENT[0]: COMPONENT[1]}),
                    single_host_payload_sha256=sha256(packaging / 'single-host.zip'),
                    controller_commit=subprocess.run(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], capture_output=True,
                                                     text=True).stdout.strip() or None)
    (work / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    print(f'Uploading frozen inputs to s3://{bucket}/{prefix}/inputs/')
    aws.put(linux_bundle, bucket, spec['linux']['key'])
    aws.put(windows_bundle, bucket, spec['windows']['key'])
    aws.put(packaging / 'single-host.zip', bucket, f'{prefix}/inputs/windows-study.zip')
    aws.put(work / 'manifest.json', bucket, f'{prefix}/campaign.json')
    context = cdk_context(args.stack, args.region, spec_file, packaging / 'single-host.zip',
                          args.windows_ami_id, args.debian_ami_id, args.disk_gib)
    state = dict(id=cid, bucket=bucket, prefix=prefix, region=args.region, stack=args.stack, context=context,
                 expected=manifest['expected'], repetitions=args.repetitions, hosts=pool, outputs=None)
    save_state(state)
    outputs = work / 'outputs.json'
    print(f"Deploying {args.stack} ({len(pool['linux'])} Debian + {len(pool['windows'])} Windows host(s)); the queues start at boot")
    cdk('deploy', context, outputs)
    state['outputs'] = json.loads(outputs.read_text())[args.stack]
    save_state(state)
    aws.put(outputs, bucket, f'{prefix}/infrastructure/outputs.json')
    print(f'\nCampaign {cid} is running on its own. This machine may disconnect.')
    print(f'  progress : python3 {Path(__file__).relative_to(ROOT) if Path(__file__).is_relative_to(ROOT) else __file__} status')
    print(f'  evidence : s3://{bucket}/{prefix}/')
    print('  teardown : run `destroy` when you are finished with the lab (the archive is kept)')


def state_hosts(state):
    """The campaign's hosts per OS; campaigns that predate host pools have one of each."""
    return state.get('hosts') or {os_name: [dict(id=os_name, path=os_name, index=0, repetitions=state['repetitions'], seed=None)]
                                  for os_name in ('linux', 'windows')}


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding='utf-8-sig'))
    except (OSError, ValueError):
        return None


def windows_composites(study, folder):
    """Accepted Windows composite measurements per profile from one host's block checkpoints."""
    result = dict(accepted=0, by_profile={}, receipts={})
    base = Path(folder) / 'composites' / 'studies' / str(study) / 'campaign'
    for block in sorted((base / 'blocks').glob('*/*/*.json')):
        row = read_json(block)
        result['by_profile'][row['profile']] = result['by_profile'].get(row['profile'], 0) + int(row['accepted'])
        result['accepted'] += int(row['accepted'])
    generations = sorted((base / 'status').glob('*'), key=lambda p: int(p.name) if p.name.isdigit() else -1)
    if generations:
        for phase in ('admin', 'version'):
            receipt = read_json(generations[-1] / f'{phase}.json')
            if receipt:
                result['receipts'][phase] = receipt
        result['generation'] = int(generations[-1].name)
    return result


def instances(aws, state):
    """{host id: (instance id, state)} for the campaign's stack, found by tag."""
    rows = aws.json('ec2', 'describe-instances', '--filters', f"Name=tag:aws:cloudformation:stack-name,Values={state['stack']}",
                    'Name=instance-state-name,Values=pending,running,stopping,stopped', '--query',
                    'Reservations[].Instances[].[InstanceId,State.Name,Tags[?Key==`TelemetryLabHost`]|[0].Value]') or []
    found = {name: (instance, status) for instance, status, name in rows if name}
    outputs = state.get('outputs') or {}
    for os_name, key in (('linux', 'DebianInstanceId'), ('windows', 'WindowsInstanceId')):  # stacks without host tags
        if os_name not in found and outputs.get(key):
            status = next((s for i, s, _ in rows if i == outputs[key]), None)
            found[os_name] = (outputs[key], status)
    return found


def gather(state):
    """Every host's receipts: {'hosts': {'linux': [host...], 'windows': [host...]}}."""
    aws = Aws(state['region'])
    report = dict(id=state['id'], archive=f"s3://{state['bucket']}/{state['prefix']}/", stack=state['stack'],
                  expected=state['expected'], repetitions=state['repetitions'], hosts={})
    live = instances(aws, state) if state.get('outputs') else {}
    study = (state.get('outputs') or {}).get('WindowsStudyId')
    with tempfile.TemporaryDirectory() as tmp:
        # One listing for the whole pool: only the small receipts, never the evidence.
        aws('s3', 'sync', f"s3://{state['bucket']}/{state['prefix']}/", tmp, '--only-show-errors', '--exclude', '*',
            *[part for pattern in ('status.json', 'done.json', 'heartbeat.json', 'composites/studies/*/campaign/blocks/*',
                                   'composites/studies/*/campaign/status/*')
              for part in ('--include', f'linux/{pattern}', '--include', f'windows/{pattern}',
                           '--include', f'linux/hosts/*/{pattern}', '--include', f'windows/hosts/*/{pattern}')],
            check=False)
        for os_name, hosts in state_hosts(state).items():
            report['hosts'][os_name] = []
            for spec in hosts:
                folder = Path(tmp) / spec['path']
                instance, status = live.get(spec['id'], (None, None))
                host = dict(spec, instance=instance, state=status, status=read_json(folder / 'status.json'),
                            done=read_json(folder / 'done.json'), heartbeat=read_json(folder / 'heartbeat.json'),
                            expected=host_expected(state['expected'], os_name, spec, state['repetitions']))
                if os_name == 'windows':
                    host['composites'] = windows_composites(study, folder)
                report['hosts'][os_name].append(host)
    return report


# A host publishes a heartbeat every 5 (Linux) or 10 (Windows) minutes; the Windows watchdog
# reboots a host whose measurements stop changing for 90 minutes.
STALE_HEARTBEAT_MINUTES = 25
IDLE_PROGRESS_MINUTES = 60


def _age_minutes(stamp, when):
    if not stamp:
        return None
    then = datetime.datetime.fromisoformat(stamp.replace('Z', '+00:00'))
    if then.tzinfo is None:
        then = then.replace(tzinfo=datetime.timezone.utc)
    return (when - then).total_seconds() / 60


def stall_reason(os_name, host, when=None):
    """Why an unfinished host looks stuck, or None while it is finished or making progress."""
    when = when or now()
    if host.get('done'):
        return None
    if host.get('state') not in (None, 'running'):
        return f"instance is {host['state']}"
    beat = host.get('heartbeat') if os_name == 'windows' else host.get('status')
    stamp = (beat or {}).get('time' if os_name == 'windows' else 'updated')
    age = _age_minutes(stamp, when)
    if age is None:
        return None  # still provisioning; the first heartbeat follows the first-boot setup
    if age >= STALE_HEARTBEAT_MINUTES:
        return f'no heartbeat for {age:.0f} min'
    if os_name == 'windows':
        if str(beat.get('action', '')).startswith('stalled'):
            return beat['action']
        idle = _age_minutes(beat.get('last_progress'), when)
        if idle is not None and idle >= IDLE_PROGRESS_MINUTES:
            return f"no measurement progress for {idle:.0f} min (queue task {beat.get('queue')})"
    return None


def host_rows(os_name, host):
    """(cohort, accepted, planned, detail) rows for one host, in queue order."""
    rows = []
    status = host['status'] or {}

    def runner_row(cohort):
        row = (status.get('cohorts') or {}).get(cohort) or {}
        detail = row.get('state', 'pending')
        if row.get('suspect'):
            detail += f", {row['suspect']} suspect"
        if row.get('unresolved'):
            detail += f", {row['unresolved']} unresolved"
        return (cohort, row.get('accepted', 0), host['expected'][cohort], detail)
    if os_name == 'linux':
        return [runner_row('primitives'), runner_row('composites')]
    comp = host.get('composites') or {}
    receipts = comp.get('receipts') or {}
    if receipts.get('admin') and receipts.get('version'):
        done = all(r.get('complete') for r in receipts.values())
        retrying = status.get('phase') == 'retrying' and not host['done']
        detail = 'complete' if done else 'retrying unresolved work' if retrying else 'incomplete: ' + '; '.join(
            f"{p} {r.get('accepted')}/{r.get('planned')} {r.get('error') or ''}".strip() for p, r in receipts.items())
    else:
        detail = 'running' if comp.get('accepted') else 'pending'
    profiles = ', '.join(f"{p} {comp['by_profile'][p]}" for p in PROFILE_ORDER if p in comp.get('by_profile', {}))
    rows.append(('composites', comp.get('accepted', 0), host['expected']['composites'],
                 detail + (f' [{profiles}]' if profiles else '')))
    rows.append(runner_row('primitives'))
    return rows


def cohort_rows(report):
    """(os, cohort, accepted, planned, detail) rows in queue order, summed over each OS's hosts."""
    rows = []
    for os_name in ('linux', 'windows'):
        hosts = report['hosts'][os_name]
        per_host = [host_rows(os_name, host) for host in hosts]
        for position, (cohort, _, _, _) in enumerate(per_host[0]):
            accepted = sum(r[position][1] for r in per_host)
            if len(hosts) == 1:
                detail = per_host[0][position][3]
            else:
                states = {}
                for r in per_host:
                    word = r[position][3].split(',')[0].split(' [')[0].split(':')[0]
                    states[word] = states.get(word, 0) + 1
                detail = ', '.join(f'{n} {word}' for word, n in sorted(states.items()))
            rows.append((os_name, cohort, accepted, report['expected'][os_name][cohort], detail))
    return rows


def all_hosts(report):
    return [(os_name, host) for os_name in ('linux', 'windows') for host in report['hosts'][os_name]]


def status(args):
    state = load_state(args.campaign)
    report = gather(state)
    if args.json:
        print(json.dumps(report, indent=2))
        return
    print(f"campaign {report['id']}   {state['repetitions']} repetitions   archive {report['archive']}")
    stalled = {}
    pooled = any(len(hosts) > 1 for hosts in report['hosts'].values())
    for os_name, host in all_hosts(report):
        beat = (host['heartbeat'] or {}).get('time') or (host['status'] or {}).get('updated') or '-'
        stalled[host['id']] = stall_reason(os_name, host)
        problem = stalled[host['id']] or (host['status'] or {}).get('error') or (host['done'] and not host['done'].get('complete'))
        if pooled and not problem and not args.hosts:
            continue  # a healthy pool is summarized below; --hosts lists every host
        print(f"  {host['id']:<12}{host['instance'] or '-'}  {host['state'] or '-':<9} heartbeat {beat}"
              + (f"  {host['repetitions']} reps" if pooled else '')
              + (f"  ERROR {host['status']['error']}" if (host['status'] or {}).get('error') else '')
              + ('  DONE' if host['done'] else '')
              + (f"  STALLED: {stalled[host['id']]}" if stalled[host['id']] else ''))
    if pooled:
        for os_name, hosts in report['hosts'].items():
            finished = sum(1 for h in hosts if h['done'])
            print(f"  {os_name:<8}{len(hosts)} hosts: {finished} done, {len(hosts) - finished} working"
                  + (f", {sum(1 for h in hosts if stalled[h['id']])} stalled" if any(stalled[h['id']] for h in hosts) else ''))
    print()
    for os_name, cohort, accepted, planned, detail in cohort_rows(report):
        pct = 100.0 * accepted / planned if planned else 0
        print(f'  {os_name:<8}{cohort:<11}{accepted:>9,} / {planned:<9,} {pct:5.1f}%  {detail}')
    done = all(h['done'] for _, h in all_hosts(report))
    complete = done and all(h['done'].get('complete') for _, h in all_hosts(report))
    print('\n  ' + ('COMPLETE: every planned slot has an accepted measurement.' if complete else
                    'FINISHED with unresolved work; inspect the receipts, then `resume`.' if done else
                    'STALLED: run `resume` to restart the stalled queue.' if any(stalled.values()) else
                    'running'))


def verify(args):
    """Check every host's receipts against the plan and write the campaign index to the archive.

    The index is the merge of the pool: per host, its evidence folder, instance, seed and the
    global repetition numbers its local repetitions 1..n stand for. Each host already verified
    the size of every object it uploaded and stored a SHA-256 beside each raw archive.
    """
    state = load_state(args.campaign)
    aws = Aws(state['region'])
    report = gather(state)
    problems = []
    index = dict(id=state['id'], repetitions=state['repetitions'], expected=state['expected'], hosts={})
    listing = aws('s3', 'ls', '--recursive', f"s3://{state['bucket']}/{state['prefix']}/")
    keys = {line.split(None, 3)[3] for line in listing.splitlines() if len(line.split(None, 3)) == 4}
    for os_name in ('linux', 'windows'):
        index['hosts'][os_name] = []
        first = 1
        for host in report['hosts'][os_name]:
            done = host['done'] or {}
            if not done:
                problems.append(f"{host['id']}: no done receipt")
            elif not done.get('complete'):
                problems.append(f"{host['id']}: finished incomplete")
            accepted = {cohort: n for cohort, n, _, _ in host_rows(os_name, host)}
            for cohort, planned in host['expected'].items():
                if accepted.get(cohort) != planned:
                    problems.append(f"{host['id']}: {cohort} accepted {accepted.get(cohort)} of {planned}")
            base = f"{state['prefix']}/{host['path']}"
            for cohort in (('primitives', 'composites') if os_name == 'linux' else ('primitives',)):
                for name in ('raw.tgz', 'raw.tgz.sha256', 'summary.json'):
                    if f'{base}/{cohort}/{name}' not in keys:
                        problems.append(f"{host['id']}: missing {cohort}/{name}")
            if os_name == 'windows':
                raw = [k for k in keys if k.startswith(f'{base}/composites/') and k.endswith('/raw.tar.gz')]
                receipts = {k for k in keys if k.startswith(f'{base}/composites/') and k.endswith('/receipt.json')}
                missing = [k for k in raw if k[:-len('raw.tar.gz')] + 'receipt.json' not in receipts]
                if not raw or missing:
                    problems.append(f"{host['id']}: {len(missing)} composite archives without a receipt" if raw
                                    else f"{host['id']}: no composite archives")
            index['hosts'][os_name].append(dict(
                id=host['id'], path=host['path'], instance=host['instance'], seed=host['seed'],
                repetitions=host['repetitions'], first_global_repetition=first,
                accepted=accepted, complete=bool(done.get('complete'))))
            first += host['repetitions']
    index['complete'] = not problems
    index['problems'] = problems
    index['verified'] = now().isoformat(timespec='seconds')
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'index.json'
        path.write_text(json.dumps(index, indent=2) + '\n')
        aws.put(path, state['bucket'], f"{state['prefix']}/index.json")
    hosts = sum(len(v) for v in index['hosts'].values())
    if problems:
        print(f'{len(problems)} problem(s) across {hosts} host(s):')
        for line in problems[:40]:
            print('  ' + line)
        raise SystemExit(1)
    print(f"VERIFIED: {hosts} host(s) complete; index at s3://{state['bucket']}/{state['prefix']}/index.json")


def ssm(aws, instance, document, script, patience=600):
    # A host that has just started passes its EC2 status checks before its agent registers; until
    # then send-command answers InvalidInstanceId. Wait for the agent instead of failing.
    deadline = time.monotonic() + patience
    while True:
        try:
            command = aws.json('ssm', 'send-command', '--instance-ids', instance, '--document-name', document,
                               '--parameters', json.dumps({'commands': [script]}))['Command']['CommandId']
            break
        except RuntimeError as error:
            if 'InvalidInstanceId' not in str(error) or time.monotonic() >= deadline:
                raise
            time.sleep(10)
    while True:
        time.sleep(5)
        result = aws.json('ssm', 'get-command-invocation', '--command-id', command, '--instance-id', instance)
        if result['Status'] not in ('Pending', 'InProgress', 'Delayed'):
            return result


LINUX_RESUME = r'''set -eu
cd /opt/campaign
if systemctl is-active --quiet telemetry-lab-campaign.service; then echo 'queue already running'; exit 0; fi
for cohort in primitives composites; do
  s=evidence/$cohort/summary.json
  if [ -f "state/$cohort.done" ] && [ -f "$s" ] && ! python3 -c 'import json,sys; sys.exit(0 if json.load(open(sys.argv[1]))["complete"] else 1)' "$s"; then
    rm -f "state/$cohort.done"; echo "reopening $cohort"
  fi
done
rm -f state/stopped-once state/error
systemctl reset-failed telemetry-lab-campaign.service || true
systemctl start --no-block telemetry-lab-campaign.service
echo 'queue restarted'
'''

WINDOWS_RESUME = r'''$ErrorActionPreference = 'Stop'
$study = 'C:\lab\s-@STUDY@'
$gen = [int](Get-Content "$study\generation.txt")
$done = "C:\lab\campaign\done-$gen.json"
if (!(Test-Path $done)) {
    # Unfinished: make sure the queue is running. It resumes from its receipts; the watchdog
    # reboots a host whose measurements stop changing.
    if ((Get-ScheduledTask -TaskName 'TelemetryLab-Queue').State -eq 'Running') {'queue already running'; return}
    Start-ScheduledTask -TaskName 'TelemetryLab-Queue'
    'queue restarted'
    return
}
# Finished with unresolved work: reopen the incomplete primitives and retry failed composite
# blocks in a new generation (completed blocks and accepted measurements are reused).
$s = 'C:\lab\campaign\evidence\primitives\summary.json'
if ((Test-Path $s) -and !((Get-Content $s -Raw | ConvertFrom-Json).complete)) {Remove-Item 'C:\lab\campaign\state\primitives.done' -ErrorAction SilentlyContinue}
Set-Content "$study\generation.txt" ($gen + 1)
"advanced to generation $($gen + 1); rebooting"
'''


def resume(args):
    state = load_state(args.campaign)
    aws = Aws(state['region'])
    report = gather(state)
    stopped = [h for _, h in all_hosts(report) if h['state'] == 'stopped' and not (h['done'] or {}).get('complete')]
    if stopped:
        ids = [h['instance'] for h in stopped]
        print(f"Starting {len(ids)} stopped host(s): {', '.join(h['id'] for h in stopped)}")
        aws('ec2', 'start-instances', '--instance-ids', *ids)
        aws('ec2', 'wait', 'instance-status-ok', '--instance-ids', *ids)
    # Unfinished hosts get their queue restarted if it stopped; finished hosts with unresolved
    # work retry it. Complete hosts are left alone.
    for os_name, host in all_hosts(report):
        if (host['done'] or {}).get('complete') or not host['instance']:
            continue
        if os_name == 'linux':
            result = ssm(aws, host['instance'], 'AWS-RunShellScript', LINUX_RESUME)
            print(f"{host['id']}:", result['Status'], result.get('StandardOutputContent', '').strip())
            continue
        script = WINDOWS_RESUME.replace('@STUDY@', state['outputs']['WindowsStudyId'])
        result = ssm(aws, host['instance'], 'AWS-RunPowerShellScript', script)
        output = result.get('StandardOutputContent', '').strip()
        print(f"{host['id']}:", result['Status'], output)
        # A running queue that has stopped making progress is hung: reboot, and it resumes at boot.
        hung = 'already running' in output and 'progress' in (stall_reason('windows', host) or '')
        if 'rebooting' in output or hung:
            print(f"Rebooting {host['id']} ({host['instance']})")
            aws('ec2', 'reboot-instances', '--instance-ids', host['instance'])
    print('Resume requested; completed blocks and accepted measurements are reused. Check `status`.')


# Remove everything that belongs to the finished campaign and leave only what first-boot
# provisioning installed, then describe the result. The last output line is one JSON object.
LINUX_BAKE = r'''set -eu
[ -f /opt/campaign/done.json ] || { echo 'This host has no finished campaign'; exit 1; }
systemctl disable --now telemetry-lab-campaign.service >/dev/null 2>&1 || true
receipt=$(ls /opt/telemetry-lab/falco-*/receipt.json | head -1)
containers=$(docker ps -aq); [ -z "$containers" ] || docker rm -f $containers >/dev/null
docker image rm -f lab-falco-coverage:local >/dev/null 2>&1 || true
rm -rf /opt/campaign /etc/telemetry-lab /usr/local/lib/telemetry-lab-campaign /tmp/campaign-kit.zip \
  /etc/systemd/system/telemetry-lab-campaign.service /run/telemetry-lab-campaign.lock
systemctl daemon-reload
mkdir -p /opt/telemetry-lab
dpkg-query -W > /opt/telemetry-lab/image-packages.txt
python3 - "$receipt" > /opt/telemetry-lab/image.json <<'PY'
import hashlib, json, platform, subprocess, sys
receipt = json.load(open(sys.argv[1]))
packages = open('/opt/telemetry-lab/image-packages.txt', 'rb').read()
falco = subprocess.run(['dpkg-query', '-W', '-f', '${Version}', 'falco'], capture_output=True, text=True).stdout
print(json.dumps(dict(os='linux', kernel=platform.release(), falco_package=falco,
    collector_fix=dict(binary_sha256=receipt['binary_sha256'], inputs=receipt['inputs'], built=receipt['built']),
    docker=subprocess.run(['docker', '--version'], capture_output=True, text=True).stdout.strip(),
    packages=len(packages.splitlines()), packages_sha256=hashlib.sha256(packages).hexdigest())))
PY
# The next instance is a new machine: cloud-init provisions it again (every step is repeatable).
cloud-init clean --logs --machine-id >/dev/null
fstrim -a || true
sync
cat /opt/telemetry-lab/image.json
'''

WINDOWS_BAKE = r'''$ErrorActionPreference = 'Stop'
if (!(Test-Path 'C:\lab\campaign\done-*.json')) {throw 'This host has no finished campaign'}
if (Get-Service -Name WinDefend -ErrorAction SilentlyContinue) {throw 'Windows Defender is still present'}
$marker = [string](Get-Content 'C:\lab\provisioned.txt' -ErrorAction SilentlyContinue)
if (!$marker) {throw 'This host was provisioned before images were supported; bake from a newer campaign'}
foreach ($task in 'TelemetryLab-Queue', 'TelemetryLab-Watch') {
    Stop-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName $task -Confirm:$false -ErrorAction SilentlyContinue
}
$remove = @(Get-ChildItem 'C:\lab' -Directory -Filter 's-*') + @(Get-ChildItem 'C:\Temp' -Directory -Filter 'TelemetryLab-*' -ErrorAction SilentlyContinue)
$remove += @(Get-Item 'C:\lab\campaign', "$env:ProgramFiles\TelemetryLabStudy" -ErrorAction SilentlyContinue)
foreach ($item in $remove) {Remove-Item -LiteralPath $item.FullName -Recurse -Force}
& wevtutil.exe cl 'Microsoft-Windows-Sysmon/Operational'
$os = Get-CimInstance Win32_OperatingSystem
$description = @{os = 'windows'; provisioned = $marker; build = "$($os.Version).$((Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion').UBR)";
    defender = [string](Get-WindowsFeature -Name Windows-Defender).InstallState; hotfixes = @(Get-HotFix | ForEach-Object HotFixID | Sort-Object)}
$description | ConvertTo-Json -Compress | Set-Content 'C:\lab\image.json' -Encoding UTF8
# Without this EC2Launch would treat the next instance as already set up and skip its user data.
& "$env:ProgramFiles\Amazon\EC2Launch\EC2Launch.exe" reset --clean
if ($LASTEXITCODE) {throw 'EC2Launch reset failed'}
Get-Content 'C:\lab\image.json' -Raw
'''


def bake(args):
    """Make a machine image from a finished campaign host, for the next campaign's hosts.

    A host launched from the image skips the slow first-boot work (the collector build on Linux;
    Windows setup and the Defender-removal reboot). The image holds no campaign: the release
    bundle and the campaign description are still staged and verified at every boot.
    """
    state = load_state(args.campaign)
    aws = Aws(state['region'])
    report = gather(state)
    selected = ('linux', 'windows') if args.os == 'both' else (args.os,)
    sources = {os_name: report['hosts'][os_name][0] for os_name in selected}
    for os_name, host in sources.items():
        if not (host['done'] or {}).get('complete') or not host['instance']:
            raise SystemExit(f"{host['id']} has not finished its campaign completely; bake from a complete host")
    stopped = [h['instance'] for h in sources.values() if h['state'] == 'stopped']
    if stopped:
        aws('ec2', 'start-instances', '--instance-ids', *stopped)
        aws('ec2', 'wait', 'instance-status-ok', '--instance-ids', *stopped)
    images = {}
    for os_name, host in sources.items():
        instance = host['instance']
        document, script = (('AWS-RunShellScript', LINUX_BAKE) if os_name == 'linux' else ('AWS-RunPowerShellScript', WINDOWS_BAKE))
        deadline = time.monotonic() + 600
        while True:  # the SSM agent registers a little after the instance checks pass
            online = aws.json('ssm', 'describe-instance-information', '--filters', f'Key=InstanceIds,Values={instance}',
                              '--query', 'InstanceInformationList[].PingStatus')
            if online == ['Online']:
                break
            if time.monotonic() > deadline:
                raise SystemExit(f'{instance} did not come online in Systems Manager')
            time.sleep(10)
        print(f"Cleaning {host['id']} ({instance})")
        result = ssm(aws, instance, document, script)
        lines = result.get('StandardOutputContent', '').strip().splitlines()
        if result['Status'] != 'Success' or not lines:
            raise SystemExit(f"{host['id']}: cleaning failed: {result.get('StandardErrorContent', '').strip() or lines}")
        description = json.loads(lines[-1].lstrip('\ufeff'))
        aws('ec2', 'stop-instances', '--instance-ids', instance)
        aws('ec2', 'wait', 'instance-stopped', '--instance-ids', instance)
        source = aws.json('ec2', 'describe-instances', '--instance-ids', instance, '--query',
                          'Reservations[0].Instances[0].[ImageId,InstanceType]')
        name = f"telemetry-lab-{os_name}-{state['id']}"
        image = aws.json('ec2', 'create-image', '--instance-id', instance, '--name', name, '--description',
                         f"telemetry-lab {os_name} measurement host baked from campaign {state['id']}",
                         '--tag-specifications', *[f'ResourceType={kind},Tags=[{{Key=Name,Value={name}}},{{Key=TelemetryLabImage,Value={os_name}}}]'
                                                   for kind in ('image', 'snapshot')])['ImageId']
        images[os_name] = dict(description, image=image, name=name, source_campaign=state['id'], source_instance=instance,
                               base_image=source[0], instance_type=source[1], baked=now().isoformat(timespec='seconds'))
        print(f'  {image} requested')
    for os_name, record in images.items():
        deadline = time.monotonic() + 3600
        while True:
            status = aws('ec2', 'describe-images', '--image-ids', record['image'], '--query', 'Images[0].State', '--output', 'text').strip()
            if status == 'available':
                break
            if status != 'pending' or time.monotonic() > deadline:
                raise SystemExit(f"{record['image']} is {status}")
            time.sleep(20)
        record['volume_gib'] = aws.json('ec2', 'describe-images', '--image-ids', record['image'], '--query',
                                        'Images[0].BlockDeviceMappings[0].Ebs.VolumeSize')
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'image.json'
            path.write_text(json.dumps(record, indent=2) + '\n')
            aws.put(path, state['bucket'], f"images/{record['image']}.json")
    state.setdefault('images', {}).update(images)
    save_state(state)
    flags = ' '.join(f"--{'debian' if os_name == 'linux' else 'windows'}-ami-id {r['image']}" for os_name, r in images.items())
    print(f"Images ready; their descriptions are under s3://{state['bucket']}/images/. Use them with:\n  campaign.py start ... {flags}")


def destroy(args):
    state = load_state(args.campaign)
    report = gather(state)
    unfinished = [host['id'] for _, host in all_hosts(report) if not host['done']]
    if unfinished and not args.force:
        raise SystemExit(f"{', '.join(unfinished)} host(s) have not published a done receipt; "
                         'pass --force to destroy anyway (evidence already archived stays in S3)')
    print(f"Destroying {state['stack']}. The archive s3://{state['bucket']}/{state['prefix']}/ is kept.")
    # Delete through CloudFormation rather than `cdk destroy`: synthesizing the app needs the staged
    # bundles, which are removed from this machine once the frozen inputs are archived in S3.
    region = state['region']
    subprocess.run(['aws', 'cloudformation', 'delete-stack', '--region', region, '--stack-name', state['stack']], check=True)
    subprocess.run(['aws', 'cloudformation', 'wait', 'stack-delete-complete', '--region', region,
                    '--stack-name', state['stack']], check=True)
    print(f"{state['stack']}: destroyed")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('start', help='freeze inputs, deploy the lab and start both host queues')
    source = p.add_mutually_exclusive_group(required=True)
    source.add_argument('--release', help='GitHub release tag whose bundles to measure, e.g. v0.4.0')
    source.add_argument('--from-ci', action='store_true', help='assemble bundles from the latest green main CI artifacts')
    source.add_argument('--bundles', help='directory with telemetry-lab-*-linux.tar.gz and -windows.zip')
    p.add_argument('--version', help='bundle version label for --from-ci (default 0.0.0-ci.<commit>)')
    p.add_argument('--branch', help="with --from-ci, prefer this branch's green CI runs (feature validation before merge); "
                                    'workflows the branch did not run come from main')
    p.add_argument('--repetitions', type=int, default=200, help='accepted measurements per test/build/mode (default 200)')
    p.add_argument('--seed', type=int, help='randomization seed for the execution order (default: random, recorded)')
    p.add_argument('--region', default=os.environ.get('AWS_REGION') or os.environ.get('AWS_DEFAULT_REGION') or 'us-west-2')
    p.add_argument('--stack', default='TelemetryLabCampaign')
    p.add_argument('--archive-bucket', help='permanent evidence bucket (default telemetry-lab-archive-<account>-<region>)')
    p.add_argument('--tools', help='directory holding the pinned python.zip, sysmon.zip and detector.zip (first run only)')
    p.add_argument('--windows-ami-id')
    p.add_argument('--debian-ami-id')
    p.add_argument('--linux-hosts', type=int, default=1, help='identical Debian hosts sharing the repetitions (default 1)')
    p.add_argument('--windows-hosts', type=int, default=1, help='identical Windows hosts sharing the repetitions (default 1)')
    p.add_argument('--disk-gib', type=int, help='root volume per host (default 300 for campaigns)')
    p.add_argument('--keep-running', action='store_true', help='do not stop each host after its queue finishes')
    for name, helptext in [('status', 'show progress from S3 and EC2'), ('resume', 'restart stopped hosts and retry unresolved work'),
                           ('verify', 'check every host against the plan and write the campaign index'),
                           ('bake', 'make machine images from the finished first host of each OS'),
                           ('destroy', 'tear down the lab stack (keeps the archive)')]:
        q = sub.add_parser(name, help=helptext)
        q.add_argument('--campaign', help='campaign ID (default: the most recent)')
        if name == 'status':
            q.add_argument('--json', action='store_true')
            q.add_argument('--hosts', action='store_true', help='list every host of a pool, not only those needing attention')
        if name == 'bake':
            q.add_argument('--os', choices=('linux', 'windows', 'both'), default='both')
        if name == 'destroy':
            q.add_argument('--force', action='store_true')
    args = parser.parse_args()
    if args.command == 'start' and args.repetitions < 1:
        parser.error('--repetitions must be positive')
    if args.command == 'start' and args.branch and not args.from_ci:
        parser.error('--branch requires --from-ci')
    {'start': start, 'status': status, 'resume': resume, 'verify': verify, 'bake': bake,
     'destroy': destroy}[args.command](args)


if __name__ == '__main__':
    main()
