#!/usr/bin/env python3
"""Run the campaign analysis on a short-lived host in AWS, so raw evidence never leaves AWS.

    analysis_host.py up    [--campaign ID]   create the host (role, NAT subnet, instance) and wait for it
    analysis_host.py run   [--campaign ID]   upload this directory's code, run measure -> analyze -> figs -> paper
    analysis_host.py exec  [--campaign ID] -- <shell command>   run one command on the host and print its output
    analysis_host.py fetch [--campaign ID]   download facts.json, figures and the paper (small summaries only)
    analysis_host.py down  [--campaign ID]   delete everything `up` created

The campaign comes from campaign.py's local state (~/telemetry-lab-campaigns/<id>/state.json). Results are
written to s3://<archive bucket>/<campaign prefix>/analysis/. The host reaches the internet through a NAT
gateway in its own subnet, so it also works in accounts that block internet gateways for instances.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

HOME = Path(os.environ.get('TELEMETRY_LAB_CAMPAIGNS', Path.home() / 'telemetry-lab-campaigns'))
HERE = Path(__file__).parent
NAME = 'telemetry-lab-analysis'
CODE = ['provenance.py', 'measure.py', 'analyze.py', 'figs.py', 'paper.py', 'mechanisms.py']
PACKAGES = 'python3-numpy python3-scipy python3-matplotlib python3-reportlab fonts-dejavu'
BOOT = f'''#!/bin/bash
export DEBIAN_FRONTEND=noninteractive
# The network route may not be ready at first boot, and apt-get update exits 0 with a partial index.
for attempt in $(seq 1 30); do
  apt-get update -y && apt-get -o DPkg::Lock::Timeout=600 install -y curl awscli {PACKAGES} && break
  sleep 10
done
python3 -c 'import numpy, scipy, matplotlib, reportlab' || exit 1
curl --retry 5 -fsSL -o /tmp/ssm.deb https://s3.REGION.amazonaws.com/amazon-ssm-REGION/latest/debian_amd64/amazon-ssm-agent.deb
apt-get -o DPkg::Lock::Timeout=600 install -y /tmp/ssm.deb
systemctl enable --now amazon-ssm-agent
mkdir -p /data/tmp /data/code && touch /data/ready
'''


def aws(region, *args, check=True, parse=True):
    result = subprocess.run(['aws', '--region', region, *args, *(['--output', 'json'] if parse else [])], capture_output=True, text=True)
    if check and result.returncode:
        raise SystemExit(f"aws {' '.join(args[:2])} failed: {result.stderr.strip()}")
    return (json.loads(result.stdout) if result.stdout.strip() else None) if parse and result.returncode == 0 else result.stdout


def campaign(name):
    name = name or (HOME / 'latest').read_text().strip()
    state = json.loads((HOME / name / 'state.json').read_text())
    return state, HOME / name / 'analysis-host.json'


def policy(state):
    bucket = f"arn:aws:s3:::{state['bucket']}"
    return json.dumps({'Version': '2012-10-17', 'Statement': [
        {'Effect': 'Allow', 'Action': ['s3:GetObject', 's3:GetObjectVersion', 's3:ListBucket', 's3:ListBucketVersions'], 'Resource': [bucket, bucket + '/*']},
        {'Effect': 'Allow', 'Action': 's3:PutObject', 'Resource': f"{bucket}/{state['prefix']}/analysis/*"}]})


def up(args):
    state, path = campaign(args.campaign)
    region = state['region']
    made = json.loads(path.read_text()) if path.exists() else {}

    def keep(key, value):
        made[key] = value
        path.write_text(json.dumps(made, indent=1))
        return value
    tag = lambda kind: f"ResourceType={kind},Tags=[{{Key=Name,Value={NAME}}},{{Key=Campaign,Value={state['id']}}}]"  # noqa: E731
    trust = json.dumps({'Version': '2012-10-17', 'Statement': [{'Effect': 'Allow', 'Principal': {'Service': 'ec2.amazonaws.com'}, 'Action': 'sts:AssumeRole'}]})
    if 'role' not in made:
        aws(region, 'iam', 'create-role', '--role-name', NAME, '--assume-role-policy-document', trust)
        keep('role', NAME)
        aws(region, 'iam', 'attach-role-policy', '--role-name', NAME, '--policy-arn', 'arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore', parse=False)
        aws(region, 'iam', 'create-instance-profile', '--instance-profile-name', NAME)
        aws(region, 'iam', 'add-role-to-instance-profile', '--instance-profile-name', NAME, '--role-name', NAME, parse=False)
    aws(region, 'iam', 'put-role-policy', '--role-name', NAME, '--policy-name', 'archive', '--policy-document', policy(state), parse=False)
    vpc = made.get('vpc') or keep('vpc', aws(region, 'ec2', 'describe-vpcs', '--filters', 'Name=isDefault,Values=true')['Vpcs'][0]['VpcId'])
    public = aws(region, 'ec2', 'describe-subnets', '--filters', f'Name=vpc-id,Values={vpc}', 'Name=default-for-az,Values=true')['Subnets'][0]
    if 'security_group' not in made:
        keep('security_group', aws(region, 'ec2', 'create-security-group', '--group-name', NAME, '--description', 'telemetry-lab analysis host, no inbound', '--vpc-id', vpc)['GroupId'])
    if 'eip' not in made:
        keep('eip', aws(region, 'ec2', 'allocate-address', '--domain', 'vpc', '--tag-specifications', tag('elastic-ip'))['AllocationId'])
    if 'nat' not in made:
        keep('nat', aws(region, 'ec2', 'create-nat-gateway', '--subnet-id', public['SubnetId'], '--allocation-id', made['eip'], '--tag-specifications', tag('natgateway'))['NatGateway']['NatGatewayId'])
    if 'subnet' not in made:
        keep('subnet', aws(region, 'ec2', 'create-subnet', '--vpc-id', vpc, '--cidr-block', args.cidr, '--availability-zone', public['AvailabilityZone'], '--tag-specifications', tag('subnet'))['Subnet']['SubnetId'])
    if 'route_table' not in made:
        keep('route_table', aws(region, 'ec2', 'create-route-table', '--vpc-id', vpc, '--tag-specifications', tag('route-table'))['RouteTable']['RouteTableId'])
        keep('association', aws(region, 'ec2', 'associate-route-table', '--route-table-id', made['route_table'], '--subnet-id', made['subnet'])['AssociationId'])
    aws(region, 'ec2', 'wait', 'nat-gateway-available', '--nat-gateway-ids', made['nat'], parse=False)
    aws(region, 'ec2', 'create-route', '--route-table-id', made['route_table'], '--destination-cidr-block', '0.0.0.0/0', '--nat-gateway-id', made['nat'], check=False)
    if 'instance' not in made:
        image = sorted(aws(region, 'ec2', 'describe-images', '--owners', '136693071363', '--filters', 'Name=name,Values=debian-13-amd64-*', 'Name=state,Values=available')['Images'],
                       key=lambda i: i['CreationDate'])[-1]['ImageId']
        boot = path.with_name('analysis-host-boot.sh')
        boot.write_text(BOOT.replace('REGION', region))
        for attempt in range(6):  # a new instance profile takes a few seconds to become usable
            result = aws(region, 'ec2', 'run-instances', '--image-id', image, '--instance-type', args.instance_type, '--subnet-id', made['subnet'],
                         '--security-group-ids', made['security_group'], '--iam-instance-profile', f'Name={NAME}', '--metadata-options', 'HttpTokens=required',
                         '--block-device-mappings', f'DeviceName=/dev/xvda,Ebs={{VolumeSize={args.disk_gib},VolumeType=gp3,DeleteOnTermination=true}}',
                         '--user-data', f'file://{boot}', '--tag-specifications', tag('instance'), check=False)
            if result:
                keep('instance', result['Instances'][0]['InstanceId'])
                break
            time.sleep(10)
        else:
            raise SystemExit('Could not launch the analysis host')
    print(f"Waiting for {made['instance']} to install its packages")
    while 'ready' not in (run_on(state, made, 'ls /data/ready 2>/dev/null', quiet=True) or ''):
        time.sleep(15)
    print(f"Analysis host {made['instance']} is ready")


def run_on(state, made, script, quiet=False, timeout=14400):
    region = state['region']
    sent = aws(region, 'ssm', 'send-command', '--instance-ids', made['instance'], '--document-name', 'AWS-RunShellScript', '--timeout-seconds', '600',
               '--parameters', json.dumps({'commands': [script], 'executionTimeout': [str(timeout)]}), check=not quiet)
    if not sent:
        return None
    while True:
        time.sleep(5)
        result = aws(region, 'ssm', 'get-command-invocation', '--command-id', sent['Command']['CommandId'], '--instance-id', made['instance'], check=False)
        if result and result['Status'] not in ('Pending', 'InProgress', 'Delayed'):
            break
    if not quiet and result['Status'] != 'Success':
        raise SystemExit(f"Command {result['Status']}:\n{result['StandardOutputContent']}\n{result['StandardErrorContent']}")
    return result['StandardOutputContent']


def host(args):
    state, path = campaign(args.campaign)
    if not path.exists():
        raise SystemExit('No analysis host for this campaign; run `up` first')
    return state, json.loads(path.read_text()), f"s3://{state['bucket']}/{state['prefix']}"


def run(args):
    state, made, uri = host(args)
    for name in CODE:
        aws(state['region'], 's3', 'cp', str(HERE / name), f'{uri}/analysis/code/{name}', '--only-show-errors', parse=False)
    steps = [f'aws s3 sync --only-show-errors --delete {uri}/analysis/code /data/code', 'cd /data']
    if not args.skip_measure:
        steps += [f'rm -rf /data/m && python3 code/measure.py {uri} /data/m . {args.workers} > /data/measure.log 2>&1',
                  'if grep -q ERROR /data/measure.log; then grep -A6 ERROR /data/measure.log | head -40; exit 1; fi']
    steps += ['rm -rf /data/out', f"python3 code/analyze.py /data/m /data/out {state['id']}",
              f'python3 code/mechanisms.py {uri} /data/out', 'python3 code/figs.py /data/out',
              f"python3 code/paper.py /data/out /data/out/{args.paper_name}", f'aws s3 sync --only-show-errors --exclude fig.pkl /data/out {uri}/analysis/']
    print(run_on(state, made, ' && '.join(steps)))
    print(f'Results are under {uri}/analysis/; `fetch` downloads the summaries')


def execute(args):
    state, made, _ = host(args)
    print(run_on(state, made, ' '.join(args.command)))


def fetch(args):
    state, _, uri = host(args)
    target = HOME / state['id'] / 'report'
    aws(state['region'], 's3', 'sync', f'{uri}/analysis/', str(target), '--only-show-errors', '--exclude', 'code/*', parse=False)
    print(f'Summaries are in {target}')


def down(args):
    state, path = campaign(args.campaign)
    if not path.exists():
        raise SystemExit('Nothing to delete')
    made = json.loads(path.read_text())
    region = state['region']
    quiet = dict(check=False, parse=False)
    if 'instance' in made:
        aws(region, 'ec2', 'terminate-instances', '--instance-ids', made['instance'], **quiet)
        aws(region, 'ec2', 'wait', 'instance-terminated', '--instance-ids', made['instance'], **quiet)
    if 'nat' in made:
        aws(region, 'ec2', 'delete-nat-gateway', '--nat-gateway-id', made['nat'], **quiet)
        aws(region, 'ec2', 'wait', 'nat-gateway-deleted', '--nat-gateway-ids', made['nat'], **quiet)
    for key, command in (('eip', ['release-address', '--allocation-id']), ('association', ['disassociate-route-table', '--association-id']),
                         ('route_table', ['delete-route-table', '--route-table-id']), ('subnet', ['delete-subnet', '--subnet-id']),
                         ('security_group', ['delete-security-group', '--group-id'])):
        if key in made:
            aws(region, 'ec2', *command, made[key], **quiet)
    if 'role' in made:
        aws(region, 'iam', 'remove-role-from-instance-profile', '--instance-profile-name', NAME, '--role-name', NAME, **quiet)
        aws(region, 'iam', 'delete-instance-profile', '--instance-profile-name', NAME, **quiet)
        aws(region, 'iam', 'delete-role-policy', '--role-name', NAME, '--policy-name', 'archive', **quiet)
        aws(region, 'iam', 'detach-role-policy', '--role-name', NAME, '--policy-arn', 'arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore', **quiet)
        aws(region, 'iam', 'delete-role', '--role-name', NAME, **quiet)
    left = [f"{kind} {made[key]}" for key, kind, probe in (
        ('instance', 'instance', ['ec2', 'describe-instances', '--instance-ids', made.get('instance', '-'), '--filters', 'Name=instance-state-name,Values=pending,running,stopping,stopped']),
        ('subnet', 'subnet', ['ec2', 'describe-subnets', '--subnet-ids', made.get('subnet', '-')]),
        ('role', 'role', ['iam', 'get-role', '--role-name', NAME])) if key in made and (lambda r: r and (r.get('Reservations') or r.get('Subnets') or r.get('Role')))(aws(region, *probe, check=False))]
    if left:
        raise SystemExit('Still present, run `down` again: ' + ', '.join(left))
    path.unlink()
    print('Analysis host and its network and role are deleted; the archive is untouched')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command_name', required=True)
    for name, fn in (('up', up), ('run', run), ('exec', execute), ('fetch', fetch), ('down', down)):
        p = sub.add_parser(name)
        p.add_argument('--campaign')
        p.set_defaults(fn=fn)
        if name == 'up':
            p.add_argument('--instance-type', default='c7i.8xlarge')
            p.add_argument('--disk-gib', type=int, default=200)
            p.add_argument('--cidr', default='172.31.240.0/24', help='an unused block in the default VPC for the host subnet')
        if name == 'run':
            p.add_argument('--workers', type=int, default=20)
            p.add_argument('--skip-measure', action='store_true', help='reuse the per-run rows already on the host')
            p.add_argument('--paper-name', default='paper.pdf')
        if name == 'exec':
            p.add_argument('command', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    if getattr(args, 'command', None) and args.command[0] == '--':
        args.command = args.command[1:]
    args.fn(args)


if __name__ == '__main__':
    sys.exit(main())
