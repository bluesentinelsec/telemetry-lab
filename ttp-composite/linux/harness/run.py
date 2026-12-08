#!/usr/bin/env python3
"""Run the C matrix on the Linux lab host; preserve exact-rule evidence.

Each measured process runs in a fresh, network-isolated disposable container.
Fixture preparation completes before the journal cursor is captured. Missing
alerts remain valid outcomes; failed behavior or collector health never does.
"""
import argparse
import datetime
import hashlib
import json
import lzma
import random
import re
import subprocess
import time
import urllib.request
import uuid
from pathlib import Path
from validate_manifest import validate

SERVICE = 'falco-coverage.service'

class CommandError(subprocess.CalledProcessError):
    """A failed command whose message keeps the end of its stderr for the evidence record."""
    def __str__(self):
        return super().__str__() + ' ' + (self.stderr or '')[-500:].strip()

def command(args, **kwargs):
    try:
        return subprocess.run(args, text=True, capture_output=True, check=True, timeout=60, **kwargs).stdout.strip()
    except subprocess.CalledProcessError as error:
        raise CommandError(error.returncode, error.cmd, error.output, error.stderr) from None

def detector_provenance():
    pid = command(['systemctl', 'show', SERVICE, '-p', 'MainPID', '--value'])
    if not pid.isdigit() or int(pid) == 0:
        raise RuntimeError('Cannot inventory a stopped detector')
    executable = Path('/proc') / pid / 'exe'
    binary = executable.resolve(strict=True)
    result = {'path': str(binary), 'sha256': hashlib.sha256(executable.read_bytes()).hexdigest(),
              'version': json.loads(command([str(executable), '--version', '-o', 'json_output=true']))}
    receipt = binary.parent.parent / 'receipt.json'
    if receipt.is_file():
        result['build_receipt'] = json.loads(receipt.read_text())
    return result

def detector_state():
    state = command(['systemctl', 'show', SERVICE, '-p', 'ActiveState', '-p', 'MainPID'])
    if 'ActiveState=active' not in state or 'MainPID=0' in state:
        raise RuntimeError('Falco is not healthy: ' + state)
    with urllib.request.urlopen('http://127.0.0.1:8765/metrics', timeout=5) as response:
        metrics = response.read().decode()
    counters = {}
    for line in metrics.splitlines():
        if line.startswith('#') or not line.strip():
            continue
        name, value, *_ = line.split()
        if 'drops' in name or 'n_evts' in name:
            counters[name] = float(value)
    if not any('drops' in name for name in counters):
        raise RuntimeError('No kernel-drop counters available; cannot certify collection')
    return {'service': state, 'counters': counters, 'metrics': metrics}

def health_ok(before, after):
    if before['service'] != after['service']:
        return False
    if before['counters'].keys() != after['counters'].keys():
        return False
    for name, value in before['counters'].items():
        new = after['counters'][name]
        if new < value or ('drops' in name and new != value):
            return False
    return True

def attributed_alerts(log, container_id):
    alerts = []
    for line in log.splitlines():
        try:
            event = json.loads(line)
        except (ValueError, TypeError):
            continue
        if not isinstance(event, dict) or not event.get('rule'):
            continue
        cid = str(event.get('output_fields', {}).get('container.id', ''))
        # Falco normally emits the first 12 hex characters. No substring matching.
        if len(cid) >= 12 and container_id.startswith(cid):
            alerts.append(event)
    return alerts

def score(case, execution, alerts, collection_ok, selected):
    marker = ('CONTROL_OK ' if case.get('control') else 'CASE_OK ') + case['id']
    behavior_ok = execution.returncode == 0 and marker in execution.stdout.splitlines()
    matches = sorted({a['rule'] for a in alerts})
    target = None if case.get('control') else case.get('rule')
    return {'behavior_ok': behavior_ok, 'collection_ok': collection_ok,
            'valid': behavior_ok and collection_ok, 'target_fired': target in matches if target else None,
            'negative_control_ok': not (set(matches) & selected) if not target else None,
            'matched_rules': matches}

def suite_ok(records, target_rules):
    """Require demonstrated targets, not an alert from every runtime.

    A healthy, successful execution without an alert is valid research data.
    """
    observed={r['target_rule'] for r in records if r.get('valid') and r.get('target_fired')}
    return (all(r['valid'] for r in records)
            and all(r.get('negative_control_ok') for r in records
                    if r['case']=='negative' or r.get('control'))
            and set(target_rules) <= observed)

