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

## Four additional selected rules

The amended sample has 41 cases with source in all four languages, for 164 of the 224 requested language implementations. Each language was built in both of its runtime configurations. All 328 active and 328 control behavior receipts passed on hosted Windows. The rule draw still reproduces byte-for-byte from the recorded amendment inputs. [Build and receipt artifacts](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/46754267436)

The new process-creation case uses a wmic.exe-named measured program and a test-owned service startup record. The active command changes the fixture record from Automatic to Manual. The registry case sets a unique marker through the merged classes view and checks its machine-backed value. The image-load case maps a renamed copy of the installed component library with import resolution and entry-point execution disabled. The stream case writes only fixed Zone.Identifier text on a visible copy of hostname.exe and verifies that the unnamed executable bytes retain their original hash. A target alert in that case describes matching stream telemetry and provides no evidence of executable content hidden in a stream. [Microsoft Sysmon event definitions](https://learn.microsoft.com/en-us/sysinternals/downloads/sysmon#event-id-15-filecreatestreamhash)

The first four-case CDK run planned 64 attempts. Both the registry and stream cases had eight target alerts and eight passing controls. The service-mode case had seven target alerts, seven passing controls and two invalid Go/cgo slots after an actor file remained locked. The component case had six passing controls, five confirmed import-hash mismatches, one unverified image-hash observation and four invalid slots. These totals include reanalysis of the archived Go/cgo batch after a pre-launch failure interrupted its initial summary. The original archive SHA-256 is `5a7ef8a34b4c31292536478ec56076abb6344c4cef49746846e0d1d5ea3b3738`.

The repeat used the same 41-case build artifacts, four requested rules, Sysmon profile and detector. The collector assigned a fresh filesystem workspace to each attempt and recorded the stage lifetime as the lifetime of the disposable CDK host. The original run and repeat are retained separately.

| Repeat on Windows Server 2025 | Active outcomes across eight runtime builds | Passing controls |
| --- | --- | ---: |
| Service startup mode through the WMIC-named fixture | 8 attributed exact-rule alerts | 8/8 |
| Marker value under the machine-backed MSDT classes key | 8 attributed exact-rule alerts | 8/8 |
| Zone.Identifier text on the visible executable | 8 attributed exact-rule alerts | 8/8 |
| Renamed component image viewed by the measured actor | 4 confirmed prerequisite mismatches, 4 unverified within their capture windows | 8/8 |

The repeat produced all 64 planned rows. Every active component-image receipt identified identical source bytes with SHA-256 `67f4dfe1d0758f2138cff178473673281546034b24a7a20a5a30840244b888c5`. The four attributable, within-window Event 7 records reported import hash `1d531887f08c4dd25e5b229165c3ff53`. The pinned rule lists five other import hashes. A supplemental cross-window audit identified three later-arriving records from earlier runtimes using the process GUID, PID, image path, unique mapped path and file digest. A fourth record had a conflicting process GUID. These findings are retained separately from the planned window results.

The repeat had no fixture collisions or staging cleanup errors. Its overall qualification status remained failed because the component identity requirement was unsatisfied. Both disposable stacks reached DELETE_COMPLETE and their Windows instances terminated. Repeat archive SHA-256: `7db915904506e2ae4e9bdfc4e2d46fbc9e2964c9ef545e5a526c24c1a46ef892`.

Fifteen selected IDs still lack a language implementation. The outstanding families contain four process-creation cases, two driver loads, two process-access cases, two remote-thread cases, two WMI cases, one blocking case, one file-deletion case and one raw-access case. Each rule is individually identified in the scope inventory.
