# Seeded replacement for the EditionUpgradeManager working case

The investigator authorized a replacement for #118 after the documented DISM edition query and its control each produced two attributable Sysmon ProcessAccess events and zero selected-rule alerts. The tested DISM behavior did not qualify. Retain that result and the earlier WOW64 observation with their original rule IDs. Update only the implementation assigned to this seat. [Prior amendment and lab evidence](../amendment-03/README.md)

## Decision before the draw

Use the Process Access family in the original pinned Hayabusa 4.1.0 Sigma frame. Its 31 eligible rules include the other occupied seat, this seat's original WOW64 Logger rule, and its outgoing EditionUpgradeManager rule. Reserve those three IDs. All 28 remaining IDs participate. The published amendment-03 frame shows that the two previously used T1548.002 rules exhaust that sub-technique in this family. This draw preserves the event family. Applicability to a particular ATT&CK sub-technique, anticipated difficulty, fixtures and expected alert outcomes play no part in the ranking.

Commit and publish the complete frame and ranking code before generating one 32-byte seed with Python's `secrets.token_hex(32)`, as in amendment 01. The frozen Windows selector hashes the UTF-8 string formed from the lowercase hexadecimal seed, a literal pipe and the lowercase rule UUID using SHA-256. Sort ascending by digest, breaking ties by UUID. Assign rank one; retain every eligible rank and the one generated seed. Keep the prior 55 assignments and all sampled IDs. Document selection separately from implementation and alert qualification.

## Draw result

Rank one was **Potential Exploitation of RCE Vulnerability CVE-2025-33053 - Process Access**, UUID `a326b83d-b560-be08-8200-0f2cd7ab7ac7`. Its ranking digest was `092e275ca533d1dc6f75b81c46475b9d2d494a2c01a32c826b61711bc56e28aa`. It occupies the seat originally sampled as WOW64 Logger (`98aafef9-cf68-98a0-abc1-0a647363e325`) and most recently assigned to EditionUpgradeManager (`802d822e-40ea-c4d1-273d-32cc37aa88cb`). At the draw date implementation and default-build qualification were pending. The subsequent local fixture trials and their results are recorded below.

The [draw record](draw.json) contains the seed, UTC timestamp, frame checksum and [pre-draw commit](https://github.com/bluesentinelsec/telemetry-lab/commit/5f18cfafedfb38389a8e7bcaa61ae44e680ba91c). The [frame](frame.csv) accounts for all 31 family members, the [ranking](ranking.csv) gives all 28 eligible ranks, and the [implementation roster](implementation-roster.csv) maps each of the 56 sampled seats to its current assignment. Report this as a post-feasibility substitution in the implementation roster.

Reproduce the published files offline from the repository root with the Python standard library.

```sh
python3 scripts/windows-rule-selection/amendment_04.py --frame | diff - docs/windows-rule-selection/amendment-04/frame.csv
python3 scripts/windows-rule-selection/amendment_04.py --ranking | diff - docs/windows-rule-selection/amendment-04/ranking.csv
python3 scripts/windows-rule-selection/amendment_04.py | diff - docs/windows-rule-selection/amendment-04/implementation-roster.csv
python3 -m unittest discover -s scripts/windows-rule-selection
```

## Interpreting the substitution in the dissertation

| Assignment for this seat | Evidence at the decision | How to report it |
| --- | --- | --- |
| Originally sampled WOW64 Logger, #96 | The pilot captured 315 ProcessAccess records. Zero had the required trace prefix. | Retain the original rule and pilot outcome in the sampled cohort. |
| First substitute EditionUpgradeManager, #118 | The active DISM edition query and same-executable control each produced two attributable Event 10s. Both had zero selected alerts. The required module was absent from their traces. | Report a completed feasibility pair with an unqualified active case. Retain both observations and their archive hashes. |
| Seeded substitute for the same seat, #120 | Rank 1 of 28 unused eligible candidates in the same Process Access family. | Report the draw and its implementation outcome separately. A selected UUID alone earns no qualification credit. |

The DISM pair establishes that the sensor observed process access for both invocations and that the stock detector produced zero alerts for this UUID in both windows. This evidence supports retiring the **tested behavior** as a positive baseline. The pilot leaves the rule's sensitivity to other behaviors unresolved. The verified archive, root event IDs and EVTX checksums support independent review. [DISM pilot evidence](../amendment-03/README.md#december-3-2026-pilot-result) · [Issue closure](https://github.com/bluesentinelsec/telemetry-lab/issues/118#issuecomment-7394325944)

The initial sample answers which rules were selected before feasibility testing. The working roster answers which implementations occupy those seats after amendment. Retain the original denominator of 56 when reporting sampled-rule outcomes. Report runtime comparisons for baseline-qualified implementations with their own denominator and name each substitution. Conditioning those comparisons on a working default-build alarm can favor behaviors that are easier to observe in this lab. Seeded selection makes the replacement reproducible within its 28-rule frame. Feasibility bias still applies to the comparison cohort. Amendment 04 preserves event family. Comparisons of sub-technique coverage or security impact require separate analysis.

For #120, the investigator approved a local, inert target under the literal directory name matched by the rule. The intended observation is the local path predicate on a genuine process-access event. For qualification, require an active Event 10 attributable to the measured process pair and a stock detector alert for the selected UUID on that same record. Require a same-binary control to exercise the process query with zero selected alerts, and preserve build hashes, process identities, event record IDs, EVTX and detector output by mode. Report the origin and identity of each fixture, including whether the target was local or network-hosted. A passing fixture pair demonstrates detector response to that recorded behavior on the study host. Exploitability and coverage of the named vulnerability require separate evidence. [Replacement issue and acceptance milestone](https://github.com/bluesentinelsec/telemetry-lab/issues/120)

C, C++, Go and Rust now implement the #120 query. In the fresh-host run, the stock detector selected the query-only event for all eight runtime builds. All eight same-binary controls produced process-access evidence and zero selected alerts. All eight accepted pairs have affirmative fixture cleanup receipts. This qualifies #120 as the 56th implemented case on the amended working roster. These measurements concern the local-fixture behavior approved for this seat. [Qualification protocol and results](local-pilot.md) · [Per-build event IDs and archive hashes](results.csv)
