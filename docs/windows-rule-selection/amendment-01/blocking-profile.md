# Supplemental file-blocking qualification

Issue #91 has four language programs and uses its own Sysmon profile. Each program launches the pinned Microsoft x64 SDelete binary. The active supplies one freshly created, 8192-byte marker under the CDK-owned fixture directory. The same-binary control requests the vendor's usage text and verifies the marker digest. Both paths record a signed vendor child, the measured parent's identity and the actual child process exit status. A qualifying active requires Event 28 for that child and marker, followed by the selected Hayabusa rule ID on that event. The sensor file and the live Sysmon configuration must both match the supplemental profile SHA-256 `e9844c4ba1991a1ea918a66c4a1ca44c1da3fe9cfcee3270fc7d91581e2aa700`. The pinned vendor SHA-256 is `a371980f5893f4ecf3b06b6cde388dc9c6ac2d311b7b5708d61eafa84c5c0b41`. These attempts are outside the frozen-profile qualification.

The first eight active programs launched the identified vendor child. All eight markers were removed, and no attributable Event 28 appeared. Four controls passed. Four C/C++ controls treated the utility's 0xffffffff usage exit code as a process-launch failure. The repeat captures process creation and exit status separately while running the same policy. The first archive SHA-256 is `e9ef1e7b18850603b731a1c69fef5d04f6e9a342c1ee08b9d4be8f14db0c3862`. [First observations](blocking-first.csv) · [First Windows builds](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/46973328597)

