import * as cdk from 'aws-cdk-lib';
import { Construct } from 'constructs';
import * as ec2 from 'aws-cdk-lib/aws-ec2';
import * as iam from 'aws-cdk-lib/aws-iam';
import * as s3 from 'aws-cdk-lib/aws-s3';
import * as ssm from 'aws-cdk-lib/aws-ssm';
import * as assets from 'aws-cdk-lib/aws-s3-assets';
import * as fs from 'fs';
import * as os from 'os';
import { createHash } from 'crypto';
import * as path from 'path';
import { gzipSync } from 'zlib';

/**
 * The host-local self-inventory scripts, embedded (base64) into user data at synth
 * so the authored files under scripts/ stay the single source of truth. Each runs
 * as the last provisioning step on its host and writes inventory.json (versions +
 * SHA-256 + paths) to a deterministic location for tap to discover.
 */
const INVENTORY_LINUX_B64 = Buffer.from(
  fs.readFileSync(path.join(__dirname, '../scripts/inventory-linux.sh')),
).toString('base64');
const INVENTORY_WINDOWS_B64 = Buffer.from(
  fs.readFileSync(path.join(__dirname, '../scripts/inventory-windows.ps1')),
).toString('base64');

const SYSMON_CONFIG_B64 = fs.readFileSync(
  path.join(__dirname, '../config/sysmon.xml'),
).toString('base64');

/**
 * The constant substrate base image Dockerfile, embedded (base64) at synth. The
 * Debian host builds it once at boot so container detonation of ttp_composites
 * runs every substrate in one identical image (the Option A confound control).
 */
const SUBSTRATE_DOCKERFILE_B64 = Buffer.from(
  fs.readFileSync(path.join(__dirname, '../docker/substrate-base.Dockerfile')),
).toString('base64');

/**
 * Owner account for the official Debian AMIs. Debian publishes AMIs under this
 * AWS account; filtering by owner (rather than a hardcoded AMI ID) is what keeps
 * the app portable across regions and accounts.
 */
// Staged together on a single-host Windows study: the controller, the SYSTEM queue and watchdog
// that drive it across reboots, and the first-boot installer that registers them.
export const SINGLE_HOST_SCRIPTS = ['run-single-host-study.ps1', 'single-host-queue.ps1', 'single-host-watch.ps1',
  'install-single-host-queue.ps1'];

const DEBIAN_AMI_OWNER = '136693071363';

// Every host of a campaign pool launches from one template per OS, so the stack stays small
// however many hosts it has. A host learns its own share of the campaign (see CampaignHost)
// from this instance tag, which the instance metadata service serves at boot.
const HOST_TAG = 'TelemetryLabHostSpec';
const IMDS = 'http://169.254.169.254/latest';

/**
 * SSM public parameter that always resolves to the latest Windows Server 2025
 * (English, Full/Desktop) base AMI in the deploying region. Resolved at deploy
 * time by CloudFormation, so it is region-correct for whoever deploys.
 */
const WINDOWS_2025_SSM_PARAM =
  '/aws/service/ami-windows-latest/Windows_Server-2025-English-Full-Base';

/**
 * A hands-off campaign, written by scripts/campaign.py. Both hosts read it at boot and
 * run their queues to completion without an operator: Debian runs primitives then
 * composites under systemd; Windows runs the five composite profiles (single-host
 * controller) then primitives. Evidence is written to `bucket` under `prefix`, a
 * permanent archive that outlives this disposable stack.
 */
/**
 * One measurement host of a campaign pool. Every host of an OS is identical (image, instance
 * type, subnet, release bundle) and runs complete repetitions of every case, build and mode in
 * its own randomized order, so host differences are balanced across builds. A repetition is
 * identified by (host, local repetition number); the campaign index maps both to a global number.
 */
export interface CampaignHost {
  /** Recorded on every measurement, for example linux-03. */
  readonly id: string;
  /** Evidence folder under the campaign prefix: linux, or linux/hosts/03 in a pool. */
  readonly path: string;
  readonly index: number;
  readonly repetitions: number;
  readonly seed: number;
}

export interface CampaignSpec {
  readonly id: string;
  readonly bucket: string;
  readonly prefix: string;
  readonly region: string;
  readonly repetitions: number;
  readonly seed: number;
  readonly stop_when_done: boolean;
  readonly linux: { readonly key: string; readonly sha256: string };
  readonly windows: { readonly key: string; readonly sha256: string };
  /** Host pool written by campaign.py; absent for the original one-host-per-OS campaign. */
  readonly hosts?: { readonly linux: CampaignHost[]; readonly windows: CampaignHost[] };
}

/** The hosts of one OS: the pool from the campaign description, or the original single host. */
export function campaignHosts(spec: CampaignSpec, os: 'linux' | 'windows'): CampaignHost[] {
  return spec.hosts?.[os] ?? [{ id: os, path: os, index: 0, repetitions: spec.repetitions, seed: spec.seed }];
}

export function readCampaign(file: string): CampaignSpec {
  const spec = JSON.parse(fs.readFileSync(file, 'utf8')) as CampaignSpec;
  if (!/^[A-Za-z0-9-]{8,64}$/.test(spec.id ?? '')) throw new Error('Campaign id must be 8-64 letters, digits or hyphens');
  if (!/^[a-z0-9][a-z0-9.-]{1,61}[a-z0-9]$/.test(spec.bucket ?? '')) throw new Error('Campaign archive bucket name is invalid');
  if (spec.prefix !== `campaigns/${spec.id}`) throw new Error('Campaign prefix must be campaigns/<id>');
  if (!Number.isInteger(spec.repetitions) || spec.repetitions < 1) throw new Error('Campaign repetitions must be a positive integer');
  if (!Number.isInteger(spec.seed)) throw new Error('Campaign seed must be an integer');
  for (const os of ['linux', 'windows'] as const) {
    const bundle = spec[os];
    if (!bundle || !bundle.key?.startsWith(spec.prefix + '/inputs/') || !/^[a-f0-9]{64}$/.test(bundle.sha256 ?? '')) {
      throw new Error(`Campaign ${os} bundle must live under ${spec.prefix}/inputs/ with a SHA-256`);
    }
  }
  if (spec.hosts) {
    for (const os of ['linux', 'windows'] as const) {
      const pool = spec.hosts[os];
      if (!Array.isArray(pool) || pool.length < 1 || pool.length > 200) throw new Error(`Campaign ${os} pool must have 1-200 hosts`);
      pool.forEach((host, index) => {
        const path = pool.length === 1 ? os : `${os}/hosts/${String(index).padStart(3, '0')}`;
        if (host.index !== index || host.path !== path || !/^[a-z0-9-]{1,32}$/.test(host.id ?? '') ||
            !Number.isInteger(host.repetitions) || host.repetitions < 1 || !Number.isInteger(host.seed)) {
          throw new Error(`Campaign ${os} host ${index} is malformed`);
        }
      });
      if (new Set(pool.map(h => h.id)).size !== pool.length) throw new Error(`Campaign ${os} host ids must be unique`);
      if (pool.reduce((sum, h) => sum + h.repetitions, 0) !== spec.repetitions) {
        throw new Error(`Campaign ${os} hosts must share exactly ${spec.repetitions} repetitions`);
      }
    }
  }
  return spec;
}

