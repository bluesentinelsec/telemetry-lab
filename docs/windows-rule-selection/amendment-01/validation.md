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

## Driver load from a temporary directory, December 2

Issue #93 adds one case to the amended sample, bringing the implemented roster to 42 of 56 rule IDs and 168 language implementations. The pinned rule tests for a Sysmon Event ID 6 with a loaded image path containing `\Temp\`. C, C++, Go and Rust each start the same demand-start lab service using the Windows service API. The harness registers the service against a fresh copy of the same driver in both modes. The active and control directories differ at the `Temp` or `Control` component. Runtime attribution applies to the program requesting the load. Each mode uses the same signed driver bytes across runtimes.

On the Windows Server 2025 EC2 image `ami-00ce2b1e465187776` in us-west-2, the inbox Beep service was stopped with manual startup. A CDK pilot loaded and unloaded the signed Beep image twice, leaving the original service configuration intact. Beep.sys version 10.0.26100.1 has SHA-256 `98cdbd998cf136fbbb9ecce829717b917374d0af20780bfd02767303c2756d85`. The pilot archive SHA-256 is `d995126c7e291fd2aca202019a69ed72e2e8522e73d9580874acf1de3aae3695`. An earlier hosted trial with the parallel-port driver left the image locked and did not qualify. All eight runtime builds passed their paired Beep behavior checks. [Hosted Windows run](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/46958781787)

The first targeted CDK run recorded 16 successful behavior receipts. Five active attempts alerted and their five controls passed. The two C runtimes and C++/libc++ each had two inconclusive attempts. Their six Event 6 records appeared in the later libstdc++ export, roughly 15–46 seconds after the measured loads. Those records retain their original attempt-specific paths and load timestamps. The run keeps its original scores. Archive SHA-256 `1aee24b849eb0752b1df6b37196663c3b79bba60b3c186238af1c2f28a211f77`. [First-run observations](driver93-first.csv)

For the repeat, the collector waits up to 120 additional seconds for the expected driver paths before freezing each runtime's log bounds. The wait uses raw Event 6 records and applies to both modes before detector evaluation. Attribution requires one matching image path in the export, its SHA-256, and its Sysmon load timestamp inside the measured process interval with the recorded clock tolerances (100 ms before launch, one second after exit). A missing or ambiguous load makes that attempt inconclusive. The analyzer joins the pinned alert to the Event 6 record number.

The fresh CDK repeat used the same AMI, Sysmon profile, detector and eight binaries. All eight active attempts produced the exact target alert and all eight controls recorded the driver load with a passing control result. The first runtime waited 39.4 additional seconds for publication. The remaining seven found both paths on their first query. Reading the original EVTX files independently, matching the image path, SHA-256 and load time, then joining the EventRecordID to Hayabusa's alert CSV reproduced all 16 repeat decisions and all 16 original decisions. The repeat archive has SHA-256 `e6a08f0fb97be306e327a77b114a3509a19d3f3cad539d8e49e0ca2088e13a4d`. [Repeat observations](driver93-results.csv) · [Pinned rule](https://github.com/Yamato-Security/hayabusa-rules/blob/fffbdd179c8c8c7554368c443f9ba2917877f108/sigma/sysmon/driver_load/driver_load_win_susp_temp_use.yml) · [CDK reproduction instructions](../../../lab-environment/README.md#windows-driver-load-qualification-issue-93)

## Six Windows driver, process-access and process-creation cases

The batch brings implementation coverage to 48 of the 56 selected rules (192 language implementations). Each case has a C, C++, Go and Rust program, each built with two runtime configurations. CDK provisions the same local fixtures for every build. Qualification used the frozen Windows Server 2025 AMI, Sysmon profile and Hayabusa rule pack. The driver and process-access tests measure the caller directly. For the four command-line rules, the measured runtime launches fixed actors and the rule matches the actor's process-creation event. The table reports the repeat across eight builds.

