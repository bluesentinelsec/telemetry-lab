# Implementation and qualification status on 2026-12-01

The amended sample contains 56 rules across 17 event families. The native suite at this checkpoint implements 23 rules in C, C++, Go and Rust. There are 92 language implementations. Two runtime configurations per language produced 184 checked Windows executables.

The hosted Windows build produced one active and one same-binary control receipt for every implemented rule in each runtime. All 184 active readbacks and 184 controls passed. The CI challenge listener uses loopback. These receipts establish native behavior on the runner; they do not establish a Sysmon event or a Hayabusa detection for the public-address rules. [Build and receipt artifacts](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/46710139954)

The amended Office case uses a single lab-owned fixture named Excel.exe. Each measured language parent launches it with a fresh challenge. The fixture owns the socket and reads its destination from the CDK-provisioned endpoint file. The target behavior is shared-child network activity after a runtime-specific launch. It does not measure the parent language's socket implementation or a Microsoft Office binary. The original Dropbox rule remains recorded as an investigator-authorized exclusion and has no outcome.

A disposable CDK stack in us-west-2 attempted targeted qualification of the Office, uncommon-port, calendar and Teams cases. The deployed VPC and Windows subnet both reported an effective Internet gateway block mode of `block-ingress`. The subnet and instance routes, security group and IAM checks passed AWS's managed-instance diagnostic. The Windows host did not register with Systems Manager in the observation window. Boot-time qualification was also staged as a private CDK asset. At this checkpoint no detector results from this stack were available. These four cases have no lab detection outcome from this attempt. [AWS VPC Block Public Access](https://docs.aws.amazon.com/vpc/latest/userguide/security-vpc-bpa.html)

CloudFormation reported DELETE_COMPLETE for the disposable acceptance stack. All three EC2 instances used across its two Windows-host revisions were terminated, and neither stack-allocated public address remained.

## Host-local fixture revision

The revised catalog implements 24 of the 56 selected rules in all four languages. The added process-creation case uses one shared `DefaultPack.exe` that starts the system `hostname.exe`. Both network cases connect to `198.18.0.42:8080` on the Windows loopback interface. This benchmarking address falls outside the pinned rules' destination exclusions. The fixture change leaves all 56 selected rule IDs and their original draw ranks intact.

The eight hosted Windows builds produced 192 active and 192 control receipts. All 384 passed their independent behavior checks. Both network cases recorded the on-host listener address in every runtime. [Windows build and receipt artifacts](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/46721551183)

The CDK acceptance run exercised three fixture-dependent rules on Windows Server 2025. The first deployment stopped before collection when Windows PowerShell passed the list of case IDs as one string. A corrected deployment used the same payload. For each alert, the retained Sysmon record ID, process GUID chain and rule ID identify the operation.

| Selected rule | Attributed event in each active run | Active attempts with exact-rule alert | Controls passing |
| --- | --- | ---: | ---: |
| Communication To Uncommon Destination Ports | Sysmon 3, measured process initiated TCP to 198.18.0.42:8080 | 8/8 | 8/8 |
| Office Application Initiated Network Connection To Non-Local IP | Sysmon 3, shared Excel.exe child initiated TCP to 198.18.0.42:8080 | 8/8 | 8/8 |
| Uncommon Child Process Of Defaultpack.EXE | Sysmon 1, hostname.exe with DefaultPack.exe as parent | 8/8 | 8/8 |

All eight detector invocations returned zero. The C++ libstdc++ run recorded a staging cleanup failure for libgcc_s_seh-1.dll after collection. The stack retained an overall failed run status. The repository analyzer reproduced its three alerts and three passing controls from the archived records on the investigator workstation. The other seven builds produced their qualification summaries on the Windows host. The combined raw archive SHA-256 is `03280a48ddf4a8c961be12bb2931a2d97508badc51fc81e76af9e14f9ef7aa82`.

The raw archive was downloaded and verified before teardown. CloudFormation reported DELETE_COMPLETE and EC2 reported the Windows host terminated.

## Thirteen additional fixture cases

The catalog now has 37 of the 56 amended rule IDs, each implemented in C, C++, Go and Rust (148 language implementations). Nineteen selected IDs remain unimplemented in all four languages. The eight Windows builds produced 296 active and 296 control receipts. Each receipt passed its behavior check and identified the measured executable by its manifest digest. [Windows build artifacts](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/46731821553)

The disposable Windows Server 2025 CDK run explicitly requested the 13 additions. All 208 planned attempts produced records. Counts below are attempts with at least one exact-rule alert on an attributable Sysmon record. A single attempted behavior can produce multiple records.

| Case | Active attempts with target alert | Passing controls |
| --- | ---: | ---: |
| Azure hostname on the local listener | 8/8 | 8/8 |
| Deployment utility fixture launching hostname | 8/8 | 8/8 |
| DNS-named actor updating the creation date | 8/8 | 8/8 |
| Exchange-named parent launching hostname | 8/8 | 8/8 |
| Registry utility updating an inert mock service value | 8/8 | 8/8 |
| HTML Help-named parent launching a version query | 8/8 | 8/8 |
| HTMLHelp registry marker | 8/8 | 8/8 |
| Mapping the selected DLL basename | 8/8 | 8/8 |
| Management utility fixture launching hostname | 8/8 | 8/8 |
| Command interpreter reading the playbook-named text marker | 8/8 | 8/8 |
| Support utility fixture reading a local text marker | 8/8 | 8/8 |
| System attribute on an empty batch file | 8/8 | 8/8 |
| Inherited shell version query | 0 eligible, 8 prerequisite failures | 8/8 |

All eight shell children inherited the local Administrator token. Their real Sysmon process-creation records carried logon ID `0x4d48f`. The rule requires `0x3e7` and an authority-account name. The original analyzer labeled these eight observations `valid-miss`. Reanalysis of the preserved records labels them `prerequisite-unmet`. The same check distinguishes missing context fields from a known mismatch and preserves a valid miss when the required context is present.

The original archive SHA-256 is `f0bf18df4a80f0a9638504a7d61a94999445059620d978a026780c2ba911de2a`. The run retained a failed overall status after the C/MSVCRT staging cleanup could not remove its dctask64.exe fixture. The raw archive, per-build results, and subsequent reanalysis were retained independently. CloudFormation reported DELETE_COMPLETE and EC2 confirmed instance termination. An unfiltered run now checks the complete amended draw before installing the collector.