export interface LabEnvironmentStackProps extends cdk.StackProps {
  /** EC2 instance type for both hosts. Default: c7i.xlarge (4 vCPU / 8 GiB). */
  readonly instanceType?: string;
  /** Independent host pairs in one disposable VPC (default 1, maximum 20). */
  readonly hostPairs?: number;
  /** Skip the Windows host when validating Linux-only changes. */
  readonly linuxOnly?: boolean;
  /** Provide a private Debian subnet with outbound-only IPv4 through one NAT gateway. */
  readonly linuxNatEgress?: boolean;
  /** Place study hosts in private subnets with one outbound NAT gateway. */
  readonly natEgress?: boolean;
  /** Existing CDK lab whose private NAT subnets can be shared by additional campaign hosts. */
  readonly networkStack?: string;
  /** Skip Debian when qualifying Windows-only changes. */
  readonly windowsOnly?: boolean;
  /** Run the campaign payload sequentially on the Windows member of one lab pair. */
  readonly singleHostCampaign?: boolean;
  readonly windowsMarkerDiagnostic?: boolean;
  readonly windowsQualificationOnly?: boolean;
  readonly windowsOfflineQualification?: boolean;
  readonly windowsRuntimeIsolation?: boolean;
  /** Assign a single existing manifest runtime to a qualification host. */
  readonly windowsQualificationRuntime?: string;
  readonly windowsSystemVersionQuery?: boolean;
  readonly uncommonPortFixture?: boolean;
  readonly qualificationPayload?: string;
  readonly keepassTargetFixture?: boolean;
  /** Root volume size in GiB for both hosts. Default: 150. */
  readonly diskGiB?: number;
  /** Optional frozen Debian AMI for replication studies. */
  readonly debianAmiId?: string;
  /** Regional Windows AMI for repeating a qualified driver and OS combination. */
  readonly windowsAmiId?: string;
  readonly availabilityZones?: string[];
  /** Hands-off campaign (see CampaignSpec); requires the single-host Windows campaign. */
  readonly campaign?: CampaignSpec;
}

/**
 * Disposable lab: one Debian 13 host and one Windows Server 2025 host, both
 * x86_64, in a dedicated minimal VPC. Designed to be deployed and torn down
 * frequently, and to be portable to any account/region with no code edits.
 *
 * Access is via AWS Systems Manager (Session Manager / RunCommand): both hosts
 * carry the SSM core permissions, and Debian installs the SSM agent at boot, so
 * there are no inbound ports and no SSH keys.
 *
 * Both hosts are provisioned experiment-ready at boot via user data, so a fresh
 * deploy only needs the release bundle fetched and run:
 *   - Debian installs the substrate runtimes the primitives dynamically link
 *     (musl loader, libc++), tmon's runtime deps, and the AWS CLI.
 *   - Windows excludes the release directory from Defender, disables (and, where
 *     the Server feature allows, removes) Defender to keep it from perturbing
 *     ETW or contending for resources, and installs the AWS CLI.
 * A disposable, in-stack S3 bucket carries release bundles in and raw/processed
 * data out; both host roles can read/write it. It is destroyed with the stack,
 * so pull processed outputs down before teardown.
 */
