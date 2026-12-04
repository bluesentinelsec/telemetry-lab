import * as fs from 'fs';
import * as path from 'path';
import * as cdk from 'aws-cdk-lib';
import { Template } from 'aws-cdk-lib/assertions';
import { LabEnvironmentStack } from '../lib/lab-environment-stack';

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


test('fleet scaling preserves first pair outputs and isolates every host', () => {
  const app = new cdk.App();
  const stack = new LabEnvironmentStack(app, 'Fleet', {
    env: { account: '123456789012', region: 'us-west-2' }, hostPairs: 3,
  });
  const template = Template.fromStack(stack);
  template.resourceCountIs('AWS::EC2::Instance', 6);
  template.resourceCountIs('AWS::EC2::VPC', 1);
  template.hasOutput('DebianInstanceId', {});
  template.hasOutput('WindowsInstanceId03', {});
  for (const group of Object.values(template.findResources('AWS::EC2::SecurityGroup'))) {
    expect(group.Properties?.SecurityGroupIngress ?? []).toHaveLength(0);
  }
});

test.each([0, -1, 1.5, 21, NaN])('invalid fleet size %s is rejected', (hostPairs) => {
  expect(() => new LabEnvironmentStack(new cdk.App(), 'Invalid', {
    env: { account: '123456789012', region: 'us-west-2' }, hostPairs,
  })).toThrow('hostPairs must be an integer');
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

test('replication fleet shares infrastructure and isolates every host', () => {
  const app = new cdk.App();
  const stack = new LabEnvironmentStack(app, 'Replication', {
    env: { account: '123456789012', region: 'us-west-2' }, hostPairs: 10,
  });
  const template = Template.fromStack(stack);
  template.resourceCountIs('AWS::EC2::VPC', 1);
  template.resourceCountIs('AWS::S3::Bucket', 1);
  template.resourceCountIs('AWS::EC2::Instance', 20);
  template.resourceCountIs('AWS::EC2::SecurityGroup', 20);
  const names = Object.values(template.findResources('AWS::EC2::LaunchTemplate')).map(r => r.Properties.LaunchTemplateName);
  expect(new Set(names).size).toBe(20);
  template.hasOutput('WindowsInstanceIdPair10', {});
  template.hasOutput('DebianInstanceIdPair10', {});
});


test('twenty Linux replication hosts use the frozen AMI and omit Windows', () => {
  const app = new cdk.App();
  const stack = new LabEnvironmentStack(app, 'LinuxTwenty', {
    env: { account: '123456789012', region: 'us-west-2' }, hostPairs: 20,
    linuxOnly: true, debianAmiId: 'ami-0123456789abcdef0', availabilityZones: ['us-west-2b','us-west-2c'],
  });
  const template = Template.fromStack(stack);
  template.resourceCountIs('AWS::EC2::Instance', 20);
  template.resourceCountIs('AWS::EC2::VPC', 1);
  for (const r of Object.values(template.findResources('AWS::EC2::Instance'))) {
    expect(r.Properties.ImageId).toBe('ami-0123456789abcdef0');
  }
  const subnets = Object.values(template.findResources('AWS::EC2::Instance')).map(r => JSON.stringify(r.Properties.SubnetId));
  expect(new Set(subnets).size).toBe(2);
  expect(subnets.filter(s => s === subnets[0])).toHaveLength(10);
  template.hasOutput('DebianInstanceIdPair20', {});
  expect(JSON.stringify(template.toJSON())).not.toContain('WindowsInstanceId');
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

test('runtime isolation assigns each manifest to one fresh qualification instance', () => {
  const stack = new LabEnvironmentStack(new cdk.App(), 'IsolatedWindows', {
    env: {account: '123456789012', region: 'us-west-2'},
    windowsOnly: true, windowsQualificationOnly: true, windowsRuntimeIsolation: true,
    windowsAmiId: 'ami-0123456789abcdef0',
    qualificationPayload: path.join(__dirname, '../scripts/KeePassFixture.cs'),
  });
  const hosts = Object.values(Template.fromStack(stack).findResources('AWS::EC2::Instance'));
  const assignments = hosts.map(host => JSON.stringify(host.Properties.UserData).match(/ -Runtime '([^']+)'/)?.[1]);
  expect(assignments.sort()).toEqual(['go-cgo','go-static','libcxx','libstdcxx','msvcrt','rust-msvc-dynamic','rust-msvc-static','ucrt']);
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
  })).toThrow('requires one Windows qualification host');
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
