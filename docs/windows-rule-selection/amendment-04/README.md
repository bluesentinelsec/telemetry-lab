# Seeded replacement for the EditionUpgradeManager working case

The investigator authorized a replacement for #118 after the documented DISM edition query and its control each produced two attributable Sysmon ProcessAccess events and zero selected-rule alerts. The tested DISM behavior did not qualify. Retain that result and the earlier WOW64 observation with their original rule IDs. Update only the implementation assigned to this seat. [Prior amendment and lab evidence](../amendment-03/README.md)

## Decision before the draw

Use the Process Access family in the original pinned Hayabusa 4.1.0 Sigma frame. Its 31 eligible rules include the other occupied seat, this seat's original WOW64 Logger rule, and its outgoing EditionUpgradeManager rule. Reserve those three IDs. All 28 remaining IDs participate. The published amendment-03 frame shows that the two previously used T1548.002 rules exhaust that sub-technique in this family. This draw preserves the event family. Applicability to a particular ATT&CK sub-technique, anticipated difficulty, fixtures and expected alert outcomes play no part in the ranking.

Commit and publish the complete frame and ranking code before generating one 32-byte seed with Python's `secrets.token_hex(32)`, as in amendment 01. The frozen Windows selector hashes the UTF-8 string formed from the lowercase hexadecimal seed, a literal pipe and the lowercase rule UUID using SHA-256. Sort ascending by digest, breaking ties by UUID. Assign rank one; retain every eligible rank and the one generated seed. Keep the prior 55 assignments and all sampled IDs. Document selection separately from implementation and alert qualification.

## Draw result

Rank one was **Potential Exploitation of RCE Vulnerability CVE-2025-33053 - Process Access**, UUID `a326b83d-b560-be08-8200-0f2cd7ab7ac7`. Its ranking digest was `092e275ca533d1dc6f75b81c46475b9d2d494a2c01a32c826b61711bc56e28aa`. It occupies the seat originally sampled as WOW64 Logger (`98aafef9-cf68-98a0-abc1-0a647363e325`) and most recently assigned to EditionUpgradeManager (`802d822e-40ea-c4d1-273d-32cc37aa88cb`). The new case is selected and awaits implementation and default-build qualification.

The [draw record](draw.json) contains the seed, UTC timestamp, frame checksum and [pre-draw commit](https://github.com/bluesentinelsec/telemetry-lab/commit/5f18cfafedfb38389a8e7bcaa61ae44e680ba91c). The [frame](frame.csv) accounts for all 31 family members, the [ranking](ranking.csv) gives all 28 eligible ranks, and the [implementation roster](implementation-roster.csv) maps each of the 56 sampled seats to its current assignment. Report this as a post-feasibility substitution in the implementation roster.

Reproduce the published files offline from the repository root with the Python standard library.

```sh
python3 scripts/windows-rule-selection/amendment_04.py --frame | diff - docs/windows-rule-selection/amendment-04/frame.csv
python3 scripts/windows-rule-selection/amendment_04.py --ranking | diff - docs/windows-rule-selection/amendment-04/ranking.csv
python3 scripts/windows-rule-selection/amendment_04.py | diff - docs/windows-rule-selection/amendment-04/implementation-roster.csv
python3 -m unittest discover -s scripts/windows-rule-selection
```
