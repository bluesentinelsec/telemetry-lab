# Supplemental Windows Blocking alarm

The amended stratified sample still contains 56 rules. The eligible Blocking stratum contained one rule, Sysmon Blocked File Shredding (`68f30671-6137-9dd2-97aa-cc8958cbd7cc`). Drawing again from the same eligible stratum cannot yield a second UUID. Preserve its unsuccessful baseline and diagnostic history in [#91](https://github.com/bluesentinelsec/telemetry-lab/issues/91) and [#111](https://github.com/bluesentinelsec/telemetry-lab/pull/111). The amendment-01 selected.csv SHA-256 is `ca21e3c0ebf987bf7b30465c289cae2e314a2a2f1864c6a5cf45e1cab1ce90a1`.

Add one investigator-selected supplemental case, Sysmon Blocked Executable (`5dd9120c-635f-ace4-6acf-d10a14229f19`). Selection followed observation of three genuine Event 27 records in the earlier Server 2025 diagnostic. This is an outcome-informed feasibility case. Report it separately from estimates of sampled-rule coverage and toolchain effects. No seed or replacement draw applies.

Hayabusa 4.1.0 excludes this exact Sigma UUID in favor of a publisher replacement. On a dedicated host, enable the selected UUID by removing its single exclusion line and add a narrowly scoped Sysmon FileBlockExecutable policy. Preserve the publisher's rule bytes. The release-default exclusion and original sensor policy remain the reference configuration.

## Qualification specified before implementation

Build C, C++, Go and Rust with the existing eight Windows runtime configurations. For each binary, copy the inbox hostname.exe into fresh, separate active and control directories. Only the active basename matches the supplemental block policy. Never execute either copy. Preserve the binary digest and process creation record. Require an absent active destination, a matching Sysmon Event 27 with the same process GUID, image and destination, and the selected rule UUID on that exact event record. Require an intact control copy with the source hash and zero attributable Event 27 records or selected alerts. Record file-copy return status independently of enforcement. Preserve EVTX, detector output and input identities. A partial run cannot qualify the case.