Additional dedicated CDK pilots retained their source observations. The first used the signed vendor binary and an exact filename filter. A directory filter then covered vendor renames while trials used two data sizes and a disposable copy of an inbox executable. Another pilot selected the vendor image and varied whether Sysmon archived or logged deletions inside the marker directory. The last tested a small document with normal delete-on-close semantics, the signed utility on a small document, and an equivalent vendor-only filter expressed through exclusion. The vendor's successful file deletions typically appeared under the final renamed filename when archival was enabled. None of these trials recorded Event 28. The archive digests in order are `68232738663d21ba41fc0d7fad527509e60ca46a1b9636a63cded2a488b23ec9`, `9a19fb365d5184b7008b3970057d0de3520caad4229aa77bd5249a64e840d3ee`, `50f224faff95878d2dcac64f1ac9641f691d0a2ad29173f6f49d236b4582bcd5`, and `de453886e6fa8d29ebd76749985f9240ae09447f6c4e5cc7418d8b01411500e3`. [Microsoft's Sysmon event definitions](https://learn.microsoft.com/en-us/sysinternals/downloads/sysmon) · [Microsoft's description of SDelete](https://learn.microsoft.com/en-us/sysinternals/downloads/sdelete)

The corrected eight-runtime run produced 16 valid behavior receipts. All eight controls started the expected vendor executable, displayed usage, returned the observed vendor status 0xffffffff, and preserved the marker. In all eight active attempts the vendor returned zero and removed the marker. The raw logs contained the vendor's Event 23 deletion under its final filename and zero matching Event 28 records. The exact-rule alert count was **0/8**. The eight active outcomes remain `prerequisite-unverified`, the eight controls passed, and issue #91 remains open. Re-reading the original EVTX and detector results reproduced the 32 decisions from both deployments. The repeat archive SHA-256 is `a45c43417707d27d9265cd31994211cf5c6f01bd747a930fce8011cb841bca91`. [Corrected observations](blocking-corrected.csv) · [Qualified vendor-launch builds](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/46976077316) · [CDK instructions](../../../lab-environment/README.md#supplemental-marker-blocking-profile)

During the directory-filter pilot, an ordinary Windows 32-bit PowerShell launch of hostname also produced a full-access process record from the source directory selected by issue #96. Sysmon reported resolved inbox module frames. The selected rule requires a different call-trace prefix. This was a feasibility observation only. Issue #96 retains its original sampling and implementation status.

After the supplemental experiments, CDK restored the retained Windows lab to the frozen profile. All eight runtime exports recorded the live configuration digest `e7eac2830897792eb7621ae0fd6b5ccfa6827db532c8e51940dddcf182fedb21`. The scratch-disk check again produced eight exact-rule alerts and eight passing controls. The restoration evidence archive SHA-256 is `f63d9342c4e1cad67aaf1e1d4a95150eccfd33a3ed30c30ed46cad8fac610ba5`.

## Marker-only prevention without deletion reporting, December 3

A fresh Server 2025 CDK host ran the same signed SDelete 2.06 binary against
one 8192-byte disposable marker at the original path. The diagnostic profile
removed the entire FileDelete and FileDeleteDetected elements and kept the
exact-filename FileBlockShredding condition. Sysmon reported the live profile
digest `970ec3ca0afad5c9769c9f114072008139042bc100a8cb5c3e084a8bc007229f`.
Filter Manager showed SysmonDrv attached to the marker's C: volume.

The utility exited with status zero and the marker disappeared. A fresh decode
of all 10,752 Sysmon records in the exported window found the signed utility's
process start (record 2238) and zero Event 28 records across all processes
and filenames. Disabling the two deletion-reporting filters therefore supplied
no positive control on this host. This was one diagnostic operation outside
the eight-runtime qualification. Evidence ZIP SHA-256
`36a402d097c3f86ff8ae97c9deb3d861cc927826c38bcb2e01ab713ed2fc5afa`.

### Matched Server 2022 comparison

A fresh Server 2022 host (build 20348, us-west-2 AMI
`ami-0067d2937ffc21a69`) ran the same qualification ZIP as the Server 2025
pilot. The input SHA-256 was
`5dc66c11a45d280a6120c60dfca3d6e86c0a0289a6c2260a65f241bffd0dcf0c`.
The transcript recorded a valid Microsoft signature, and Sysmon recorded the
pinned SDelete 2.06 image at process-start record 521. The live policy digest
matched the 2025 pilot, and Filter Manager showed SysmonDrv attached to C:.

The single vendor invocation exited zero and removed its marker. Independent
decoding of the exported EVTX found zero Event 28 records among 3,445 events.
The archive SHA-256 was
`1d727cc85e43ee2ae76d71dbd2c3bbd41d71f37992caa44e57504b9c4930ea14`.
Both OS pilots therefore lack the sensor event required by the rule. They are
supplemental observations, each with one vendor invocation. The Server 2025
default-build qualification count for #91 remains zero.

### Server 2025 vendor option comparison

A published Windows 11 experiment reported an Event 28 and a
surviving file after a 30-pass SDelete operation. As a focused comparison,
a fresh Server 2025 host used the marker-only inputs above with a single change
to the vendor pass count. The fixture invoked the signed vendor once, against
one newly created 8192-byte marker. The utility exited zero and the marker
disappeared. Independent decoding of the entire 7,361-record EVTX found the
vendor start at record 2910 and zero Event 28 records. The change in pass
count did not produce a positive sensor control on this host. The operating
system and software versions differ from the published experiment.
[Published experiment, pp. 131–132](https://uia.brage.unit.no/uia-xmlui/bitstream/handle/11250/3082196/no.uia%3Ainspera%3A145680144%3A67445879.pdf?sequence=1#page=143)

Diagnostic input SHA-256
`e7e4f8bbe6a1105bd6cf648ef9b5032edba391761b4eaf43ead7872ea30aeb2f`.
Evidence archive SHA-256
`a0d3154ec39204789282bc9b8e5cc095ce2d7a65972ba35d773034e22f3990f6`.

### Published Event 28 and prevention-policy comparison

A field-preserving conversion of published Sysmon XML record 1177 to
Hayabusa's JSON input produced the selected rule ID on record 1177. The
initial check used the macOS ARM64 Hayabusa 4.1.0 executable with the rules
from the pinned Windows release. The selected YAML SHA-256 was
`2f3980369d75769871be80206f633b70239a1007f9ee20237884cb0d5d77f9ca`.
The same detector invocation on the prior MSVCRT run's native EVTX in EVTX
mode produced zero target alerts. This is an offline rule evaluation only.
An independent scan of 1,076 local EVTX files (3,072,244 records) and 599
files (47,699 records) from the detector publisher's sample repository
found zero Sysmon Event 28 records in either collection.
[Published XML](https://www.ultimatewindowssecurity.com/securitylog/encyclopedia/event.aspx?eventid=90028) ·
[Publisher's sample snapshot](https://github.com/Yamato-Security/hayabusa-sample-evtx/tree/0845333ecb4afcf64c55c6e10946383f168f308c)

The first live deployment stopped before the first file operation. Windows
PowerShell treated redirected diagnostic stderr from the live Sysmon policy
query as a terminating error. The setup-failure archive SHA-256 was
`30ee73606883be4f448148c37d54a8d8d873c24d3cf8b7615cacfde1280fd74f`.
The repeat captures stdout independently and checks both the exit status and
the observed configuration digest.
[Experiment and reproduction commands](../../../lab-environment/scripts/marker-diagnostic/reference/README.md)

On the fresh repeat, the exact Windows Hayabusa 4.1.0 binary and its pinned
rule bundle produced the selected alert for the published record through
JSON import. Their separate scan of the 9,492-record lab EVTX produced zero
selected alerts, and an independent EVTX decode found zero Event 28 records.
The host had a healthy NTFS C: volume with 4,096-byte allocation units.

| Outcome | Filename filter first | Published all-files filter | Filename filter restored |
| --- | ---: | ---: | ---: |
| Ordinary temporary file deleted | Yes | Yes | Yes |
| Benign executable copy blocked, Event 27 record | 17347 | 19990 | 21181 |
| Signed vendor start record | 18187 | 20787 | 21978 |
| Successful kernel write completions covering the full marker | 3 | 3 | 3 |
| Marker present after vendor exit | No | No | No |
| Vendor deletion record | 18249 | 20854 | 22051 |
| Vendor-attributable Event 28 or target alert | 0 | 0 | 0 |

Each kernel trace was restricted in time to the vendor invocation. Independent
decoding joined events for the identified PID to the marker by its open file
object or named file key, then joined write requests to completion status.
The counts describe trace records and do not infer physical disk write counts.
The executable-copy control shows that another Sysmon prevention feature worked
on the same volume. Widening the shredding policy did not produce a block for
this vendor, sensor and host combination. The internal reason Sysmon did not
classify the operation as shredding remains unresolved. These three operations
were diagnostic, outside the eight-runtime qualification. Input ZIP SHA-256
`334aed5753145e1854ffff4ae5f40b2cb3431d7c7e519fc9dcbb44fac79fb241`;
evidence ZIP SHA-256
`09548467b4cd338e7e913f90e6438bb9c47931c0cbd2ec3448ec1155c289326f`.
[Per-arm receipts and independent audit](blocking-reference-results.json)
