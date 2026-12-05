#!/usr/bin/env node
import 'source-map-support/register';
import * as cdk from 'aws-cdk-lib';
import { LabEnvironmentStack, readCampaign } from '../lib/lab-environment-stack';

const app = new cdk.App();

// Region resolution, most specific first:
//   1. `-c region=<r>` on the command line
//   2. the deployer's configured region (CDK_DEFAULT_REGION)
//   3. us-west-2 default
// Account always comes from the deploying credentials, so the app is portable:
// point any account's credentials at it and deploy with no code edits.
const region =
  app.node.tryGetContext('region') ?? process.env.CDK_DEFAULT_REGION ?? 'us-west-2';
const account = process.env.CDK_DEFAULT_ACCOUNT;

const instanceType = app.node.tryGetContext('instanceType');
const diskGiBContext = app.node.tryGetContext('diskGiB');
// Hands-off campaign description written by scripts/campaign.py.
const campaignFile = app.node.tryGetContext('campaignFile');

new LabEnvironmentStack(app, app.node.tryGetContext('stackName') ?? 'LabEnvironmentStack', {
  singleHostCampaign: String(app.node.tryGetContext('singleHostCampaign')) === 'true',
  hostPairs: Number(app.node.tryGetContext('hostPairs') ?? 1),
  networkStack: app.node.tryGetContext('networkStack'),
  natEgress: String(app.node.tryGetContext('natEgress')) === 'true',
  linuxNatEgress: String(app.node.tryGetContext('linuxNatEgress')) === 'true',
  linuxOnly: String(app.node.tryGetContext('linuxOnly')) === 'true',
  windowsOnly: String(app.node.tryGetContext('windowsOnly')) === 'true',
  keepassTargetFixture: String(app.node.tryGetContext('keepassTargetFixture')) === 'true',
  qualificationPayload: app.node.tryGetContext('qualificationPayload'),
  uncommonPortFixture: String(app.node.tryGetContext('uncommonPortFixture')) === 'true',
  windowsSystemVersionQuery: String(app.node.tryGetContext('windowsSystemVersionQuery')) === 'true',
  windowsOfflineQualification: String(app.node.tryGetContext('windowsOfflineQualification')) === 'true',
  windowsRuntimeIsolation: String(app.node.tryGetContext('windowsRuntimeIsolation')) === 'true',
  windowsQualificationRuntime: app.node.tryGetContext('windowsQualificationRuntime'),
  windowsMarkerDiagnostic: String(app.node.tryGetContext('windowsMarkerDiagnostic')) === 'true',
  windowsQualificationOnly: String(app.node.tryGetContext('windowsQualificationOnly')) === 'true',
  // A concrete env is required because the Debian AMI is resolved with a
  // context lookup (which needs account + region at synth time).
  env: { account, region },
  instanceType,
  debianAmiId: app.node.tryGetContext('debianAmiId'),
  windowsAmiId: app.node.tryGetContext('windowsAmiId'),
  availabilityZones: app.node.tryGetContext('availabilityZones')?.split(','),
  diskGiB: diskGiBContext !== undefined ? Number(diskGiBContext) : undefined,
  campaign: campaignFile ? readCampaign(campaignFile) : undefined,
  description: 'Telemetry lab: Debian 13 + Windows Server 2025 hosts (disposable)',
});
