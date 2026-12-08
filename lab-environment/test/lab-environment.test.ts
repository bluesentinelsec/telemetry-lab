import * as fs from 'fs';
import * as path from 'path';
import * as cdk from 'aws-cdk-lib';
import { Match, Template } from 'aws-cdk-lib/assertions';
import * as os from 'os';
import { CampaignSpec, LabEnvironmentStack, readCampaign } from '../lib/lab-environment-stack';

function synth() {
  const app = new cdk.App();
  const stack = new LabEnvironmentStack(app, 'TestStack', {
    env: { account: '123456789012', region: 'us-west-2' },
  });
  return Template.fromStack(stack);
}

test('one dedicated VPC, no NAT gateway', () => {
  const template = synth();
  template.resourceCountIs('AWS::EC2::VPC', 1);
  template.resourceCountIs('AWS::EC2::NatGateway', 0);
});

test('Linux NAT egress deploys Debian in a private subnet routed through a managed NAT', () => {
  const template = Template.fromStack(new LabEnvironmentStack(new cdk.App(), 'LinuxNatTest', {
    env: { account: '123456789012', region: 'us-west-2' },
    linuxOnly: true, linuxNatEgress: true,
  }));
  template.resourceCountIs('AWS::EC2::NatGateway', 1);
  const [host] = Object.values(template.findResources('AWS::EC2::Instance'));
  const subnet = host.Properties.SubnetId.Ref;
  expect(template.toJSON().Resources[subnet].Properties.MapPublicIpOnLaunch).toBe(false);
  const attachment = Object.values(template.findResources('AWS::EC2::SubnetRouteTableAssociation'))
    .find(r => r.Properties.SubnetId.Ref === subnet);
  template.hasResourceProperties('AWS::EC2::Route', {
    DestinationCidrBlock: '0.0.0.0/0', RouteTableId: attachment?.Properties.RouteTableId,
    NatGatewayId: { Ref: Object.keys(template.findResources('AWS::EC2::NatGateway'))[0] },
  });
});

test('private Windows egress places the host behind NAT and preserves the offline constraint', () => {
  const props = { env: { account: '123456789012', region: 'us-west-2' }, windowsOnly: true,
    windowsQualificationOnly: true, windowsAmiId: 'ami-1234', natEgress: true };
  const template = Template.fromStack(new LabEnvironmentStack(new cdk.App(), 'PrivateWindows', props));
  template.resourceCountIs('AWS::EC2::NatGateway', 1);
  const [host] = Object.values(template.findResources('AWS::EC2::Instance'));
  expect(template.toJSON().Resources[host.Properties.SubnetId.Ref].Properties.MapPublicIpOnLaunch).toBe(false);
  expect(() => new LabEnvironmentStack(new cdk.App(), 'OfflineWindows', {
    ...props, windowsOfflineQualification: true, qualificationPayload: __filename,
  })).toThrow(/incompatible with NAT/);
});

test('two EC2 hosts', () => {
  const template = synth();
  template.resourceCountIs('AWS::EC2::Instance', 2);
});

test('security groups open no inbound ports', () => {
  const template = synth();
  // Each host security group is egress-only: it declares no ingress rules.
  const groups = template.findResources('AWS::EC2::SecurityGroup');
  for (const group of Object.values(groups)) {
    const ingress = group.Properties?.SecurityGroupIngress ?? [];
    expect(ingress).toHaveLength(0);
  }
});

test('both hosts get the SSM managed policy', () => {
  const json = JSON.stringify(synth().toJSON());
  const matches = json.match(/AmazonSSMManagedInstanceCore/g) ?? [];
  expect(matches.length).toBeGreaterThanOrEqual(2);
});

test('a single disposable data bucket is created and exported', () => {
  const template = synth();
  template.resourceCountIs('AWS::S3::Bucket', 1);
  // Ephemeral: emptied and removed with the stack.
  template.hasResource('AWS::S3::Bucket', {
    DeletionPolicy: 'Delete',
    UpdateReplacePolicy: 'Delete',
  });
  template.hasOutput('DataBucketName', {});
});