# Cases that run under a name a rule expects. The measured program itself is renamed for
# the victim-application cases; the benign helper is renamed for the named-tool cases.
VICTIM_NAMES = {'trusted_server_read': 'nginx', 'db_server_child': 'mysqld',
                'sshd_liblzma_read': 'sshd', 'java_class_download': 'java'}
STAGED_CASES = set(VICTIM_NAMES) | {'miner_process', 'gpu_tool_execution'}

def measured_executable(config, case):
    if case['id'] in VICTIM_NAMES:
        return '/opt/lab-victim/' + VICTIM_NAMES[case['id']]
    return '/opt/coverage/' + config + '/coverage/' + case['id']

# Host-side lab configuration for cases whose rule needs a kernel object, made before the
# container exists and undone after the journal is read (outside the measurement window).
LAB_STATE = Path('/var/lib/telemetry-lab')
KERNEL_MODULE = 'ts_kmp'  # in-tree text-search library: no devices, hooks or parameters

def unload_kernel_module():
    if Path('/sys/module', KERNEL_MODULE).exists():
        command(['rmmod', KERNEL_MODULE])

# Cases whose measured program deploys a container through the Docker Engine API. The
# children are sibling containers on the host daemon; their alerts are attributed to the
# execution that created them, found from the daemon's event log for the window.
DEPLOY_CASES = {'privileged_container_launch', 'capable_container_launch', 'sensitive_mount_container_launch',
                'disallowed_container_launch', 'root_container_launch'}
# The images a deployed child runs: the measured image under a repository the site
# allow-list (lab-configuration.yaml) approves, and under one it does not.
DEPLOY_IMAGES = ('telemetry-lab/deploy-child:fixture', 'telemetry-lab/unapproved:fixture')

def created_containers(since, until, exclude):
    events = command(['docker', 'events', '--since', since, '--until', until, '--filter', 'type=container',
                      '--filter', 'event=create', '--format', '{{.Actor.ID}}'])
    return sorted({line for line in events.split() if line not in exclude})

def host_fixture(case, output, image=None):
    """Return (container options, cleanup) for host-side fixtures of a case."""
    if case['id'] == 'kernel_module_load':
        # The running kernel's own signed module, decompressed so it can be loaded from memory.
        source = Path(command(['modinfo', '-n', KERNEL_MODULE]))
        directory = LAB_STATE / 'kmod'
        directory.mkdir(parents=True, exist_ok=True)
        image = lzma.decompress(source.read_bytes()) if source.suffix == '.xz' else source.read_bytes()
        (directory / (KERNEL_MODULE + '.ko')).write_bytes(image)
        unload_kernel_module()
        (output / 'host-fixture.json').write_text(json.dumps({'module': KERNEL_MODULE, 'source': str(source),
            'sha256': hashlib.sha256(image).hexdigest()}) + '\n')
        return ['--cap-add', 'SYS_MODULE', '--mount', f'type=bind,src={directory},dst=/opt/lab-kmod,readonly'], unload_kernel_module
    if case['id'] == 'block_device_read':
        # A read-only loop device over a fixture image stands in for a virtual disk.
        image = LAB_STATE / 'block-device.img'
        LAB_STATE.mkdir(parents=True, exist_ok=True)
        image.write_bytes(b'telemetry-lab-fixture\n'.ljust(1 << 20, b'\0'))
        loop = command(['losetup', '--find', '--show', '--read-only', str(image)])
        (output / 'host-fixture.json').write_text(json.dumps({'loop_device': loop, 'container_path': '/dev/vdb',
            'sha256': hashlib.sha256(image.read_bytes()).hexdigest()}) + '\n')
        return ['--device', loop + ':/dev/vdb:r'], lambda: command(['losetup', '--detach', loop])
    if case['id'] in DEPLOY_CASES and image:
        # A one-label layer on the measured image gives each child image its own image ID,
        # so the detector reports the child's own repository (shared IDs resolve to one name).
        # Built once per measured image (the base ID is recorded as a label). BuildKit
        # resolves FROM by name from the local store, so the base is named first.
        base = command(['docker', 'image', 'inspect', '--format', '{{.Id}}', image])
        command(['docker', 'tag', base, 'telemetry-lab/deploy-base:fixture'])
        for tag in DEPLOY_IMAGES:
            current = subprocess.run(['docker', 'image', 'inspect', '--format',
                                      '{{index .Config.Labels "telemetry-lab.base"}}', tag],
                                     text=True, capture_output=True).stdout.strip()
            if current != base:
                command(['docker', 'build', '--quiet', '--tag', tag, '-'],
                        input=f'FROM telemetry-lab/deploy-base:fixture\n'
                              f'LABEL telemetry-lab.fixture={tag.split(":")[0]} telemetry-lab.base={base}\n')
        return [], None
    return [], None

