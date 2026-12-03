# Windows Blocking case replacement and supplemental detector profile

Use the [56-case implementation roster](implementation-roster.csv) for engineering and review. Sysmon Blocked Executable (Event 27) takes the Blocking seat previously assigned to Sysmon Blocked File Shredding (Event 28, #91). The roster pairs each implementation UUID with its sampled UUID so the single substitution is visible. The lab-validated replacement counts as one implemented composite. At this amendment, 54 cases have implementations and two remain open, [#96](https://github.com/bluesentinelsec/telemetry-lab/issues/96) and [#103](https://github.com/bluesentinelsec/telemetry-lab/issues/103).

The amended stratified sample still contains 56 rules. The eligible Blocking stratum contained one rule, Sysmon Blocked File Shredding (`68f30671-6137-9dd2-97aa-cc8958cbd7cc`). Drawing again from the same eligible stratum cannot yield a second UUID. Preserve its unsuccessful baseline and diagnostic history in [#91](https://github.com/bluesentinelsec/telemetry-lab/issues/91) and [#111](https://github.com/bluesentinelsec/telemetry-lab/pull/111). The amendment-01 selected.csv SHA-256 is `ca21e3c0ebf987bf7b30465c289cae2e314a2a2f1864c6a5cf45e1cab1ce90a1`.

Add one investigator-selected supplemental case, Sysmon Blocked Executable (`5dd9120c-635f-ace4-6acf-d10a14229f19`). Selection followed observation of three genuine Event 27 records in the earlier Server 2025 diagnostic. This is an outcome-informed feasibility case. Report it separately from estimates of sampled-rule coverage and toolchain effects. No seed or replacement draw applies.

Hayabusa 4.1.0 excludes this exact Sigma UUID in favor of a publisher replacement. On a dedicated host, enable the selected UUID by removing its single exclusion line and add a narrowly scoped Sysmon FileBlockExecutable policy. Preserve the publisher's rule bytes. The release-default exclusion and original sensor policy remain the reference configuration.

## Qualification specified before implementation

Build C, C++, Go and Rust with the existing eight Windows runtime configurations. For each binary, copy the inbox hostname.exe into fresh, separate active and control directories. Only the active basename matches the supplemental block policy. Never execute either copy. Preserve the binary digest and process creation record. Require an absent active destination, a matching Sysmon Event 27 with the same process GUID, image and destination, and the selected rule UUID on that exact event record. Require an intact control copy with the source hash and zero attributable Event 27 records or selected alerts. Record file-copy return status independently of enforcement. Preserve EVTX, detector output and input identities. A partial run cannot qualify the case.

## Reproduce the dedicated run

Download the eight `composite-windows-*` artifacts of the same Windows native CI run. The `supplemental` build directories have independent manifests, outside the sampled `coverage` directories. The CDK packager verifies the executables, runtime dependencies and three input ZIPs. Use the detector, Sysmon and embedded Python distributions specified in the [lab instructions](../../../lab-environment/README.md#Windows-driver-load-qualification-issue-93).

```sh
gh run download "$CI_RUN" --pattern 'composite-windows-*' --dir "$INPUT/builds"
python3 lab-environment/scripts/package-driver93.py --case blocked_executable \
  --builds "$INPUT/builds" --detector "$INPUT/detector.zip" --sysmon "$INPUT/sysmon.zip" \
  --python "$INPUT/python.zip" --output "$INPUT/payload.zip"
cd lab-environment
npm ci
npx cdk deploy -c stackName=WindowsExecutableBlockQualification -c region=us-west-2 \
  -c windowsOnly=true -c windowsQualificationOnly=true -c windowsAmiId=ami-00ce2b1e465187776 \
  -c qualificationPayload="$INPUT/payload.zip" --outputs-file "$INPUT/outputs.json"
```

Use absolute input paths. The stack uploads `native-qualification/evidence.zip` to its private output bucket. Download the evidence before destroying the stack. The host verifies the live sensor configuration, runs both modes for each binary, exports Sysmon records and scans that EVTX twice with the Windows Hayabusa binary. The reference and supplemental scans use the same log and rule YAML. The supplemental scan removes one exclusion. A publisher replacement UUID or an alert on a different record cannot qualify the selected rule.

The sensor addition matches eight exact active destination paths on this host. The file-copy API may return success before enforcement removes the destination. Qualification records the copy exit independently, checks the resulting file, and verifies the executable and source hashes against Sysmon. The four programs and their same-binary controls run without any per-runtime detector changes.

## Audit the selection and the prior observation

From the repository root, the following command checks the event metadata against the unmodified Windows release and prints every eligible Blocking rule. On the qualified release it reports a family size of one and names the shredding rule.

```sh
python3 scripts/windows-rule-selection/select_rules.py --all --verify-archive "$INPUT/detector.zip" | grep '^Blocking,'
```

The December 3 reference-repeat diagnostic EVTX had SHA-256 `c2562bfd3898621e514d6773db323dc4a2b7c61c22d144f15a77c20129267566`. An offline preflight with Hayabusa 4.1.0 and the Windows release resources produced zero selected-UUID alerts under the stock exclusion list and three after the single-line amendment, on records 17347, 19990 and 21181. The selected rule YAML SHA-256 is `f4413b20d615031d9c217c2159f52e140fac9fd2bfc65104501faef1eef67d36`. The exclusion-list SHA-256 changed from `4b96b19b1b373d39833b07cb8148e5767620381e2c371c78db5f17f9121d8379` to `89b061a7ae85f91dafc942c7f1433bebd23f22bea822f5c7e586c5a2960fe782`. These three records predate the four language programs.

To re-evaluate an extracted evidence directory offline, run the command below on a working copy. It regenerates `results.json` from `attempts.json`, the XML exported from `events.evtx`, and the two detector CSVs. The raw EVTX remains available for independent record lookup by process GUID and record ID.

```sh
python3 ttp-composite/windows/harness/blocked_executable_case.py qualify "$EVIDENCE"
```

## December 3, 2026 qualification

One fresh Microsoft Windows Server 2025 Datacenter host (build 26100, AMI `ami-00ce2b1e465187776`) ran 16 attempts with Sysmon 15.22 and Windows Hayabusa 4.1.0. Each of the eight binaries produced one attributable Event 27 and one selected-UUID alert in active mode. All eight controls produced an intact copy with the inbox source hash and zero attributable Event 27s or selected alerts. All 16 native copies returned success. The eight active destinations were absent on readback. Scanning the same EVTX with stock release exclusions produced zero alerts for the selected UUID.

[Per-attempt results](qualification.csv) include the process creation and blocking record IDs, process GUID, binary hash, copy outcome and selected alert. An independent parse of the raw EVTX matched every active record to the measured process, exact destination and inbox file hash. The host used the binaries from [Windows CI run 47183923586](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/47183923586) and the qualification harness from commit `87a71fd5`. The active and control for each runtime used identical program bytes. Each pair ran once, on the same host. This establishes feasibility for those builds and conditions.

| Evidence | SHA-256 |
| --- | --- |
| CDK payload | `fd38521aacdc369f3452d5200e9e9af1299670ae3dc7664e2210a8705b238d5b` |
| Evidence ZIP | `e9fe004d71aadca7253691f314ddb64c3e599ab6edcf782f7ff71cfe1e561be0` |
| Raw EVTX | `a6ee680fb38d2966a0da70ec2c27033ac6bd0683912be5a1d964e3fbca5f7aa3` |
| Installed sensor profile | `6da28ccd405285277eea35f2e45a724a3440fe322a7c624e19ade3b07b4805a6` |
| Inbox hostname.exe | `7583e0fed3d392d05015c54426e76f4fe9905b5d3c81032fbfbe1b94702cd73b` |
| Stock detector CSV | `c68ca6fd458d868f3cc909b3b33f1976c0ebe14f2610589ca5692ee26e9b6d07` |
| Supplemental detector CSV | `249ac795eba509350c41d1d0c73eae9b80d369571ea234ac7a0defe675ac3a4b` |

The private study archive is filed under `windows-review-2026-12-03/execblock-amend02/evidence.zip`.