test('both host roles can read and write the data bucket', () => {
  const json = JSON.stringify(synth().toJSON());
  // grantReadWrite emits both Get* and Put* actions in the role policies.
  expect(json).toContain('s3:GetObject');
  expect(json).toContain('s3:PutObject');
});

test('Debian user data installs the substrate runtimes', () => {
  const json = JSON.stringify(synth().toJSON());
  // musl loader and libc++ runtime are the packages the smoke test found missing.
  for (const pkg of ['musl', 'libc++1', 'libc++abi1', 'libunwind8']) {
    expect(json).toContain(pkg);
  }
});

test('Windows user data excludes the release dir then disables Defender', () => {
  const json = JSON.stringify(synth().toJSON());
  expect(json).toContain('Add-MpPreference -ExclusionPath');
  expect(json).toContain('DisableRealtimeMonitoring');
  expect(json).toContain('Uninstall-WindowsFeature -Name Windows-Defender');
});


test('Linux-only validation omits Windows resources and retains SSM and storage', () => {
  const app = new cdk.App();
  const stack = new LabEnvironmentStack(app, 'LinuxOnly', {
    env: { account: '123456789012', region: 'us-west-2' }, linuxOnly: true,
  });
  const template = Template.fromStack(stack);
  template.resourceCountIs('AWS::EC2::Instance', 1);
  template.hasOutput('DebianInstanceId', {});
  template.hasOutput('DataBucketName', {});
  const json = JSON.stringify(template.toJSON());
  expect(json).not.toContain('WindowsInstanceId');
  expect(json).not.toContain('DisableRealtimeMonitoring');
  expect(json).toContain('AmazonSSMManagedInstanceCore');
});


test('Windows-only validation excludes the Debian host', () => {
  const app = new cdk.App();
  const stack = new LabEnvironmentStack(app, 'WindowsTest', {
    env: { account: '123456789012', region: 'us-west-2' }, windowsOnly: true,
  });
  const template = Template.fromStack(stack);
  template.resourceCountIs('AWS::EC2::Instance', 1);
  expect(JSON.stringify(template.findResources('AWS::EC2::Instance'))).toContain('install-driver93.ps1');
  template.hasOutput('WindowsInstanceId', {});
  expect(template.toJSON().Outputs.DebianInstanceId).toBeUndefined();
});


test.each([0, -1, 1.5, 21, NaN])('invalid fleet size %s is rejected', (hostPairs) => {
  expect(() => new LabEnvironmentStack(new cdk.App(), 'Invalid', {
    env: { account: '123456789012', region: 'us-west-2' }, hostPairs,
  })).toThrow('at most one Windows and one Linux');
});


test('Debian provisioning waits for complete package indexes and the first-boot dpkg lock', () => {
  const template = JSON.stringify(synth().toJSON());
  expect(template).toContain('DPkg::Lock::Timeout');
  expect(template).toContain('APT::Update::Error-Mode=any');
  expect(template.indexOf('APT::Update::Error-Mode=any')).toBeLessThan(template.indexOf('install -y curl'));
});


test('IMDS launch templates have distinct names across independent stacks', () => {
  const app = new cdk.App({ context: { '@aws-cdk/aws-ec2:uniqueImdsv2TemplateName': true } });
  const stacks = ['Collection', 'Qualification'].map(id => new LabEnvironmentStack(app, id, {
    env: { account: '123456789012', region: 'us-west-2' }, windowsOnly: true,
  }));
  const names = stacks.map(stack => {
    return Object.values(Template.fromStack(stack).findResources('AWS::EC2::LaunchTemplate'))
      .map(resource => resource.Properties.LaunchTemplateName);
  }).flat();
  expect(new Set(names).size).toBe(names.length);
});