export class LabEnvironmentStack extends cdk.Stack {
  constructor(scope: Construct, id: string, props: LabEnvironmentStackProps = {}) {
    super(scope, id, props);
    // IMDSv2 templates are added during synthesis; use CDK's stack-unique names.
    this.node.setContext('@aws-cdk/aws-ec2:uniqueImdsv2TemplateName', true);

    if (props.campaign && (!props.singleHostCampaign || props.linuxOnly || props.windowsOnly)) {
      throw new Error('A campaign runs on one Debian host and the single-host Windows campaign');
    }
    if (props.keepassTargetFixture && !props.windowsQualificationOnly) throw new Error('keepassTargetFixture requires windowsQualificationOnly');
    if (props.windowsMarkerDiagnostic && !(props.windowsQualificationOnly && props.qualificationPayload)) {
      throw new Error('windowsMarkerDiagnostic requires a Windows qualification payload');
    }
    if (props.windowsQualificationOnly && !props.windowsOnly && !props.singleHostCampaign) throw new Error('windowsQualificationOnly requires windowsOnly');
    if (props.linuxOnly && props.windowsOnly) throw new Error('linuxOnly and windowsOnly are mutually exclusive');
    if (props.windowsSystemVersionQuery && !(props.windowsQualificationOnly && props.qualificationPayload)) {
      throw new Error('windowsSystemVersionQuery requires a Windows qualification payload');
    }
    if (props.windowsOfflineQualification && !(props.windowsQualificationOnly && props.qualificationPayload)) {
      throw new Error('windowsOfflineQualification requires a Windows qualification payload');
    }
    if (props.linuxNatEgress && !props.linuxOnly) throw new Error('linuxNatEgress requires linuxOnly');
    const useNat = props.natEgress || props.linuxNatEgress;
    if (useNat && props.windowsOfflineQualification) throw new Error('Offline qualification is incompatible with NAT egress');
    const defaultSubnet = props.windowsOfflineQualification ? ec2.SubnetType.PRIVATE_ISOLATED : ec2.SubnetType.PUBLIC;
    const hostSubnet = useNat ? ec2.SubnetType.PRIVATE_WITH_EGRESS : defaultSubnet;
    const isolatedRuntimes = ['msvcrt', 'ucrt', 'libstdcxx', 'libcxx', 'go-static', 'go-cgo', 'rust-msvc-dynamic', 'rust-gnu'];
    if (props.windowsRuntimeIsolation || (props.hostPairs ?? 1) !== 1) {
      throw new Error('The lab supports at most one Windows and one Linux measurement host');
    }
    if (props.singleHostCampaign && (!props.windowsQualificationOnly || !props.qualificationPayload || !props.uncommonPortFixture || props.linuxOnly ||
        props.windowsQualificationRuntime || props.windowsSystemVersionQuery)) {
      throw new Error('The single-host campaign requires its qualification payload and owns all runtime assignments');
    }
    const assignedRuntime = props.windowsQualificationRuntime;
    if (assignedRuntime !== undefined) {
      if (!isolatedRuntimes.includes(assignedRuntime)) {
        throw new Error('windowsQualificationRuntime must identify an existing Windows build');
      }
      if (props.windowsRuntimeIsolation || !props.windowsOnly || !props.windowsQualificationOnly ||
          !props.qualificationPayload || (props.hostPairs ?? 1) !== 1) {
        throw new Error('windowsQualificationRuntime requires one Windows qualification host and a payload');
      }
    }
    const campaign = props.campaign;
    const instanceType = props.instanceType ?? 'c7i.xlarge';
    // A campaign keeps one block of disposable Windows program stages and every Linux
    // attempt until it is archived; 300 GiB leaves ample room for 200 repetitions.
    const diskGiB = props.diskGiB ?? (campaign ? 300 : 150);

    cdk.Tags.of(this).add('Project', 'telemetry-lab');
    cdk.Tags.of(this).add('Component', 'lab-environment');
    cdk.Tags.of(this).add('ManagedBy', 'cdk');

    // Disposable data bucket: release bundles in (releases/), raw + processed
    // telemetry out (raw/<os>/, tap-results/). Ephemeral by design -- it is
    // emptied and destroyed with the stack, matching the throwaway lab, so
    // pull any processed outputs down before `cdk destroy`.
    const dataBucket = new s3.Bucket(this, 'LabData', {
      encryption: s3.BucketEncryption.S3_MANAGED,
      blockPublicAccess: s3.BlockPublicAccess.BLOCK_ALL,
      enforceSSL: true,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
      autoDeleteObjects: true,
    });

    // Default VPC uses public subnets and a direct internet gateway.
    // Public subnets give each host a direct, free egress path to the internet
    // and S3; a NAT gateway would add ~$32/mo for no benefit here. The VPC is
    // created and destroyed with the stack, so `cdk destroy` leaves nothing
    // behind, and it never depends on the account's default VPC existing.
    if (props.networkStack && !useNat) throw new Error('networkStack requires private NAT egress');
    const vpc = props.networkStack
      ? ec2.Vpc.fromLookup(this, 'StudyNetwork', { vpcName: props.networkStack + '/LabVpc', tags: { Project: 'telemetry-lab' } })
      : new ec2.Vpc(this, 'LabVpc', {
      ...(props.availabilityZones ? { availabilityZones: props.availabilityZones } : { maxAzs: 2 }),
      natGateways: useNat ? 1 : 0,
      subnetConfiguration: [
        { name: props.windowsOfflineQualification ? 'offline' : 'public', subnetType: defaultSubnet, cidrMask: 24 },
        ...(useNat ? [{ name: props.linuxNatEgress ? 'debian' : 'study', subnetType: hostSubnet, cidrMask: 24 }] : []),
      ],
    });

    // Egress-only posture is enforced by the security group, not the subnet: all
    // outbound allowed, zero inbound rules. Each host gets its own security
    // group with no rules referencing the other, so the two instances cannot
    // reach each other. A public IP without any inbound rule is not reachable.
    const egressOnlySecurityGroup = (constructId: string, name: string) =>
      new ec2.SecurityGroup(this, constructId, {
        vpc,
        description: `Lab host (${name}): egress only, no inbound`,
        allowAllOutbound: true,
      });

    const rootVolume = () =>
      ec2.BlockDeviceVolume.ebs(diskGiB, {
        volumeType: ec2.EbsDeviceVolumeType.GP3,
        deleteOnTermination: true,
        encrypted: true,
      });

    // Windows Server ships the SSM agent; the official Debian AMI does not, so
    // install it at boot from the region's SSM agent bucket (egress is provided
    // by the public subnet). The region is concrete here because the AMI lookup
    // below requires an explicit env, so the URL interpolation is safe.
    const debianCommands: string[] = [];
    debianCommands.push(
      'set -eux',
      'export DEBIAN_FRONTEND=noninteractive',
      // First-boot package updates can hold dpkg while user data installs tools.
      `echo 'DPkg::Lock::Timeout "600";' > /etc/apt/apt.conf.d/99-telemetry-lab-lock`,
      // A NAT gateway can report ready before its first connections succeed. apt-get
      // ordinarily exits successfully for an empty or partially fetched index.
      'for attempt in $(seq 1 12); do ' +
        'apt-get -o APT::Update::Error-Mode=any update -y && break; ' +
        '[ "$attempt" -lt 12 ] || exit 1; sleep 10; done',
      'apt-get -o DPkg::Lock::Timeout=600 install -y curl',
      `curl --retry 5 --retry-all-errors --retry-max-time 180 -fsSL -o /tmp/amazon-ssm-agent.deb "https://s3.${this.region}.amazonaws.com/amazon-ssm-${this.region}/latest/debian_amd64/amazon-ssm-agent.deb"`,
      // apt waits for the package lock that a boot-time dpkg run may hold; a bare `dpkg -i` does not.
      'apt-get -o DPkg::Lock::Timeout=600 install -y /tmp/amazon-ssm-agent.deb',
      'systemctl enable --now amazon-ssm-agent',
      // Provision the substrate runtimes the primitives dynamically link, so
      // every config runs on a fresh host with no manual setup: `musl` supplies
      // the musl loader (linux-c-musl); `libc++1 libc++abi1 libunwind8` supply
      // the LLVM C++ runtime (linux-cpp-libcxx). libelf1/zlib1g/libzstd1 are
      // tmon's dynamic deps. awscli + tar/gzip/xz stage bundles and move data.
      'apt-get -o DPkg::Lock::Timeout=600 install -y --no-install-recommends ' +
        'musl libc++1 libc++abi1 libunwind8 ' +
        'libelf1 zlib1g libzstd1 ' +
        'awscli tar gzip xz-utils ca-certificates',
      // --- Detection tooling under test: Falco (latest stable) ---
      // Falco is the Linux runtime detector under test. We deliberately consume
      // the LATEST stable release rather than pinning a version, so the lab does
      // not break when the apt repo prunes old versions. Reproducibility is
      // established after the fact by scripts/capture-provenance.sh, which records
      // the exact installed version + binary/rule hashes per deploy.
      // `gnupg` is required to dearmor the repo key and is absent on the minimal
      // Debian AMI. The modern eBPF driver needs no kernel module (kernel BTF).
      'apt-get -o DPkg::Lock::Timeout=600 install -y gnupg',
      'curl --retry 5 --retry-all-errors --retry-max-time 180 -fsSL https://falco.org/repo/falcosecurity-packages.asc -o /tmp/falco-key.asc',
      // --batch --yes: a host launched from a baked image already has the keyring.
      'gpg --batch --yes --dearmor -o /usr/share/keyrings/falco-archive-keyring.gpg /tmp/falco-key.asc',
      'echo "deb [signed-by=/usr/share/keyrings/falco-archive-keyring.gpg] ' +
        'https://download.falco.org/packages/deb stable main" ' +
        '> /etc/apt/sources.list.d/falcosecurity.list',
      'apt-get update -y',
      'FALCO_FRONTEND=noninteractive FALCO_DRIVER_CHOICE=modern_ebpf ' +
        'apt-get -o DPkg::Lock::Timeout=600 install -y falco',
      // Pull the incubating + sandbox rule feeds too (same corpus as the PoC);
      // non-fatal so a feed hiccup never blocks the deploy.
      'falcoctl index update falcosecurity || true',
      'falcoctl artifact install falco-incubating-rules:latest || true',
      'falcoctl artifact install falco-sandbox-rules:latest || true',
      // falcoctl only downloads the rule files to /etc/falco; it does NOT add
      // them to falco.yaml's rules_files, so without this they never load. Wire
      // both feeds in after the default set so the incubating (e.g. IMDS) and
      // sandbox (e.g. Mkdir binary dirs) rules the ttp_composite selection
      // depends on actually take effect. Idempotent: only inserts if absent.
      'grep -q falco-incubating_rules.yaml /etc/falco/falco.yaml || ' +
        'sed -i "/- .etc.falco.falco_rules.yaml$/a\\  - /etc/falco/falco-incubating_rules.yaml\\n  - /etc/falco/falco-sandbox_rules.yaml" /etc/falco/falco.yaml',
      // Machine-readable alerts so the composite fire-matrix can attribute which
      // rule fired per detonation (rule name is only in the JSON output, not the
      // default text format). Experiment-ready without a manual post-deploy edit.
      'sed -i "s/^json_output: false/json_output: true/" /etc/falco/falco.yaml',
      'systemctl enable falco-modern-bpf.service',
      'systemctl restart falco-modern-bpf.service',
      // --- Lab payload: telemetry-lab release bundle (latest) ---
      // The project's own release (tmon, tap, ttp-primitives, substrate manifests),
      // fetched at its latest tag and extracted under /opt/lab so a fresh host is
      // experiment-ready. The tarball is kept for hashing; inventory.sh derives the
      // version from the extracted directory name and records path + SHA-256.
      // A campaign stages its own frozen bundle instead of the latest published release.
      'mkdir -p /opt/lab',
      ...(campaign ? [] : [
        'curl --retry 5 --retry-all-errors --retry-max-time 180 -fsSL https://api.github.com/repos/bluesentinelsec/telemetry-lab/releases/latest -o /opt/lab/release.json',
        'TL_URL=$(grep browser_download_url /opt/lab/release.json | grep linux.tar.gz | cut -d\'"\' -f4)',
        'curl --retry 5 --retry-all-errors --retry-max-time 180 -fsSL -o /opt/lab/telemetry-lab.tar.gz "$TL_URL"',
        'tar -xzf /opt/lab/telemetry-lab.tar.gz -C /opt/lab',
      ]),
      // --- Container detonation runtime: Docker + constant substrate base image ---
      // ttp_composites detonate in a container (Falco's native deployment). The
      // daemon is standard/rootful (representative; rootless slirp4netns would
      // perturb the network syscall path we measure). The base image is debian:13
      // + all substrate runtimes, held constant across the matrix so it is a fixed
      // offset, not a per-substrate variable. Falco's container plugin (installed
      // above) enriches events with container context so container-scoped rules
      // fire. inventory records the Docker version + base-image digest.
      'apt-get -o DPkg::Lock::Timeout=600 install -y docker.io',
      'systemctl enable --now docker',
      'mkdir -p /opt/lab/base-image',
      `echo ${SUBSTRATE_DOCKERFILE_B64} | base64 -d > /opt/lab/base-image/Dockerfile`,
      'docker build -t lab-substrate:13 /opt/lab/base-image || true',
      // --- Provenance: self-inventory (LAST step, after everything is installed) ---
      // Decode the authored scripts/inventory-linux.sh (embedded at synth) and run it;
      // it writes /opt/lab/inventory.json with versions + SHA-256 + paths. tap reads
      // this file co-located with telemetry data to stamp analysis output.
      `echo ${INVENTORY_LINUX_B64} | base64 -d > /opt/lab/inventory-self.sh`,
      'bash /opt/lab/inventory-self.sh || true',
    );

    if (props.uncommonPortFixture && !props.windowsQualificationOnly) {
      throw new Error('uncommonPortFixture requires a Windows qualification host per isolated trial');
    }

    if (props.qualificationPayload && !props.windowsQualificationOnly) {
      throw new Error('qualificationPayload requires one Windows qualification host');
    }
    const studyProbes = props.linuxOnly ? undefined : new assets.Asset(this, 'WindowsStudyProbes', {
      path: path.join(__dirname, '../scripts/storage-probe'),
    });
    // The single-host study: its controller plus the SYSTEM queue, watchdog and their installer.
    let serialRunner: assets.Asset | undefined;
    if (props.singleHostCampaign) {
      const runnerDir = fs.mkdtempSync(path.join(os.tmpdir(), 'telemetry-lab-runner-'));
      for (const name of SINGLE_HOST_SCRIPTS) {
        fs.copyFileSync(path.join(__dirname, '../scripts', name), path.join(runnerDir, name));
      }
      serialRunner = new assets.Asset(this, 'SingleHostRunner', {path: runnerDir});
    }
    const qualificationPayload = props.qualificationPayload
      ? new assets.Asset(this, 'NativeQualificationInput', {path: props.qualificationPayload})
      : undefined;
    // Host-side queue scripts and the archive the campaign writes to.
    // One kit per campaign: the queue scripts, the Windows inventory script and the
    // campaign description, so each host's user data only downloads and starts it.
    let campaignKit: assets.Asset | undefined;
    if (campaign) {
      const kitDir = fs.mkdtempSync(path.join(os.tmpdir(), 'telemetry-lab-campaign-'));
      const source = path.join(__dirname, '../scripts/campaign');
      for (const name of fs.readdirSync(source).filter(n => !n.startsWith('.') && n !== '__pycache__' && !n.endsWith('.pyc'))) {
        fs.copyFileSync(path.join(source, name), path.join(kitDir, name));
      }
      fs.copyFileSync(path.join(__dirname, '../scripts/inventory-windows.ps1'), path.join(kitDir, 'inventory-windows.ps1'));
      fs.writeFileSync(path.join(kitDir, 'campaign.json'), JSON.stringify(campaign, null, 2) + '\n');
      campaignKit = new assets.Asset(this, 'CampaignKit', {path: kitDir});
    }
    const archive = campaign ? s3.Bucket.fromBucketName(this, 'CampaignArchive', campaign.bucket) : undefined;
    if (campaign && campaignKit) {
      // Install and start the queue as the last provisioning step. The queue waits for
      // cloud-init to finish, and systemd starts it again at every later boot.
      const kit = '/usr/local/lib/telemetry-lab-campaign';
      debianCommands.push(
        `mkdir -p /etc/telemetry-lab ${kit}`,
        // This host's share of the campaign (see CampaignHost); the queue reads it at every start.
        `for attempt in $(seq 1 30); do TOKEN=$(curl -sf -X PUT -H 'X-aws-ec2-metadata-token-ttl-seconds: 60' ${IMDS}/api/token) && ` +
          `curl -sf -H "X-aws-ec2-metadata-token: $TOKEN" ${IMDS}/meta-data/tags/instance/${HOST_TAG} -o /etc/telemetry-lab/host.json && break; ` +
          '[ "$attempt" -lt 30 ] || exit 1; sleep 2; done',
        `python3 -c 'import json; json.load(open("/etc/telemetry-lab/host.json"))["repetitions"]'`,
        `aws s3 cp --region ${this.region} s3://${campaignKit.s3BucketName}/${campaignKit.s3ObjectKey} /tmp/campaign-kit.zip --only-show-errors`,
        `python3 -m zipfile -e /tmp/campaign-kit.zip ${kit}`,
        `install -m 0644 ${kit}/campaign.json /etc/telemetry-lab/campaign.json`,
        `chmod 0755 ${kit}/linux-host.sh`,
        `install -m 0644 ${kit}/telemetry-lab-campaign.service /etc/systemd/system/telemetry-lab-campaign.service`,
        'systemctl daemon-reload',
        'systemctl enable telemetry-lab-campaign.service',
        'systemctl start --no-block telemetry-lab-campaign.service',
      );
    }

    // Shared private subnets already have NAT access to S3. The owning stack owns its routes.
    if (qualificationPayload && !props.networkStack) {
      const endpoint = vpc.addGatewayEndpoint('QualificationS3', {service: ec2.GatewayVpcEndpointAwsService.S3});
      if (props.windowsOfflineQualification && studyProbes) {
        endpoint.addToPolicy(new iam.PolicyStatement({
          principals: [new iam.AnyPrincipal()], actions: ['s3:GetObject'],
          resources: [qualificationPayload, studyProbes].map(asset => asset.bucket.arnForObjects(asset.s3ObjectKey)),
        }));
        endpoint.addToPolicy(new iam.PolicyStatement({
          principals: [new iam.AnyPrincipal()], actions: ['s3:PutObject', 's3:AbortMultipartUpload'],
          resources: [dataBucket.arnForObjects('native-qualification/*')],
        }));
      }
    }

    const reserveHost = (os: string) => new ssm.StringParameter(this, os + 'HostReservation', {
      parameterName: '/telemetry-lab/measurement-host/' + os,
      stringValue: this.stackId,
      description: 'CloudFormation stack owning this regional telemetry-lab measurement host',
    });
    const hosts: ec2.Instance[] = [];
    // A pool shares one role, instance profile and security group per OS: its hosts are
    // identical by design, and the stack stays far below CloudFormation's resource limit.
    const pool = (os: 'linux' | 'windows') => campaign ? campaignHosts(campaign, os) : [{ id: os, path: os, index: 0, repetitions: 0, seed: 0 }];
    const sharedProfile = (os: string, count: number) => count > 1 ? new iam.InstanceProfile(this, os + 'PoolProfile', {
      role: new iam.Role(this, os + 'PoolRole', { assumedBy: new iam.ServicePrincipal('ec2.amazonaws.com') }),
    }) : undefined;
    const suffix = (host: CampaignHost, count: number) => count > 1 ? String(host.index).padStart(3, '0') : '';
    // Campaign hosts take their user data and metadata options from one launch template per OS.
    const sharedTemplate = (os: string, userData: ec2.UserData) => new ec2.CfnLaunchTemplate(this, os + 'CampaignTemplate', {
      launchTemplateData: {
        userData: cdk.Fn.base64(userData.render()),
        metadataOptions: { httpTokens: 'required', instanceMetadataTags: 'enabled' },
      },
    });
    const launchFrom = (instance: ec2.Instance, template: ec2.CfnLaunchTemplate, host: CampaignHost) => {
      const resource = instance.node.defaultChild as ec2.CfnInstance;
      resource.addPropertyDeletionOverride('UserData');
      resource.addPropertyOverride('LaunchTemplate', {
        LaunchTemplateId: template.ref, Version: template.attrLatestVersionNumber,
      });
      // On the instance resource only: a one-host pool gives the instance its own role, and IAM
      // rejects the JSON punctuation of this value as a role tag.
      cdk.Tags.of(resource).add(HOST_TAG, JSON.stringify(host));
    };
    if (!props.windowsOnly) {
      const linuxPool = pool('linux');
      const profile = sharedProfile('Debian', linuxPool.length);
      const securityGroup = egressOnlySecurityGroup('DebianSecurityGroup', 'debian-13');
      const reservation = reserveHost('linux');
      const machineImage = props.debianAmiId ? ec2.MachineImage.genericLinux({ [this.region]: props.debianAmiId }) : ec2.MachineImage.lookup({
        name: 'debian-13-amd64-*',
        owners: [DEBIAN_AMI_OWNER],
        filters: {
          architecture: ['x86_64'],
          'root-device-type': ['ebs'],
          'virtualization-type': ['hvm'],
          state: ['available'],
        },
      });
      const userData = ec2.UserData.forLinux();
      userData.addCommands(...debianCommands);
      const template = campaign ? sharedTemplate('Debian', userData) : undefined;
      for (const host of linuxPool) {
        const debian = new ec2.Instance(this, 'DebianHost' + suffix(host, linuxPool.length), {
          vpc,
          vpcSubnets: { subnetType: hostSubnet, availabilityZones: [vpc.availabilityZones[0]] },
          instanceType: new ec2.InstanceType(instanceType),
          machineImage,
          securityGroup,
          blockDevices: [{ deviceName: '/dev/xvda', volume: rootVolume() }],
          userData,
          requireImdsv2: !template,
          ...(profile ? { instanceProfile: profile } : {}),
        });
        if (template) launchFrom(debian, template, host);
        if (useNat) debian.node.addDependency(vpc.selectSubnets({ subnetType: hostSubnet }).internetConnectivityEstablished);
        cdk.Tags.of(debian).add('Name', 'lab-debian-13' + (linuxPool.length > 1 ? '-' + suffix(host, linuxPool.length) : ''));
        cdk.Tags.of(debian).add('TelemetryLabHost', host.id);
        debian.node.addDependency(reservation);
        hosts.push(debian);
        if (linuxPool.length === 1) new cdk.CfnOutput(this, 'DebianInstanceId', { value: debian.instanceId });
      }
    }
    if (!props.linuxOnly) {
      // Windows provisioning, in order:
      //   1. Create the release dir C:\lab and exclude it from Defender FIRST, so
      //      nothing downloaded into it is scanned/quarantined even in the window
      //      before Defender is disabled.
      //   2. Disable Defender broadly -- this is a detection-centric telemetry
      //      study, so Defender is a confound (it can delay/quarantine primitives
      //      and perturb ETW). Then remove the Server feature entirely so MsMpEng
      //      does not run at all (no scan noise, no resource contention); a
      //      feature removal needs a reboot, taken as the last step. Set-MpPreference
      //      may be reverted if Tamper Protection is on, so the removal is the
      //      durable path; both are attempted and verified post-deploy.
      //   3. Install the AWS CLI for moving bundles/data to and from S3.
      const windowsCommands: string[] = [];
      let systemVersionQuery: string | undefined;
      const stageScript = (relativePath: string) => {
        const name = path.basename(relativePath);
        const content = gzipSync(fs.readFileSync(path.join(__dirname, '../scripts', relativePath))).toString('base64');
        windowsCommands.push(
          `$compressed = [IO.MemoryStream]::new([Convert]::FromBase64String('${content}'))`,
          '$decoder = [IO.Compression.GZipStream]::new($compressed, [IO.Compression.CompressionMode]::Decompress)',
          `$destination = [IO.File]::Create('C:\\lab\\${name}')`,
          'try { $decoder.CopyTo($destination) } finally { $destination.Dispose(); $decoder.Dispose(); $compressed.Dispose() }',
        );
      };
      windowsCommands.push('New-Item -ItemType Directory -Force -Path C:\\lab | Out-Null');
      if (studyProbes) {
        windowsCommands.push(
          '$deadline = (Get-Date).AddMinutes(4)',
          `do { try { Read-S3Object -BucketName '${studyProbes.s3BucketName}' -Key '${studyProbes.s3ObjectKey}' -File C:\\lab\\study-probes.zip -Region '${this.region}' -ErrorAction Stop | Out-Null; break } catch { if ((Get-Date) -ge $deadline) { throw }; Start-Sleep 5 } } while ($true)`,
          'Expand-Archive C:\\lab\\study-probes.zip C:\\lab\\study-probes -Force',
          "& 'C:\\lab\\study-probes\\storage.ps1' -Action Install",
          "& 'C:\\lab\\study-probes\\install-retained-marker.ps1'",
        );
      }
      stageScript('native-fixtures/command-actors/CommandActor.cs');
      stageScript('native-fixtures/command-actors/install-command-actors.ps1');
      windowsCommands.push("& 'C:\\lab\\install-command-actors.ps1'");
      // The marker-only OS comparison does not exercise the Server 2025 Beep driver.
      if (!props.windowsMarkerDiagnostic) {
        stageScript('native-fixtures/install-driver93.ps1');
        windowsCommands.push("& 'C:\\lab\\install-driver93.ps1'");
      }
      if (!props.windowsQualificationOnly || props.keepassTargetFixture || qualificationPayload) {
        stageScript('KeePassFixture.cs');
        stageScript('install-keepass-fixture.ps1');
        windowsCommands.push(
          "& 'C:\\lab\\install-keepass-fixture.ps1' -SourceFile 'C:\\lab\\KeePassFixture.cs'",
          "& 'C:\\lab\\install-keepass-fixture.ps1' -SourceFile 'C:\\lab\\study-probes\\PrintWorkerFixture.cs' -PrintWorker",
        );
      }
      if (props.windowsQualificationOnly) {
        stageScript('excel-network/install.ps1');
        stageScript('native-fixtures/DefaultPackFixture.cs');
        windowsCommands.push("& 'C:\\lab\\install.ps1' -Actor defaultpack -SourceFile 'C:\\lab\\DefaultPackFixture.cs'");
        if (props.uncommonPortFixture) {
          stageScript('native-fixtures/install-local-address.ps1');
          stageScript('excel-network/ExcelFixture.cs');
          windowsCommands.push(
            "& 'C:\\lab\\install-local-address.ps1'",
            "& 'C:\\lab\\install.ps1' -Actor excel -SourceFile 'C:\\lab\\ExcelFixture.cs'",
          );
        }
        if (qualificationPayload) {
          if (serialRunner) {
            const studyId = createHash('sha256').update(qualificationPayload.assetHash + serialRunner.assetHash).digest('hex').slice(0, 24);
            new cdk.CfnOutput(this, 'WindowsStudyId', {value: studyId});
            // EC2Launch runs this once, as the administrator: stage the study scripts, register the
            // administrator task, then hand the host to the SYSTEM queue and watchdog tasks. Nothing
            // runs from EC2Launch after the first boot, so its reboot handling cannot skip a phase.
            const dir = 'C:\\Program Files\\TelemetryLabStudy';
            // A host launched from a baked image (campaign.py bake) already has the fixtures
            // above. Skip them only when the image was baked from exactly these commands;
            // anything else provisions as a stock image does.
            const fixtures = windowsCommands.splice(0);
            const provisioned = createHash('sha256').update(fixtures.join('\n')).digest('hex').slice(0, 24);
            windowsCommands.push(
              `if ((Get-Content C:\\lab\\provisioned.txt -ErrorAction SilentlyContinue) -ne '${provisioned}') {`,
              ...fixtures,
              `Set-Content C:\\lab\\provisioned.txt '${provisioned}'`,
              '}',
            );
            // A campaign writes composite evidence straight into its permanent archive.
            const resultsBucket = campaign ? campaign.bucket : dataBucket.bucketName;
            // $h is this host's share of the campaign, read from its instance tag below.
            const keyPrefix = campaign ? `${campaign.prefix}/$($h.path)/composites/` : '';
            const heartbeatKey = campaign ? `${campaign.prefix}/$($h.path)/heartbeat.json` : `studies/${studyId}/campaign/heartbeat.json`;
            const kit = campaign && campaignKit
              ? '; Host = @{Id = [string]$h.id; Path = [string]$h.path; Index = [int]$h.index; Repetitions = [int]$h.repetitions; Seed = [long]$h.seed}' +
                `; CampaignKit = @{Bucket = '${campaignKit.s3BucketName}'; Key = '${campaignKit.s3ObjectKey}'}` : '';
            if (campaign) {
              windowsCommands.push(
                '$deadline = (Get-Date).AddMinutes(2)',
                `do { try { $t = Invoke-RestMethod -Method Put -Uri '${IMDS}/api/token' -Headers @{'X-aws-ec2-metadata-token-ttl-seconds'='60'}; ` +
                  `$h = Invoke-RestMethod -Uri '${IMDS}/meta-data/tags/instance/${HOST_TAG}' -Headers @{'X-aws-ec2-metadata-token'=$t}; break } ` +
                  'catch { if ((Get-Date) -ge $deadline) { throw }; Start-Sleep 2 } } while ($true)',
                "if ($h -is [string]) { $h = $h | ConvertFrom-Json }",
                "if (!$h.path -or [int]$h.repetitions -lt 1) { throw 'This host has no campaign share' }",
              );
            }
            windowsCommands.push(
              `New-Item -Force -ItemType Directory '${dir}' | Out-Null`,
              '$deadline = (Get-Date).AddMinutes(4)',
              `do { try { Read-S3Object -BucketName '${serialRunner.s3BucketName}' -Key '${serialRunner.s3ObjectKey}' -Region '${this.region}' -File '${dir}\\runner.zip' -ErrorAction Stop | Out-Null; break } catch { if ((Get-Date) -ge $deadline) { throw }; Start-Sleep 5 } } while ($true)`,
              `Expand-Archive -Force '${dir}\\runner.zip' '${dir}'`,
              `$studyArgs = @{StudyId = '${studyId}'; AssetBucket = '${qualificationPayload.s3BucketName}'; AssetKey = '${qualificationPayload.s3ObjectKey}'; ` +
                `Bucket = '${resultsBucket}'; Region = '${this.region}'; KeyPrefix = "${keyPrefix}"}`,
              `($studyArgs + @{HeartbeatKey = "${heartbeatKey}"${kit}}) | ConvertTo-Json | Set-Content '${dir}\\queue.json' -Encoding UTF8`,
              `& '${dir}\\run-single-host-study.ps1' @studyArgs -Phase admin -RegisterOnly`,
              `& '${dir}\\install-single-host-queue.ps1'`,
            );
          } else {
            const runtime = assignedRuntime;
            const runtimeArgument = runtime ? ` -Runtime '${runtime}'` : '';
            stageScript('run-windows-qualification.ps1');
            const qualify = `& 'C:\\lab\\run-windows-qualification.ps1' -AssetBucket '${qualificationPayload.s3BucketName}' -AssetKey '${qualificationPayload.s3ObjectKey}' -OutputBucket '${dataBucket.bucketName}' -Region '${this.region}'${runtimeArgument}`;
            if (props.windowsSystemVersionQuery) {
              systemVersionQuery = qualify + ' -SystemVersionQuery';
            } else {
              windowsCommands.push(qualify);
            }
          }
        }
      } else {
        windowsCommands.push(
        'New-Item -ItemType Directory -Force -Path C:\\lab | Out-Null',
        "try { Add-MpPreference -ExclusionPath 'C:\\lab' -ErrorAction Stop } catch {}",
        'try {',
        '  Set-MpPreference -DisableRealtimeMonitoring $true -ErrorAction Stop',
        '  Set-MpPreference -DisableBehaviorMonitoring $true',
        '  Set-MpPreference -DisableIOAVProtection $true',
        '  Set-MpPreference -DisableScriptScanning $true',
        '  Set-MpPreference -DisableArchiveScanning $true',
        '  Set-MpPreference -MAPSReporting Disabled -SubmitSamplesConsent NeverSend',
        '  Set-MpPreference -PUAProtection Disabled',
        '} catch {}',
        "try { New-Item -Path 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\System' -Force | Out-Null; " +
          "Set-ItemProperty 'HKLM:\\SOFTWARE\\Policies\\Microsoft\\Windows\\System' -Name 'SmartScreenEnabled' -Value 'Off' } catch {}",
        '$msi = "$env:TEMP\\AWSCLIV2.msi"',
        "Invoke-WebRequest -Uri 'https://awscli.amazonaws.com/AWSCLIV2.msi' -OutFile $msi -UseBasicParsing",
        'Start-Process msiexec.exe -ArgumentList "/i `"$msi`" /qn" -Wait',
        // --- Detection tooling under test: Sysmon + Hayabusa (latest) ---
        // Installed BEFORE the Defender feature removal below, because that step may
        // reboot and end the user-data script. Both are consumed at their LATEST
        // release (not pinned); scripts/capture-provenance.ps1 records the exact
        // versions + hashes per deploy. Everything lands under C:\lab, which was
        // excluded from Defender first, so nothing is scanned/quarantined.
        'New-Item -ItemType Directory -Force -Path C:\\lab\\sysmon | Out-Null',
        'New-Item -ItemType Directory -Force -Path C:\\lab\\hayabusa | Out-Null',
        // Sysmon uses the shared collection profile. Zone.Identifier deletion is
        // logged by Event 26 without archiving, avoiding the observed stream
        // deletion interference; the other configured classes remain unfiltered. A missing alert still requires collection and
        // behavior validation before it can be interpreted.
        "Invoke-WebRequest -Uri 'https://download.sysinternals.com/files/Sysmon.zip' -OutFile C:\\lab\\Sysmon.zip -UseBasicParsing",
        'Expand-Archive -Path C:\\lab\\Sysmon.zip -DestinationPath C:\\lab\\sysmon -Force',
        `$cfgB64 = '${SYSMON_CONFIG_B64}'`,
        "[IO.File]::WriteAllText('C:\\lab\\sysmon\\config.xml', [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($cfgB64)))",
        '& C:\\lab\\sysmon\\Sysmon64.exe -accepteula -i C:\\lab\\sysmon\\config.xml',
        // Hayabusa (Sigma evaluator): latest win-x64 release asset resolved via the
        // GitHub API, extracted to C:\lab\hayabusa; the release bundles its Sigma
        // ruleset under rules\. Normalize the versioned exe name to hayabusa.exe.
        "$hdr = @{ 'User-Agent' = 'telemetry-lab' }",
        "$rel = Invoke-RestMethod -Uri 'https://api.github.com/repos/Yamato-Security/hayabusa/releases/latest' -Headers $hdr",
        "$asset = $rel.assets | Where-Object { $_.name -like '*-win-x64.zip' -and $_.name -notlike '*live-response*' } | Select-Object -First 1",
        "Invoke-WebRequest -Uri $asset.browser_download_url -OutFile C:\\lab\\hayabusa.zip -UseBasicParsing",
        'Expand-Archive -Path C:\\lab\\hayabusa.zip -DestinationPath C:\\lab\\hayabusa -Force',
        "$hb = Get-ChildItem -Path C:\\lab\\hayabusa -Recurse -Filter 'hayabusa*-win-x64.exe' | Select-Object -First 1",
        "if ($hb) { Copy-Item $hb.FullName C:\\lab\\hayabusa\\hayabusa.exe -Force }",
        // --- Lab payload: telemetry-lab release bundle (latest) ---
        // The project's own release (tmon, tap, ttp-primitives, substrate manifests),
        // fetched at its latest tag and extracted under C:\lab\telemetry-lab so a fresh
        // host is experiment-ready. The zip is kept for hashing; inventory.ps1 derives
        // the version from the extracted directory name and records path + SHA-256.
        "$tl = Invoke-RestMethod -Uri 'https://api.github.com/repos/bluesentinelsec/telemetry-lab/releases/latest' -Headers $hdr",
        "$tla = $tl.assets | Where-Object { $_.name -like '*windows.zip' } | Select-Object -First 1",
        "Invoke-WebRequest -Uri $tla.browser_download_url -OutFile C:\\lab\\telemetry-lab.zip -UseBasicParsing",
        'Expand-Archive -Path C:\\lab\\telemetry-lab.zip -DestinationPath C:\\lab\\telemetry-lab -Force',
        // --- Provenance: self-inventory (LAST step before the reboot, everything installed) ---
        // Decode the authored scripts/inventory-windows.ps1 (embedded at synth) and run
        // it; it writes C:\lab\inventory.json with versions + SHA-256 + paths. tap reads
        // this file co-located with telemetry data to stamp analysis output.
        `$invB64 = '${INVENTORY_WINDOWS_B64}'`,
        "[IO.File]::WriteAllText('C:\\lab\\inventory-self.ps1', [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String($invB64)))",
        'powershell -ExecutionPolicy Bypass -File C:\\lab\\inventory-self.ps1',
        // Remove Defender entirely; reboot only if the feature removal asks for it.
        '$rm = $null',
        'try { $rm = Uninstall-WindowsFeature -Name Windows-Defender -ErrorAction Stop } catch {}',
        "if ($rm -and $rm.RestartNeeded -eq 'Yes') { Restart-Computer -Force }",
      );

      }

      // Windows Server 2025, x86_64 -- matches the windows-2025 CI runner, so the
      // UCRT/MSVCRT runtimes and ETW behavior match. AMI resolved via SSM public
      // parameter at deploy time, so it is region-correct and always current.
      const windowsPool = pool('windows');
      const profile = sharedProfile('Windows', windowsPool.length);
      const securityGroup = egressOnlySecurityGroup('WindowsSecurityGroup', 'windows-2025');
      const reservation = reserveHost('windows');
      const machineImage = props.windowsAmiId
        ? ec2.MachineImage.genericWindows({ [this.region]: props.windowsAmiId })
        : ec2.MachineImage.fromSsmParameter(WINDOWS_2025_SSM_PARAM, { os: ec2.OperatingSystemType.WINDOWS });
      const defaultUserData = ec2.UserData.forWindows();
      defaultUserData.addCommands(...windowsCommands);
      // EC2Launch supplies the account at boot. Only the dedicated version-query runner inherits SYSTEM.
      const windowsUserData = systemVersionQuery || serialRunner ? ec2.UserData.custom(JSON.stringify({
        version: '1.1', tasks: [{task: 'executeScript', inputs: [
          {frequency: 'once', type: 'powershell', runAs: 'admin', content: windowsCommands.join('\n')},
          ...(systemVersionQuery ? [{frequency: 'once', type: 'powershell', runAs: 'localSystem', content: systemVersionQuery}] : []),
        ]}],
      })) : defaultUserData;
      const template = campaign ? sharedTemplate('Windows', windowsUserData) : undefined;
      for (const host of windowsPool) {
        const windows = new ec2.Instance(this, 'WindowsHost' + suffix(host, windowsPool.length), {
          vpc,
          vpcSubnets: { subnetType: hostSubnet, availabilityZones: [vpc.availabilityZones[0]] },
          instanceType: new ec2.InstanceType(instanceType),
          machineImage,
          securityGroup,
          blockDevices: [{ deviceName: '/dev/sda1', volume: rootVolume() }],
          userData: windowsUserData,
          userDataCausesReplacement: props.windowsQualificationOnly && !props.singleHostCampaign,
          requireImdsv2: !template,
          ...(profile ? { instanceProfile: profile } : {}),
        });
        if (template) launchFrom(windows, template, host);
        if (useNat) windows.node.addDependency(vpc.selectSubnets({ subnetType: hostSubnet }).internetConnectivityEstablished);
        cdk.Tags.of(windows).add('Name', 'lab-windows-2025' + (windowsPool.length > 1 ? '-' + suffix(host, windowsPool.length) : ''));
        cdk.Tags.of(windows).add('TelemetryLabHost', host.id);
        windows.node.addDependency(reservation);
        hosts.push(windows);
        if (windowsPool.length === 1) new cdk.CfnOutput(this, 'WindowsInstanceId', { value: windows.instanceId });
      }
      const windowsRole = hosts[hosts.length - 1].role;
      if (studyProbes) studyProbes.grantRead(windowsRole);
      if (qualificationPayload) qualificationPayload.grantRead(windowsRole);
      if (serialRunner) serialRunner.grantRead(windowsRole);
    }

    // Grant both hosts the SSM core permissions so Session Manager / RunCommand
    // work explicitly, rather than relying on the account's Default Host
    // Management Configuration being enabled. The ec2.Instance construct creates
    // each host's role, exposed as `.role`.
    for (const role of new Set(hosts.map(host => host.role))) {
      role.addManagedPolicy(
        iam.ManagedPolicy.fromAwsManagedPolicyName('AmazonSSMManagedInstanceCore'),
      );
      // Both hosts move release bundles and telemetry through the data bucket.
      dataBucket.grantReadWrite(role);
      // Campaign hosts read their frozen inputs and write evidence only under the campaign prefix.
      if (archive && campaign) archive.grantReadWrite(role, `${campaign.prefix}/*`);
      if (campaignKit) campaignKit.grantRead(role);
    }

    new cdk.CfnOutput(this, 'Region', { value: this.region });
    new cdk.CfnOutput(this, 'DataBucketName', { value: dataBucket.bucketName });
    if (campaign) {
      new cdk.CfnOutput(this, 'CampaignId', { value: campaign.id });
      new cdk.CfnOutput(this, 'CampaignArchiveUri', { value: `s3://${campaign.bucket}/${campaign.prefix}/` });
    }
  }
}