def container_options(case, output):
    options = ['--network', 'none', '--cap-add', 'SYS_PTRACE', '--cap-add', 'NET_ADMIN',
               '--security-opt', 'seccomp=unconfined', '--security-opt', 'apparmor=unconfined',
               '--tmpfs', '/dev/shm:rw,exec,nosuid,size=16m']
    if case['id'] in {'privileged_mount', 'privileged_debugfs'}:
        options += ['--privileged']
    if case['id'] in {'namespace_setns', 'release_agent_write'}:
        options += ['--cap-add', 'SYS_ADMIN']
    if case['id'] in STAGED_CASES:
        # Runtime-renamed copies live on a private tmpfs, not in the image's upper layer.
        options += ['--tmpfs', '/opt/lab-victim:rw,exec,nosuid,size=64m']
    options += peer_witness(case, output)
    if case['id'] in DEPLOY_CASES:
        options += ['--mount', 'type=bind,src=/var/run/docker.sock,dst=/var/run/docker.sock']
    if case['id'] == 'k8s_api_contact':
        # The service environment Kubernetes gives every pod.
        options += ['--env', 'KUBERNETES_SERVICE_HOST=198.18.0.6', '--env', 'KUBERNETES_SERVICE_PORT=443']
    if case['id'] == 'namespace_external_connect':
        # The pod-namespace label a Kubernetes runtime sets; lab-configuration.yaml
        # restricts this namespace to the local subnet.
        options += ['--label', 'io.kubernetes.pod.namespace=telemetry-lab']
    if case['id'] == 'host_path_read':
        host_fixture = output.resolve() / 'host-fixture'
        host_fixture.write_text('telemetry-lab-fixture\n')
        options += ['--mount', f'type=bind,src={host_fixture},dst=/host/telemetry-lab/fixture,readonly']
    return options

def prepare_container(cid, config, case):
    command(['docker', 'exec', cid, 'ip', 'addr', 'add', '169.254.169.254/32', 'dev', 'lo'])
    command(['docker', 'exec', cid, 'ip', 'addr', 'add', '198.18.0.1/32', 'dev', 'lo'])
    if case['id'] == 'k8s_api_contact':
        command(['docker', 'exec', cid, 'ip', 'addr', 'add', '198.18.0.6/32', 'dev', 'lo'])
    command(['docker', 'exec', cid, '/opt/coverage/' + config + '/coverage/fixture_prepare'])
    command(['docker', 'exec', cid, 'sh', '-c',
        "mkdir -p /var/lib/rpm; "
        "printf 'BEGIN PRIVATE KEY telemetry-lab\\n' > /tmp/lab/key-search; "
        "printf 'aws_access_key_id=telemetry-lab\\n' > /tmp/lab/aws-search; "
        "printf 'dGVsZW1ldHJ5LWxhYi1maXh0dXJlCg==\\n' > /tmp/lab/encoded"])
    command(['docker', 'exec', cid, 'python3', '/opt/lab-fixtures/prepare.py', case['id'], config, 'control' if case.get('control') else 'active'])
    if case['id'] == 'namespace_setns':
        # A namespace handle created before capture; no harness alerts are scored.
        command(['docker', 'exec', '-d', cid, 'unshare', '--net', 'sh', '-c',
                 'ln -s /proc/$$/ns/net /tmp/lab/netns; exec sleep infinity'])
        for _ in range(50):
            ready = subprocess.run(['docker', 'exec', cid, 'test', '-e', '/tmp/lab/netns'], capture_output=True)
            if ready.returncode == 0: break
            time.sleep(0.1)
        else: raise RuntimeError('Namespace fixture did not become ready')

# Cases whose measured program talks to a network peer. The peer runs in its own
# container that shares the measured container's network namespace, so the peer's
# events (accepting the connection, serving the session) carry the peer's container
# ID and are not attributed to the measured program. They are kept separately.
PEER_CASES = {'k8s_api_contact', 'namespace_external_connect', 'proxy_environment', 'ingress_copy', 'web_child', 'network_tool', 'shell_network',
              'npm_network_tool', 'netcat_exec', 'web_reverse_shell', 'interpreter_outbound',
              'java_class_download', 'remote_copy', 'ssh_nonstandard'}