test('CDK embeds the stream-safe profile without dropping deletion telemetry', () => {
  const xml = fs.readFileSync(path.join(__dirname, '../config/sysmon.xml'), 'utf8');
  expect(xml).toMatch(/<FileDelete onmatch="exclude">\s*<TargetFilename condition="end with">:Zone.Identifier<\/TargetFilename>\s*<\/FileDelete>/);
  expect(xml).toContain('<FileDeleteDetected onmatch="exclude"/>');
  expect(JSON.stringify(synth().toJSON())).toContain(Buffer.from(xml).toString('base64'));
});

test('parallel disposable stacks have distinct launch-template names', () => {
  const app = new cdk.App();
  const names: string[] = [];
  const stacks = ['PilotA', 'PilotB'].map(id => new LabEnvironmentStack(app, id, {
    env: { account: '123456789012', region: 'us-west-2' },
  }));
  for (const stack of stacks) {
    const resources = Template.fromStack(stack).findResources('AWS::EC2::LaunchTemplate');
    for (const resource of Object.values(resources)) names.push(resource.Properties.LaunchTemplateName);
  }
  expect(names).toHaveLength(4);
  expect(new Set(names).size).toBe(4);
});

test('replication requests cannot exceed the two-host cost limit', () => {
  expect(() => new LabEnvironmentStack(new cdk.App(), 'Fleet', {
    env: {account: '123456789012', region: 'us-west-2'}, hostPairs: 2,
  })).toThrow('at most one Windows and one Linux');
});


test('the default Windows host installs the mock console child during boot', () => {
  const hosts = Object.values(synth().findResources('AWS::EC2::Instance'));
  const windows = hosts.find(host => JSON.stringify(host.Properties.UserData).includes('install-driver93.ps1'));
  expect(windows).toBeDefined();
  const data = windows!.Properties.UserData['Fn::Base64'];
  const rendered = typeof data === 'string' ? data :
    data['Fn::Join'][1].map((part: unknown) => typeof part === 'string' ? part : 'x'.repeat(63)).join('');
  expect(rendered).toContain('install-keepass-fixture.ps1');
  expect(rendered).toContain('KeePassFixture.cs');
  expect(rendered).toContain("PrintWorkerFixture.cs' -PrintWorker");
  expect(Buffer.byteLength(rendered)).toBeLessThanOrEqual(16384);
});

test('qualification provisions its actor fixtures and TCP listener on the single Windows host', () => {
  const app = new cdk.App();
  const stack = new LabEnvironmentStack(app, 'Qualification', {
    env: {account: '123456789012', region: 'us-west-2'},
    windowsOnly: true, windowsQualificationOnly: true, uncommonPortFixture: true, keepassTargetFixture: true,
    windowsAmiId: 'ami-0123456789abcdef0',
    qualificationPayload: path.join(__dirname, '../scripts/KeePassFixture.cs'),
  });
  const template = Template.fromStack(stack);
  template.resourceCountIs('AWS::EC2::Instance', 1);
  template.hasResourceProperties('AWS::EC2::Instance', {ImageId: 'ami-0123456789abcdef0'});
  template.resourceCountIs('AWS::EC2::EIP', 0);
  template.resourceCountIs('AWS::EC2::EIPAssociation', 0);
  template.resourceCountIs('AWS::EC2::SecurityGroupIngress', 0);
  template.hasResourceProperties('AWS::EC2::VPCEndpoint', {VpcEndpointType: 'Gateway'});
  const groups = Object.values(template.findResources('AWS::EC2::SecurityGroup'));
  expect(groups.flatMap(g => g.Properties.SecurityGroupIngress ?? [])).toHaveLength(0);
  const data = JSON.stringify(template.findResources('AWS::EC2::Instance'));
  expect(data).toContain('ExcelFixture.cs');
  expect(data).toContain('run-windows-qualification.ps1');
  expect(data).toContain('install-local-address.ps1');
  expect(data).toContain('install-keepass-fixture.ps1');
  expect(data).toContain('DefaultPackFixture.cs');
  expect(data).toContain('install-driver93.ps1');
  expect(data).toContain('install-command-actors.ps1');
  expect(data).toContain('CommandActor.cs');
  expect(data).toContain('study-probes.zip');
  expect(data).toContain('install-retained-marker.ps1');
  expect(data).toContain('storage.ps1');
  expect(data).not.toContain('Set-MpPreference');
});