| Issue | Operation observed | Active attempts with exact-rule alert | Passing same-binary controls |
| --- | --- | ---: | ---: |
| #92 | Windows loads the signed inbox Beep driver under the selected SystemInformer.sys basename | 8/8 | 8/8 |
| #95 | The caller opens its own calculator-named child and reads back its process ID | 8/8 | 8/8 |
| #97 | A rundll32-named actor reads a lab registry marker | 8/8 | 8/8 |
| #98 | An sc-named actor serializes a descriptor into a mock service record | 8/8 | 8/8 |
| #99 | A cmd-named parent reads a local manifest and starts an installer-named actor that resolves the marker offline | 8/8 | 8/8 |
| #100 | A rundll32-named actor decodes its fixed path argument and reads a marker from a read-only localhost SMB share | 8/8 | 8/8 |

The initial run yielded 40 exact-rule active alerts and 40 passing controls across 96 attempts. For #95, creating the calculator child already generated a full-access event in all eight controls. The repeat held access rights constant and varied only the basename of the same child bytes. An alert establishes the high-access interaction with that child. The record alone cannot distinguish process creation from the subsequent explicit open. For #100, all eight active reads succeeded with ordinary UNC spelling and none alerted. In the repeat the actor accepted an escaped path argument in both modes, decoded it and performed the actual read. These results distinguish the pinned detector's command-line predicate from the filesystem operation. [Initial observations](six-fixtures-first.csv) · [Repeat observations](six-fixtures-repeat.csv)