# Where the peer is the only witness of the remote outcome (the command run by ncat --exec,
# the reverse shell's output), it records that outcome in /tmp/lab/received. That one file
# is shared with the measured container, which verifies it; a copy stays in the evidence.
PEER_WITNESS_CASES = {'netcat_exec', 'web_reverse_shell'}

def peer_witness(case, output):
    if case['id'] not in PEER_WITNESS_CASES:
        return []
    witness = output.resolve() / 'peer-received'
    if not witness.exists():
        witness.write_bytes(b'')
    return ['--mount', f'type=bind,src={witness},dst=/tmp/lab/received']

def prepare_peer(cid, peer, case):
    command(['docker', 'exec', peer, 'python3', '/opt/lab-fixtures/peer.py', case['id']])
    if case['id'] == 'ssh_nonstandard':
        # The client side of the key pair and the pinned host key go to the measured container.
        for file in ('sshkey', 'known_hosts'):
            data = subprocess.run(['docker', 'exec', peer, 'cat', '/tmp/lab/' + file],
                                  check=True, capture_output=True).stdout
            subprocess.run(['docker', 'exec', '-i', cid, 'sh', '-c', 'umask 077; cat > /tmp/lab/' + file],
                           input=data, check=True, capture_output=True)

def execution_command(cid, config, case):
    if case['id'] in {'protected_shell', 'web_shell', 'web_child', 'web_reverse_shell', 'npm_network_tool'}:
        return ['docker','exec',cid,'python3','/opt/lab-fixtures/invoke.py',case['id'],config,'control' if case.get('control') else 'active']
    return ['docker','exec',cid,measured_executable(config, case)] + (['--control'] if case.get('control') else [])

def utc_iso(ns=None):
    seconds = (time.time_ns() if ns is None else ns) / 1e9
    return datetime.datetime.fromtimestamp(seconds, datetime.timezone.utc).isoformat()

class Measurement:
    """One measured container with every per-case fixture, shared by the single and batch paths.

    create() applies host fixtures and creates the container; prepare() starts it and brings up
    in-container fixtures and the network peer; attribute() selects the alerts that belong to the
    measured program (its own container and, for deploy cases, the children it created in the
    window); teardown() removes the container, peer, leftover children and host fixtures.
    Every case-specific setup lives here, so a path that uses this class cannot skip one.
    """
    def __init__(self, case, config, output, image, name=None):
        self.case, self.config, self.output, self.image = case, config, output, image
        self.name = name or 'labcov-' + uuid.uuid4().hex[:16]
        self.cid = self.peer = self.undo = self.window_start = None
        self.children, self.children_read = set(), False

    def create(self):
        options = container_options(self.case, self.output)
        fixture_options, self.undo = host_fixture(self.case, self.output, self.image)
        self.window_start = utc_iso()
        self.cid = command(['docker', 'create', '--name', self.name, *options, *fixture_options, self.image])
        return self.cid

    def prepare(self):
        command(['docker', 'start', self.cid])
        prepare_container(self.cid, self.config, self.case)
        if self.case['id'] in PEER_CASES:
            self.peer = command(['docker', 'run', '-d', '--name', self.name + '-peer', '--network', 'container:' + self.cid,
                                 '--label', 'telemetry-lab.role=fixture-peer', *peer_witness(self.case, self.output), self.image])
            prepare_peer(self.cid, self.peer, self.case)

    def containers(self):
        return {c for c in (self.cid, self.peer) if c}

    def find_children(self, since, until, exclude=()):
        """Record the containers a deploy case created in the window; call it as soon as the run ends.

        The Docker daemon keeps only its most recent events (256 in current releases). A capture
        that runs many programs before it reads the history can push a run's create event out,
        and the alert on its child would then be attributed to nobody.
        """
        if self.case['id'] in DEPLOY_CASES:
            self.children |= set(created_containers(since, until, self.containers() | set(exclude)))
            self.children_read = True
        return sorted(self.children)

    def attribute(self, log, since, until, exclude=()):
        """Return (alerts, child container IDs, peer alerts or None) for this measurement."""
        alerts = attributed_alerts(log, self.cid) if self.cid else []
        children = []
        if self.case['id'] in DEPLOY_CASES:
            # A capture that read them when the run ended does not ask the history again.
            children = sorted(self.children) if self.children_read else self.find_children(since, until, exclude)
            for child in children:
                alerts += attributed_alerts(log, child)
        peer_alerts = attributed_alerts(log, self.peer) if self.peer else None
        return alerts, children, peer_alerts

    def teardown(self, exclude=()):
        if not self.cid:
            # Container creation failed; only the host fixture can exist.
            if self.undo: self.undo()
            return
        try:
            cleanup = subprocess.run(['docker', 'rm', '-f', *sorted(self.containers())], capture_output=True, timeout=30)
            if self.case['id'] in DEPLOY_CASES:
                # Any child the program could not remove itself is never left behind.
                found = created_containers(self.window_start, utc_iso(), self.containers() | set(exclude))
                leftover = sorted(set(found) | self.children)  # the history may no longer hold them
                if leftover:
                    subprocess.run(['docker', 'rm', '-f', *leftover], capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError) as error:
            (self.output / 'cleanup-error.txt').write_text(str(error))
            raise RuntimeError('Container cleanup failed; stop and inspect preserved evidence') from error
        if cleanup.returncode:
            (self.output / 'cleanup-error.txt').write_text(repr(cleanup.stderr))
            raise RuntimeError('Container cleanup failed; stop and inspect preserved evidence')
        if self.undo:
            self.undo()