test('the serial study deploys one pair and hands the phases to the SYSTEM queue after first boot', () => {
  const options = {env: {account: '123456789012', region: 'us-west-2'}, windowsQualificationOnly: true,
    singleHostCampaign: true, uncommonPortFixture: true, qualificationPayload: path.join(__dirname, '../scripts/KeePassFixture.cs')};
  const stack = new LabEnvironmentStack(new cdk.App(), 'SerialStudy', options);
  const template = Template.fromStack(stack);
  template.resourceCountIs('AWS::EC2::Instance', 2);
  template.hasOutput('WindowsInstanceId', {});
  template.hasOutput('DebianInstanceId', {});
  template.hasOutput('WindowsStudyId', {Value: Match.stringLikeRegexp('^[a-f0-9]{24}$')});
  template.resourceCountIs('AWS::SSM::Parameter', 2);
  for (const os of ['linux','windows']) {
    template.hasResourceProperties('AWS::SSM::Parameter', {Name: '/telemetry-lab/measurement-host/' + os});
  }
  const data = JSON.stringify(template.findResources('AWS::EC2::Instance'));
  // EC2Launch only bootstraps: it registers the administrator task and installs the SYSTEM queue.
  expect(data).toContain('-Phase admin -RegisterOnly');
  expect(data).toContain('install-single-host-queue.ps1');
  expect(data).not.toContain('-Phase version');
  expect(data).not.toContain('always');
  for (const instance of Object.values(template.findResources('AWS::EC2::Instance'))) {
    const userData = instance.Properties.UserData['Fn::Base64'];
    const body = typeof userData === 'string' ? userData :
      userData['Fn::Join'][1].map((part: unknown) => typeof part === 'string' ? part : 'x'.repeat(63)).join('');
    expect(Buffer.byteLength(body)).toBeLessThanOrEqual(16384);
  }
  expect(() => new LabEnvironmentStack(new cdk.App(), 'LegacyFleet', {...options, windowsRuntimeIsolation: true}))
    .toThrow('at most one Windows and one Linux');
});

test('single-runtime qualification provisions one host with the selected manifest assignment', () => {
  const options = {
    env: {account: '123456789012', region: 'us-west-2'},
    windowsOnly: true, windowsQualificationOnly: true, windowsQualificationRuntime: 'go-cgo',
    qualificationPayload: path.join(__dirname, '../scripts/KeePassFixture.cs'),
  };
  const stack = new LabEnvironmentStack(new cdk.App(), 'SingleWindowsBuild', options);
  const template = Template.fromStack(stack);
  template.resourceCountIs('AWS::EC2::Instance', 1);
  const [host] = Object.values(template.findResources('AWS::EC2::Instance'));
  expect(JSON.stringify(host.Properties.UserData)).toContain(" -Runtime 'go-cgo'");
  expect(() => new LabEnvironmentStack(new cdk.App(), 'UnknownBuild', {
    ...options, windowsQualificationRuntime: 'unknown',
  })).toThrow('must identify an existing Windows build');
  expect(() => new LabEnvironmentStack(new cdk.App(), 'ConflictingAssignments', {
    ...options, windowsRuntimeIsolation: true,
  })).toThrow('at most one Windows and one Linux');
});

test('the marker-only OS comparison stages its payload without the Server 2025 driver fixture', () => {
  const stack = new LabEnvironmentStack(new cdk.App(), 'MarkerComparison', {
    env: {account: '123456789012', region: 'us-west-2'},
    windowsOnly: true, windowsQualificationOnly: true, windowsMarkerDiagnostic: true,
    qualificationPayload: path.join(__dirname, '../scripts/KeePassFixture.cs'),
  });
  const data = JSON.stringify(Template.fromStack(stack).findResources('AWS::EC2::Instance'));
  expect(data).toContain('run-windows-qualification.ps1');
  expect(data).not.toContain('install-driver93.ps1');
});

