# Native Windows rule tests

The draw contains 56 distinct rule IDs. The disposition and behavior contract for every ID are in `docs/windows-rule-selection/native-scope.csv`. An unimplemented ID has no executable and produces no detection outcome. Each implemented rule has one standalone program per supported language. Each runtime build uses the same executable for its active and control attempts.

On a disposable Windows host, map both `katz-panel.com.localhost` and `_ldap.fixture.localhost` to `127.0.0.42` in the hosts file. Use the English Windows Server 2025 image, the repository Sysmon profile and the pinned Hayabusa distribution identified in selection.json. The host needs Python 3.12. From PowerShell, invoke `./run.ps1 -Programs <compiled-coverage-directory> -Output <new-evidence-directory>` and then `python analyze.py <evidence-directory>`. Inspect the qualification rows for completed operations, valid misses, invalid observations and control results. The analyzer's CLI exits nonzero for valid misses as well as invalid observations.

The measured program performs each operation. The Python harness prepares uniquely owned fixtures and checks readback. The PowerShell collector retains real Sysmon events and Hayabusa output and stages binaries under C:\Temp for the process-parent rule. A collision with a fixed fixture path is an invalid attempt.

Both network cases use a listener on the measured Windows host. Deploy with
`-c windowsOnly=true -c windowsQualificationOnly=true -c uncommonPortFixture=true`.
CDK assigns `198.18.0.42/32` to the Windows loopback interface. The harness binds
only that address on TCP port 8080 and verifies a fresh challenge per attempt.
The address belongs to the IANA benchmarking range and falls outside the two
pinned rules' excluded destination ranges. Hosted Windows CI uses the same setup.

CDK also builds a shared `DefaultPack.exe`. It starts the system `hostname.exe`
so the child process-creation record carries the selected parent-image suffix.
The launch chain identifies which process each language implementation owns.

Some rules select the image name of the measured process. For those cases the
harness creates an exclusive copy of the language binary under the required
fixture name in its staged runtime directory. The attempt records the executable
path and SHA-256. The same binary runs in active and control mode. Readbacks
include a child's hostname or version, a nonce from a test-owned text file,
file attributes, NTFS creation time, or an inert registry marker. The actor
contracts and the use of system utilities are listed per rule in the inventory.

The Azure hostname case uses a second loopback address, `198.18.0.43`. CDK adds
an exact hosts-file entry for `telemetry-fixture.azurewebsites.net` and the
harness checks forward and reverse resolution before measuring the connection.
The inherited-shell case issues a version query using the runner's existing
token. Its logon predicate requires a LocalSystem qualification host.

The optional CDK context `-c keepassTargetFixture=true` builds a lab-owned inert
`KeePass.exe` on the qualification host using the Windows .NET Framework compiler.
The fixture records source and executable hashes. Its identity-only self-check
does not produce a remote-thread event and supplies no result for the selected rule.

The amended Office network case uses one CDK-provisioned, lab-owned `Excel.exe`.
The Windows host compiles it once from the fixture source and records its digest.
Each language parent starts that same child. The child performs the TCP challenge
exchange with the lab listener. Attribute the connection to the shared fixture
and interpret runtime differences only at the parent-launch layer. The fixture
is built solely for this test and contains no Microsoft Office application code.

For an unattended run, set `-c qualificationPayload=/absolute/path/to/input.zip`
on a single disposable Windows qualification host. The archive contains the harness,
the eight CI artifacts under `builds/<artifact>/coverage`, the pinned Hayabusa and
embedded Python archives, and `config.xml`. Include the official `sysmon.zip` for offline setup. The harness verifies the executable digest. An optional `cases.json` array selects
a targeted fixture acceptance run. Without that file, the harness checks the case catalog against the 56 IDs in
the amended draw before provisioning the sensor. The instance role reads the CDK asset and
publishes `native-qualification/evidence.zip` in the stack's private data bucket.
Download evidence before teardown. The case list and manifest determine which
rules were actually observed.


On the disposable CDK qualification host, each attempt receives its own working directory.
Named actors run beside links to the build's verified runtime DLLs. Each runtime records its
stage path in `stage-lifetime.json`. CDK stack teardown and Windows instance termination
remove these staging files. Registry fixtures retain their per-attempt cleanup.

## Known sensor fault: misreported WMI events

The two WMI cases (`wmi_log_text`, `wmi_log_encoded`) are the only cases that depend on
Sysmon's WMI events (19 filter, 20 consumer, 21 binding). Sysmon sometimes records them
wrongly, and this is a fault in the sensor, not in the test programs or the harness. We do
not own Sysmon and cannot fix it; this section exists so the fault is not rediscovered.

**What happens.** Each attempt creates one filter, one log-file consumer and one binding, and
the harness accepts the attempt only when it finds exactly one event 20 for that attempt's
consumer name and destination (`log_registration_records` in `analyze.py`). On an affected
host Sysmon writes the consumer's creation as a second event 19 that carries the name of an
earlier object, and no event 20 appears. Every attempt is then scored
`attribution-incomplete`, all nine attempts of the repetition fail the same way, and the
repetition stays unresolved.

**How to recognise it.** Count events 19, 20 and 21 in one capture of the two cases:

| State | Event 19 | Event 20 | Event 21 |
|---|---|---|---|
| Healthy | 8 | 8 | 8 |
| Faulty (usual) | 16 | 0 | 8 |
| Faulty (seen less often) | 16 | 8 | 0 |
| Faulty (seen less often) | 24 | 0 | 0 |

**How often.** In the v0.7.1 campaign (200 repetitions, 100 Windows hosts, Sysmon binary
SHA-256 `83d31f24...a4352`) 20 hosts had 30 repetitions fail on their first pass; 27 showed
this signature. It was not tied to a build, to a block boundary or to a sensor-policy reload,
and one host showed it across four consecutive blocks. In a later 40-repetition pilot 2 of 20
hosts met it.

**What clears it.** A reboot, on every host observed so far. The campaign queue therefore
reboots a host that finishes with unresolved work and retries that work, up to three
generations (`max_generations`), without an operator.

**What it means for the data.** A misreported attempt is never scored as an alert or a miss.
It is rejected, and the slot is measured again after the reboot, so accepted WMI measurements
come only from captures in which Sysmon recorded event 20 correctly. In v0.7.1 both cases
alerted in every accepted run on all eight builds.

**What is not known.** Why Sysmon does this. Two further v0.7.1 repetitions failed on the WMI
cases with a different event pattern and are unexplained. A fault that outlasts three reboots
would still leave a host incomplete.
