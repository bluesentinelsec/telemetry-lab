# Seeded replacement for the EditionUpgradeManager working case

The investigator authorized a replacement for #118 after the documented DISM edition query and its control each produced two attributable Sysmon ProcessAccess events and zero selected-rule alerts. The tested DISM behavior did not qualify. Retain that result and the earlier WOW64 observation with their original rule IDs. Update only the implementation assigned to this seat. [Prior amendment and lab evidence](../amendment-03/README.md)

## Decision before the draw

Use the Process Access family in the original pinned Hayabusa 4.1.0 Sigma frame. Its 31 eligible rules include the other occupied seat, this seat's original WOW64 Logger rule, and its outgoing EditionUpgradeManager rule. Reserve those three IDs. All 28 remaining IDs participate. The published amendment-03 frame shows that the two previously used T1548.002 rules exhaust that sub-technique in this family. This draw preserves the event family. Applicability to a particular ATT&CK sub-technique, anticipated difficulty, fixtures and expected alert outcomes play no part in the ranking.

Commit and publish the complete frame and ranking code before generating one 32-byte seed with Python's `secrets.token_hex(32)`, as in amendment 01. The frozen Windows selector hashes the UTF-8 string formed from the lowercase hexadecimal seed, a literal pipe and the lowercase rule UUID using SHA-256. Sort ascending by digest, breaking ties by UUID. Assign rank one; retain every eligible rank and the one generated seed. Keep the prior 55 assignments and all sampled IDs. Document selection separately from implementation and alert qualification.