test('only the dedicated version query inherits the EC2Launch SYSTEM account', () => {
  const stack = new LabEnvironmentStack(new cdk.App(), 'VersionQuery', {
    env: {account: '123456789012', region: 'us-west-2'},
    windowsOnly: true, windowsQualificationOnly: true, windowsSystemVersionQuery: true,
    qualificationPayload: path.join(__dirname, '../scripts/KeePassFixture.cs'),
  });
  const template = Template.fromStack(stack);
  template.resourceCountIs('AWS::EC2::Instance', 1);
  const [host] = Object.values(template.findResources('AWS::EC2::Instance'));
  const parts: unknown[] = host.Properties.UserData['Fn::Base64']['Fn::Join'][1];
  const rendered = parts.map(part => typeof part === 'string' ? part : 'test-bucket').join('');
  expect(Buffer.byteLength(rendered)).toBeLessThanOrEqual(16384);
  const [task] = JSON.parse(rendered).tasks;
  expect(task.task).toBe('executeScript');
  expect(task.inputs).toHaveLength(2);
  const [setup, query] = task.inputs;
  expect(setup.runAs).toBe('admin');
  expect(setup.content).toContain('install-driver93.ps1');
  expect(setup.content).not.toContain('-SystemVersionQuery');
  expect(query.runAs).toBe('localSystem');
  expect(query.content.split('\n')).toHaveLength(1);
  expect(query.content).toMatch(/run-windows-qualification\.ps1'.* -SystemVersionQuery$/);
  expect(JSON.stringify(synth().toJSON())).not.toContain('localSystem');
});

test('the version-query host requires a qualification payload', () => {
  expect(() => new LabEnvironmentStack(new cdk.App(), 'MissingVersionQueryInput', {
    windowsOnly: true, windowsQualificationOnly: true, windowsSystemVersionQuery: true,
  })).toThrow('requires a Windows qualification payload');
});

test('offline qualification has an isolated subnet and only project S3 object paths', () => {
  const stack = new LabEnvironmentStack(new cdk.App(), 'RecoveryPilot', {
    env: {account: '123456789012', region: 'us-west-2'},
    windowsOnly: true, windowsQualificationOnly: true, windowsOfflineQualification: true,
    qualificationPayload: path.join(__dirname, '../scripts/KeePassFixture.cs'),
  });
  const template = Template.fromStack(stack);
  for (const kind of ['InternetGateway', 'NatGateway', 'EgressOnlyInternetGateway', 'Route'])
    template.resourceCountIs('AWS::EC2::' + kind, 0);
  template.resourceCountIs('AWS::EC2::Instance', 1);
  template.resourceCountIs('AWS::EC2::VPCEndpoint', 1);
  const [ep] = Object.values(template.findResources('AWS::EC2::VPCEndpoint'));
  expect(ep.Properties.VpcEndpointType).toBe('Gateway');
  const statements = ep.Properties.PolicyDocument.Statement;
  expect(statements).toHaveLength(2);
  expect(statements[0].Action).toBe('s3:GetObject');
  expect(statements[0].Resource).toHaveLength(2);
  expect(JSON.stringify(statements[1].Resource)).toContain('native-qualification/*');
});

test('additional private study hosts can reuse a CDK lab network', () => {
  const env = { account: '123456789012', region: 'us-west-2' };
  const stack = new LabEnvironmentStack(new cdk.App(), 'StudyHosts', {
    env, linuxOnly: true, natEgress: true, networkStack: 'StudyNetwork',
    debianAmiId: 'ami-0123456789abcdef0',
  });
  const template = Template.fromStack(stack);
  template.resourceCountIs('AWS::EC2::Instance', 1);
  for (const type of ['VPC', 'InternetGateway', 'NatGateway', 'VPCEndpoint', 'SecurityGroupIngress']) {
    template.resourceCountIs('AWS::EC2::' + type, 0);
  }
  expect(() => new LabEnvironmentStack(new cdk.App(), 'InvalidStudy', {
    env, networkStack: 'StudyNetwork',
  })).toThrow('networkStack requires private NAT egress');
});

describe('hands-off campaign', () => {
  const spec: CampaignSpec = {
    id: '20261205T120000Z-abc12345', bucket: 'telemetry-lab-archive-123456789012-us-west-2',
    prefix: 'campaigns/20261205T120000Z-abc12345', region: 'us-west-2', repetitions: 200, seed: 20261205,
    stop_when_done: true,
    linux: {key: 'campaigns/20261205T120000Z-abc12345/inputs/linux.tar.gz', sha256: 'a'.repeat(64)},
    windows: {key: 'campaigns/20261205T120000Z-abc12345/inputs/windows.zip', sha256: 'b'.repeat(64)},
  };
  const options = {env: {account: '123456789012', region: 'us-west-2'}, windowsQualificationOnly: true,
    singleHostCampaign: true, uncommonPortFixture: true, natEgress: true,
    qualificationPayload: path.join(__dirname, '../scripts/KeePassFixture.cs'), campaign: spec};
  // Campaign hosts launch from one template per OS, which carries the user data.
  const userData = (template: Template, name: string) => {
    const [shared] = Object.entries(template.findResources('AWS::EC2::LaunchTemplate'))
      .filter(([id]) => id.startsWith(name.replace('Host', 'CampaignTemplate'))).map(([, r]) => r);
    return JSON.stringify(shared.Properties.LaunchTemplateData.UserData);
  };

  // The EC2Launch script list inside the Windows user data.
  const windowsInputs = (template: Template) => {
    const encoded = JSON.parse(userData(template, 'WindowsHost'))['Fn::Base64'];
    return JSON.parse(typeof encoded === 'string' ? encoded :
      encoded['Fn::Join'][1].map((part: unknown) => typeof part === 'string' ? part : 'token').join('')).tasks[0].inputs;
  };

  test('both hosts queue the whole matrix without an operator and archive under the campaign prefix', () => {
    const template = Template.fromStack(new LabEnvironmentStack(new cdk.App(), 'Campaign', options));
    const linux = userData(template, 'DebianHost');
    expect(linux).toContain('telemetry-lab-campaign.service');
    expect(linux).toContain('systemctl start --no-block telemetry-lab-campaign.service');
    expect(linux).toContain('/etc/telemetry-lab/campaign.json');
    // A campaign measures its frozen bundle, never whatever release is latest at boot.
    expect(linux).not.toContain('releases/latest');
    const windows = userData(template, 'WindowsHost');
    expect(windows).toContain(`Bucket = '${spec.bucket}'`);
    expect(windows).toContain('CampaignKit = @{Bucket = ');
    // One first-boot script; the SYSTEM queue task, not EC2Launch, carries the study across reboots.
    const inputs = windowsInputs(template);
    expect(inputs).toHaveLength(1);
    // Each host archives under the folder named in its own instance tag (windows for a single host).
    expect(inputs[0].content).toContain(`KeyPrefix = "${spec.prefix}/$($h.path)/composites/"`);
    expect(inputs[0].content).toContain(`HeartbeatKey = "${spec.prefix}/$($h.path)/heartbeat.json"`);
    const tagged = Object.values(template.findResources('AWS::EC2::Instance')).map(
      (r: any) => JSON.parse(r.Properties.Tags.find((t: any) => t.Key === 'TelemetryLabHostSpec').Value));
    expect(tagged.map(h => h.path).sort()).toEqual(['linux', 'windows']);
    expect(tagged.map(h => h.repetitions)).toEqual([200, 200]);
    // A one-host pool gives each instance its own role; IAM rejects the JSON value as a role tag.
    for (const role of Object.values(template.findResources('AWS::IAM::Role'))) {
      expect((role.Properties.Tags ?? []).map((t: any) => t.Key)).not.toContain('TelemetryLabHostSpec');
    }
    expect(inputs[0]).toMatchObject({frequency: 'once', runAs: 'admin'});
    expect(inputs[0].content.indexOf('-RegisterOnly')).toBeLessThan(inputs[0].content.indexOf('install-single-host-queue.ps1'));
    template.hasOutput('CampaignId', {Value: spec.id});
    const policies = JSON.stringify(template.findResources('AWS::IAM::Policy'));
    expect(policies).toContain(`:s3:::${spec.bucket}/${spec.prefix}/*`);
    for (const instance of Object.values(template.findResources('AWS::EC2::Instance'))) {
      expect(instance.Properties.BlockDeviceMappings[0].Ebs.VolumeSize).toBe(300);
    }
    for (const shared of Object.values(template.findResources('AWS::EC2::LaunchTemplate'))) {
      const data = shared.Properties.LaunchTemplateData.UserData['Fn::Base64'];
      const body = typeof data === 'string' ? data :
        data['Fn::Join'][1].map((part: unknown) => typeof part === 'string' ? part : 'x'.repeat(63)).join('');
      expect(Buffer.byteLength(body)).toBeLessThanOrEqual(16384);
    }
  });

  test('a host pool deploys identical hosts that each own a share of the repetitions', () => {
    const host = (os: string, index: number, repetitions: number) => ({
      id: `${os}-00${index}`, path: `${os}/hosts/00${index}`, index, repetitions, seed: 1000 + index});
    const pooled = {...spec, hosts: {
      linux: [host('linux', 0, 67), host('linux', 1, 67), host('linux', 2, 66)],
      windows: [host('windows', 0, 100), host('windows', 1, 100)]}};
    const template = Template.fromStack(new LabEnvironmentStack(new cdk.App(), 'Pool', {...options, campaign: pooled}));
    const instances = template.findResources('AWS::EC2::Instance');
    const named = (prefix: string) => Object.entries(instances).filter(([id]) => id.startsWith(prefix)).map(([, r]) => r);
    expect(named('DebianHost')).toHaveLength(3);
    expect(named('WindowsHost')).toHaveLength(2);
    // One role, profile and security group per OS, and still one campaign reservation per OS.
    template.resourceCountIs('AWS::IAM::Role', 2 + Object.keys(template.findResources('AWS::IAM::Role'))
      .filter(id => !/PoolRole/.test(id)).length);
    template.resourceCountIs('AWS::IAM::InstanceProfile', 2);
    template.resourceCountIs('AWS::EC2::SecurityGroup', 2);
    template.resourceCountIs('AWS::SSM::Parameter', 2);
    // The hosts of an OS share one launch template: user data and metadata options are
    // identical, and each host reads its share from its own instance tag.
    template.resourceCountIs('AWS::EC2::LaunchTemplate', 2);
    for (const data of Object.values(template.findResources('AWS::EC2::LaunchTemplate'))) {
      expect(data.Properties.LaunchTemplateData.MetadataOptions).toEqual({HttpTokens: 'required', InstanceMetadataTags: 'enabled'});
    }
    const share = (r: any) => JSON.parse(r.Properties.Tags.find((t: any) => t.Key === 'TelemetryLabHostSpec').Value);
    expect(named('DebianHost').map(share)).toEqual(pooled.hosts.linux);
    expect(named('WindowsHost').map(share)).toEqual(pooled.hosts.windows);
    for (const instance of Object.values(instances)) {
      expect(instance.Properties.UserData).toBeUndefined();
      expect(Object.keys(instance.Properties.LaunchTemplate)).toEqual(['LaunchTemplateId', 'Version']);
    }
    const linux = userData(template, 'DebianHost');
    expect(linux).toContain('meta-data/tags/instance/TelemetryLabHostSpec -o /etc/telemetry-lab/host.json');
    const windows = userData(template, 'WindowsHost');
    expect(windows).toContain('meta-data/tags/instance/TelemetryLabHostSpec');
    expect(windowsInputs(template)[0].content).toContain('Host = @{Id = [string]$h.id; Path = [string]$h.path; Index = [int]$h.index; Repetitions = [int]$h.repetitions; Seed = [long]$h.seed}');
    // The stack must fit CloudFormation's limits at the full pool size (1 MB, 500 resources).
    const many = (os: string, n: number) => Array.from({length: n}, (_, i) => ({
      id: `${os}-${String(i).padStart(3, '0')}`, path: `${os}/hosts/${String(i).padStart(3, '0')}`, index: i, repetitions: 1, seed: i}));
    const full = Template.fromStack(new LabEnvironmentStack(new cdk.App(), 'Full', {...options,
      campaign: {...spec, hosts: {linux: many('linux', 100), windows: many('windows', 100)}}})).toJSON();
    expect(Object.keys(full.Resources).length).toBeLessThan(400);
    expect(Buffer.byteLength(JSON.stringify(full))).toBeLessThan(600_000);
    // Hosts differ only in their share: same image, type, subnet and volume.
    for (const group of [named('DebianHost'), named('WindowsHost')]) {
      const shape = (r: any) => JSON.stringify([r.Properties.ImageId, r.Properties.InstanceType, r.Properties.SubnetId,
        r.Properties.BlockDeviceMappings, r.Properties.IamInstanceProfile, r.Properties.SecurityGroupIds]);
      expect(new Set(group.map(shape)).size).toBe(1);
    }
    expect(Object.keys(template.toJSON().Outputs)).not.toContain('DebianInstanceId');
    const tags = named('DebianHost').map((r: any) => r.Properties.Tags.find((t: any) => t.Key === 'TelemetryLabHost').Value);
    expect(tags.sort()).toEqual(['linux-000', 'linux-001', 'linux-002']);
  });

  test('a host pool must cover the campaign repetitions exactly', () => {
    const host = (index: number, repetitions: number) => ({
      id: `linux-00${index}`, path: `linux/hosts/00${index}`, index, repetitions, seed: 1});
    const file = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'pool-')), 'campaign.json');
    const single = [{id: 'windows', path: 'windows', index: 0, repetitions: 200, seed: 1}];
    fs.writeFileSync(file, JSON.stringify({...spec, hosts: {linux: [host(0, 100), host(1, 99)], windows: single}}));
    expect(() => readCampaign(file)).toThrow(/share exactly 200/);
    fs.writeFileSync(file, JSON.stringify({...spec, hosts: {linux: [host(0, 100), {...host(1, 100), path: 'linux'}], windows: single}}));
    expect(() => readCampaign(file)).toThrow(/malformed/);
    fs.writeFileSync(file, JSON.stringify({...spec, hosts: {linux: [host(0, 100), host(1, 100)], windows: single}}));
    expect(readCampaign(file).hosts?.linux).toHaveLength(2);
  });

  test('the campaign requires the paired single-host study and a well-formed description', () => {
    expect(() => new LabEnvironmentStack(new cdk.App(), 'NoSerial', {...options, singleHostCampaign: false}))
      .toThrow('single-host Windows campaign');
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'campaign-'));
    const write = (value: object) => {
      const file = path.join(dir, 'campaign.json');
      fs.writeFileSync(file, JSON.stringify(value));
      return file;
    };
    expect(readCampaign(write(spec)).id).toBe(spec.id);
    expect(() => readCampaign(write({...spec, prefix: 'elsewhere'}))).toThrow('campaigns/<id>');
    expect(() => readCampaign(write({...spec, repetitions: 0}))).toThrow('positive integer');
    expect(() => readCampaign(write({...spec, linux: {key: 'other/linux.tar.gz', sha256: 'a'.repeat(64)}}))).toThrow('linux bundle');
  });
});