Independent decoding of each native EVTX and joining the pinned rule IDs and record numbers to the detector CSV reproduced all 192 decisions. The initial evidence archive SHA-256 is `7b6419bb7ec7df98e8eedd11987f9d137f46ad5e66ec7edd899df87e572a5fb1`. The repeat digest is `c635f4523606ac54891a34f70dadc15cef0b9d0003d9919f86d197c9bcbfbc8b`. [Initial Windows builds](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/46965955898) · [Repeat Windows builds](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/46968679716) · [Fixture and packaging instructions](../../../lab-environment/README.md#windows-command-actor-and-driver-cases)

## Read-only scratch disk and log-only WMI consumers

These three selected rules bring the implementation roster to 51 of 56 rule IDs and 204 language programs. Each active and same-binary control ran on Windows Server 2025 with the unchanged Sysmon profile and pinned Hayabusa pack. The disk programs themselves read a single page from a disposable read-only VHD and compare it with the known marker. The regular-file control reads the same bytes. Both WMI cases use each language to render the same file-logger schema and invoke Windows MOF compilation. The log destination contains either a literal scripting-related string or encoded DOS-stub text. The subscription's filter stays idle, and the harness verifies the objects before releasing them. These cases measure detection of strings in a real WMI registration. The measured runtimes produce and submit the registration, and Windows supplies the WMI provider.

The initial disk-only deployment produced 8 attributable Sysmon Event 9 alerts and 8 passing controls. The combined three-case deployment reproduced all 16 disk outcomes. Each WMI case produced 5 exact-rule alerts and 5 passing controls. The remaining 6 attempts per rule passed their independent registration readbacks but lacked an attributable Sysmon Event 20. These were the final three runtime builds in execution order. All eight builds and all inconclusive attempts remain in the record. The possible cause of the missing events was not established. The disk-only archive SHA-256 is `fd6f67801ac6d0761e9629fc4c0e0ee9e911e0419d8752724444de5634367989`. The combined archive digest is `6f49d36d35aed73974be410120f130406020bf70d97d847128c697fed529b9ad`. [First disk observations](scratch-first.csv) · [Combined observations](scratch-wmi-first.csv)

The repeats allocated one clean CDK host per WMI rule and ran all eight original builds on each. The analyzer required a unique Sysmon Event 20 with the attempt-specific consumer name, exact normalized destination, creation operation, file-logger type and registration time. It joined that record to the selected rule ID in the detector CSV. Controls also required the registration record.

| Dedicated repeat | Active attempts with exact-rule alert | Passing same-binary controls | Evidence ZIP SHA-256 |
| --- | ---: | ---: | --- |
| [Plain-text destination](wmi-text.csv) | 8/8 | 8/8 | `784e3e3e8a6f8944d1142302b3f871c86fb5e037a0526f0b1024f83a9e017ef6` |
| [Encoded destination](wmi-encoded.csv) | 8/8 | 8/8 | `7bc3270e4b61d9b7937499c0a045378d2543bb55aca72cb1f4591e3b0c50369f` |

Re-reading the native EVTX and detector CSV reproduced the 16 first disk decisions, all 48 combined-run decisions, and the 32 WMI repeat decisions. [Disk-only Windows builds](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/46966984062) · [Three-case Windows builds](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/46969498836) · [CDK reproduction instructions](../../../lab-environment/README.md#scratch-device-and-wmi-cases)

## Retained marker link and file-deletion field equality

Issue #94 brings the source roster to 52 of 56 selected rules and 208 language implementations. The C, C++, Go and Rust programs launch a fixture under one of two filenames. Both modes release one redundant hard link to a known executable. The active launches the link and the control launches its backing file. The surviving file retains its NTFS identity and digest. Runtime attribution covers the launch, and the matched deletion belongs to the child. An exact-rule alert therefore establishes that Sysmon reported identical image and target paths while the backing executable remained available.

An initial symlink pilot showed that Sysmon resolved the launch to the original executable. A subsequent NTFS hard-link pilot produced a genuine Sysmon Event 23 with identical paths and preserved the original digest. The hard-link pilot archive SHA-256 is `61ab93e728485f0fb49fd2e340df03965108e887e032afeec11734f27e49c4f9`.

On the first eight-runtime host, the fixture assumed a single remaining link after each release. Sysmon archival affected that postcondition. The control failed and the occupied fixture blocked later slots, leaving all 16 invalid. The next host used a fresh backing inode for each attempt and retained it by name. Its first paired runtime passed. A later control's native file-deletion record reported archive rename status 0xc0000022, and the marker name remained occupied. Fourteen slots were invalid. Both captures retain the original scores. The archive digests are `e4fa93538b7a16a4f20ef42f8685b2352df41c14a522a695a9ebba5fa365ac7f` and `9c973548ca852613c9939c896cb092fa22cdb6b0e99c14414a50bd5fdfa06b72`. [First shared host](retained-first.csv) · [Second shared host](retained-shared-repeat.csv)

The isolated cohort assigned each runtime's control and active to a fresh CDK host. All eight hosts received the same compiled fixture template, SHA-256 `a430d136d6b9f621bb07bc66d9f7bebfc5ad7ba0346c52d39425662161bf830b`. The collector requires an observed deletion from the measured parent's identified child in both modes and verifies the target filename and image digest.

All eight active attempts produced the pinned rule alert on the identified child's native Event 23. All eight controls produced an attributed deletion and passed. The preserved backing file had two links after every attempt, and its digest matched the common template. A fresh decode of each EVTX reproduced all 16 final decisions. The combined local archive of the eight original host ZIPs has SHA-256 `8eeb30803dd3edec9e98a50ab538633974c1354d15e94608b6b330bd795c58c8`. [Per-attempt results](retained-isolated.csv) · [Per-host archive hashes](retained-host-archives.csv) · [Windows builds](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/46976792298) · [CDK reproduction instructions](../../../lab-environment/README.md#retained-executable-marker)

## LocalSystem version query, December 3

The earlier Administrator run produced no eligible active attempts. On a fresh
CDK Windows Server 2025 host, EC2Launch supplied LocalSystem to the dedicated
version-query runner. The original eight C, C++, Go and Rust builds each produced
the selected alert once. All eight same-binary controls passed. Both modes
inherited the same account, and each active program ran the fixed Windows
version query.

Independent decoding of the EVTX files verified each measured binary's SHA-256,
its process ID and GUID, and its LocalSystem logon ID `0x3e7`. Each alert joined
to the Sysmon Event 1 record of the direct system cmd.exe child running
`/d /c ver`. None belonged to the harness's reference query. The eight controls
started no such child. The archive SHA-256 is
`aacf384ea122e368d21f98c38631fa49c964763b50579a389f6542cc96c96d05`.
[Run observations](version-query-results.csv) · [CDK reproduction instructions](../../../lab-environment/README.md#version-query-under-localsystem)

## Renamed component image, December 3

The x64 System32 and component-store copies on the Server 2025 measurement
image shared the previously observed digest. A pilot using a current
Server 2019 source image supplied a catalog-signed Microsoft DLL, but that
version's import hash was `5be1641089ba575c712b0122ada34dc3`. None of its
eight active attempts produced the selected alert. One window captured the
hash mismatch and seven lacked an attributable image record. All eight
controls passed. Pilot archive SHA-256
`cf27a52000651a53508122f48081384018650928407567a55f111ccd328e2fd7`.

Microsoft's Server Core 10.0.17763.1697 distribution contains a matching
component. Its layer digest is
`4dcc9a9b9e680514ef3fdfcc2ce08a3768f9e412703faa137f4a7c8297600052`.
The file's Authenticode SHA-256,
`19d409093fe25d684bcc7d28d92807643b216177ced733a7d97c0c088e0c09b5`,
matches its member in the Microsoft Windows catalog with SHA-256
`22cc13767105e4a5024478af08dbb67285562f234e30a13f6acf4a145e756b30`.
Windows reported a valid signature for that catalog. The symbol service
supplied identical DLL bytes. The qualification payload stages those bytes
on the original Server 2025 measurement image.
[Fixture source and reproduction](../../../lab-environment/README.md#renamed-component-image)

On the first host using the historical component, the detector emitted the
selected alert on eight native image-load records and all eight controls passed.
Seven active attempts met the existing process-GUID attribution criterion.
For C/MSVCRT, the image-load record 19762 contained the attempt's unique paths,
PID, load time, digest and rule-listed import hash. It was published about
91 seconds after the load with an all-zero process GUID. The original result
remains prerequisite-unverified. The archive SHA-256 is
`7132241fd872941b07c8d6c73b7fbcc975b89a147db8a7a0967f8588c7ba3b7e`.
[First-host observations](component-image-cold.csv)

The first setup using a short-lived Python reference process failed its
reference-event identity or digest check before any measured attempt. Its
archive contains no measured outcomes. SHA-256
`5846706c6103c10614ca47cd0122ca244187915b2a4a5b35a9ca2bbfea314b5d`.
The revised setup holds the mapping in the PowerShell boot process until the
sensor publishes the reference record and saves the observed fields.

On the fresh repeat, Sysmon recorded the PowerShell reference mapping under
the component's original filename before the first measured window. Each of
the eight original builds then produced one attributable alert on the selected
rule. All eight same-binary controls passed. Independent decoding of the EVTX
files joined each alert to Event 7 by rule ID and record number, and verified
the measured process GUID, PID, executable digest, attempt-specific DLL path,
module SHA-256 and rule-listed import hash. The reference event was outside
every measured window. The repeat archive SHA-256 is
`ae0849ebaf9d3feb1579f4f11a37ebc5123d5ecf8b0f59a6d159ce5f743f0deb`.
[Repeat observations](component-image-results.csv)

## Graceful shutdown of the mock KeePass console child, December 3

For issue #102, the source roster reaches 53 of the amended 56 Windows rules
(212 language implementations). Each C, C++, Go or Rust parent starts a new
group containing its own CDK-provisioned mock KeePass.exe. Each active parent
requests a graceful shutdown with Ctrl+Break. Each control requests an ordinary
exit through a file marker. The child acknowledges how it exited. Windows
creates the console-handler thread, so the measured language behavior is the
parent's launch and shutdown request. The selected detector tests the target
image of the Windows thread event. The experiment establishes no credential
access or code injection by the measured program.

On the first frozen-profile Server 2025 host, all eight active children
acknowledged Ctrl+Break. Each had one Sysmon Event 8 from csrss.exe with the
start function CtrlRoutine, and Hayabusa emitted rule
`530de1f5-9a4f-de84-01fd-77d76d53e31e` on that same record. All eight
controls exited through the marker, with zero thread records targeting those
children and eight passing control verdicts.

The qualification gate accepted seven active attempts. For Rust static, five
Event 7 records with a zero GUID and the measured PID arrived during the
drain window. Their payload timestamps preceded the parent's start by
approximately 51 seconds and named conhost.exe. The original verdict remains
`attribution-incomplete`. Independent EVTX and detector CSV reads reproduced
the exact thread matches and all 16 recorded qualification decisions.
First archive SHA-256
`0c9b0f0c84144113a67a222323411b7ee9b6bf169bc62ded8d004548a8d2f7f8`.
[First observations](keepass-console-first.csv) ·
[Windows build artifacts](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/47167760945)

The repeat ran the same input ZIP on a fresh host with the original attribution
gate. All eight active builds received one exact-rule alert on the thread
targeting their own child, and all eight controls passed. Independent decoding
reproduced every child start, thread match and detector verdict in both
deployments. The payload SHA-256 was
`9ca11da8d408f66ff614afef2982af4cb5ddccd8ac750dc08e1839e826fd1061`.
The repeat archive SHA-256 was
`866ac0dd3dc30a18d7be18ad0f6481f89eec9462528994d17e6749b2bcfdaf1c`.
[Repeat observations](keepass-console-results.csv)

## Uncommon remote-thread target

The original sampled UUID for [#103](https://github.com/bluesentinelsec/telemetry-lab/issues/103) is `43e75355-271c-2069-4eca-cc2e117f8510`. A Server 2025 C pilot used an ordinary debugger attachment to a fixed mock editor created by the same parent. Both processes closed normally. The active parent observed the initial breakpoint and produced Event 8 record 8550 and the selected Sigma alert on that record. The control had zero target Event 8s or selected alerts. Private pilot archive SHA-256 `2b2c09172b4c1c4e6ce51c50906122aea508d58cec25abc2a6e4e8ee95941c5c`.

The first eight-build qualification used a `notepad.exe` fixture. All eight active builds produced attributable #103 alerts. All eight controls were clean for #103, but opening the child during ordinary process creation also triggered the separately sampled Process Access rule `0d9cc92d-3ed8-beeb-dea9-8447f14fc31e`. This produced eight failed control verdicts under the study-wide check. The [first run](debugger-notepad-first.csv) records both rule UUIDs' matching records. Private archive SHA-256 `37f2358ad48d7c0a387c0be5a43591dea2a85aeeb819795f5de4406eaf1688e1`.

For the follow-up, keep the same rule UUID, frozen sensor profile, stock detector, active debugger operation and control gate. Change the inert fixture to the rule-listed basename `spoolsv.exe` in the dedicated `C:\lab\fixtures\print-worker-mock` directory. The language program launches and debugs only its own fixture child. The Windows Print Spooler service has no role in this experiment. This fixture choice followed observation of the overlap in the first qualification. The trial measures Windows' documented debugger behavior.

On the fresh Server 2025 follow-up host (AMI `ami-00ce2b1e465187776`), each of the eight default builds produced one attributable Sysmon Event 8 and the unmodified selected Sigma UUID on the same record. Each control had zero such events from the measured parent to its fixture and passed the study-wide selected-rule control check. Both modes recorded the same normal child exit. The active parent also observed the initial breakpoint, and Sysmon reported `DbgUiRemoteBreakin` on each matched record. Independent parsing of the eight EVTX files verified the parent and child GUIDs, PIDs, paths, hashes and alert record IDs. There was one pair per runtime.

[Per-build results](debugger-attach-results.csv) · [Build inputs](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/47204624410) · [Automated lab setup](../../../lab-environment/README.md#uncommon-remote-thread-target-issue-103)

The CDK payload SHA-256 was `c240dbd854864590cb3e8de8eca2ad623e4edbfc667d08196a44b525e9bdadba`. The private evidence ZIP under `windows-review-2026-12-03/owned-worker103-qualified` has SHA-256 `c6f8cfab8b8ad824c6975dd7119d485e00b4b83f82619a66e1330f5a3b434ddd`. The observed behavior is a debugger attachment to a lab-owned process. The experiment demonstrates that this behavior elicits the original alarm.