def execute(case, config, output, image, functional_only=False):
    exe = measured_executable(config, case)
    output.mkdir(parents=True)
    m = Measurement(case, config, output, image)
    try:
        cid = m.create()
        m.prepare()
        peer = m.peer
        # Flush preparation events. The namespace fixture remains idle where needed.
        time.sleep(2 if not functional_only else 0)
        before = detector_state() if not functional_only else None
        (output / 'health-before.json').write_text(json.dumps(before)+'\n')
        cursor = None
        if not functional_only:
            latest = command(['journalctl', '-u', SERVICE, '-n', '1', '--show-cursor', '--no-pager'])
            cursor = re.search(r'-- cursor: (.+)', latest).group(1)
        started = utc_iso()
        try:
            execution = subprocess.run(execution_command(cid, config, case),
                                       text=True, capture_output=True, timeout=20)
        except subprocess.TimeoutExpired as error:
            def partial(value):
                return value.decode(errors='replace') if isinstance(value, bytes) else value or ''
            (output / 'stdout.txt').write_text(partial(error.stdout))
            (output / 'stderr.txt').write_text(partial(error.stderr))
            (output / 'execution.json').write_text(json.dumps({'returncode': None, 'timed_out': True,
                'stdout': partial(error.stdout), 'stderr': partial(error.stderr), 'started': started, 'container_id': cid})+'\n')
            raise
        # Persist native outcome before any collector query can fail.
        (output / 'stdout.txt').write_text(execution.stdout)
        (output / 'stderr.txt').write_text(execution.stderr)
        (output / 'execution.json').write_text(json.dumps({'returncode': execution.returncode, 'stdout': execution.stdout, 'stderr': execution.stderr, 'started': started, 'container_id': cid})+'\n')
        time.sleep(3 if not functional_only else 0)
        collection_error = None
        try:
            after = detector_state() if not functional_only else None
        except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as error:
            after = {'error': str(error)}
            collection_error = str(error)
        try:
            log = command(['journalctl', '-u', SERVICE, '--after-cursor', cursor, '-o', 'cat', '--no-pager']) if cursor else ''
        except (OSError, subprocess.SubprocessError) as error:
            log = ''
            collection_error = str(error)
        if functional_only:
            alerts, children, peer_alerts = [], [], ([] if peer else None)
        else:
            alerts, children, peer_alerts = m.attribute(log, started, utc_iso())
        if peer:
            (output / 'peer-alerts.json').write_text(json.dumps(peer_alerts, indent=2) + '\n')
        (output / 'journal.jsonl').write_text(log + '\n')
        (output / 'stdout.txt').write_text(execution.stdout)
        (output / 'stderr.txt').write_text(execution.stderr)
        (output / 'alerts.json').write_text(json.dumps(alerts, indent=2) + '\n')
        (output / 'health.json').write_text(json.dumps({'before':before, 'after':after}, indent=2) + '\n')
        record = {'case': case['id'], 'target_rule': case.get('rule'), 'config': config,
                  'container_id': cid, 'peer_container_id': peer, 'child_container_ids': children, 'started': started, 'exit_code':execution.returncode,
                  'functional_only':functional_only, 'control':bool(case.get('control')), 'executable':exe}
        record['collection_error'] = collection_error
        record.update(score(case, execution, alerts, health_ok(before,after) if before and not collection_error else False,
                            {c['rule'] for c in validate()['cases']}))
        (output / 'result.json').write_text(json.dumps(record, indent=2) + '\n')
        return record
    finally:
        m.teardown()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--image',default='lab-falco-coverage:local')
    parser.add_argument('--repetitions',type=int,default=3)
    parser.add_argument('--seed',type=int,default=20260921)
    parser.add_argument('--case',action='append',dest='cases')
    parser.add_argument('--config', action='append', dest='configs', help='Repeat to select configurations; default: all implemented')
    parser.add_argument('--functional-only',action='store_true')
    args=parser.parse_args()
    if args.repetitions < 1: parser.error('repetitions must be positive')
    args.output.mkdir(parents=True,exist_ok=False)
    manifest=validate()
    configs=args.configs or manifest['configs']
    if len(configs) != len(set(configs)) or not set(configs) <= set(manifest['configs']):
        parser.error('configurations must be known and unique')
    image_id=command(['docker','image','inspect',args.image,'--format','{{.Id}}'])
    cases=manifest['cases']
    if args.cases:
        if not set(args.cases) <= {c['id'] for c in cases}: parser.error('unknown case')
        cases=[c for c in cases if c['id'] in args.cases]
    target_cases=cases
    cases=cases + [{**c, 'control':True} for c in cases] + [{'id':'negative'}]
    plan=[];rng=random.Random(args.seed)
    for rep in range(1,args.repetitions+1):
        block=[{'repetition':rep,'case':c,'config':cfg} for c in cases for cfg in configs]
        rng.shuffle(block);plan.extend(block)
    provenance={'manifest':manifest,'selected_configs':configs,'image_id':image_id,'seed':args.seed,'plan':plan,
                'kernel':command(['uname','-r']),'architecture':command(['uname','-m']),
                'docker':command(['docker','--version']),
                'falco':detector_provenance() if not args.functional_only else None}
    here=Path(__file__).resolve().parent
    provenance['suite_files_sha256']={
        str(p.relative_to(here)):hashlib.sha256(p.read_bytes()).hexdigest()
        for p in here.rglob('*') if p.is_file() and '__pycache__' not in p.parts
    }
    provenance['binary_sha256']=command(['docker','run','--rm','--network','none',image_id,
        'sha256sum',*['/opt/coverage/'+cfg+'/coverage/'+name for cfg in configs
                       for name in [c['id'] for c in manifest['cases']]+['negative','fixture_prepare']],
        '/opt/coverage/helper'])
    (args.output/'provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
    records=[]
    for index,item in enumerate(plan):
        dest=args.output/f"{index:04d}-{item['config']}-{item['case']['id']}"
        try:
            record=execute(item['case'],item['config'],dest,image_id,args.functional_only)
        except Exception as error:
            dest.mkdir(parents=True,exist_ok=True)
            record={'case':item['case']['id'],'config':item['config'],'valid':False,
                    'behavior_ok':False,'error':str(error),'control':bool(item['case'].get('control'))}
            (dest/'result.json').write_text(json.dumps(record,indent=2)+'\n')
        record['repetition']=item['repetition'];records.append(record)
        print(json.dumps(record),flush=True)
    qualified={r['target_rule'] for r in records if r.get('valid') and r.get('target_fired')}
    positives={(r['case'],r['config']) for r in records if r.get('valid') and r.get('target_fired')}
    controls={(r['case'],r['config']) for r in records if r.get('valid') and r.get('control') and r.get('negative_control_ok')}
    paired=sorted(positives & controls)
    summary={'executions':len(records),'valid':sum(r['valid'] for r in records),
             'behavior_successes':sum(r['behavior_ok'] for r in records),
             'qualified_rules':len(qualified),'qualified_rule_names':sorted(qualified),
             'negative_controls_pass':all(r.get('valid') and r.get('negative_control_ok') for r in records if r['case']=='negative' or r.get('control')),
             'qualified_case_configurations':len(paired),'paired_qualification':paired,
             'functional_only':args.functional_only,'records':records}
    (args.output/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='records'},indent=2))
    if args.functional_only:
        return 0 if all(r['behavior_ok'] for r in records) else 1
    return 0 if suite_ok(records,{c['rule'] for c in target_cases}) else 1

if __name__ == '__main__':
    raise SystemExit(main())
