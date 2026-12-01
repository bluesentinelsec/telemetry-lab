# Amendment 01 — external Dropbox dependency

On 2026-12-01 the investigator declined an unauthenticated connection to the external Dropbox API and authorized one replacement with a different seed. Dropbox was selected in the original draw. It has no experimental outcome. This decision precedes the replacement draw and follows inspection of the original sample. The original protocol and its 56-row roster remain available in the parent directory.

Keep the other 55 IDs and the three network-connection seats. Use the original 62-rule network-connection stratum. Remove the three original network selections from the replacement pool. Also remove rules whose positive detection predicates require a specific third-party destination hostname. A hostname used only in a negative filter leaves the rule eligible. These decisions apply to this one replacement. Application identity requirements and anticipated detection outcomes play no part in the replacement ranking.

The frame records an explicit decision for every ID. Commit and publish this frame before generating the seed. Generate exactly one 32-byte seed with Python's secrets.token_hex(32). Hash the UTF-8 text consisting of that lowercase hexadecimal seed, a pipe and the lowercase rule ID. Sort the eligible candidates by digest, breaking ties by ID. Use rank one and retain the ranking even if the selected behavior proves difficult or cannot be implemented. Any subsequent substitution requires a new decision and audit record.

Analyses should identify the original sample and amended sample separately. The external-destination restriction changes the eligible population for this one seat and its inclusion probabilities.

## Draw result

The committed frame contains 62 rule IDs. Three held original seats and 18 other rules required a third-party destination, leaving 41 eligible replacements. The frame commit, checksum, UTC draw timestamp and single new seed are recorded in [draw.json](draw.json). The original Dropbox ID is `9e46a1da-a1a9-6f30-dd2d-32a32069a03b`. Rank one is **Office Application Initiated Network Connection To Non-Local IP**, ID `97ba1a2d-776f-ce9c-7573-ca9ae9d0dcb5`. It requires an Office-named actor and allows a destination hosted by the lab. The draw makes no claim about successful implementation or detection.

Reproduce both published files offline from the repository root.

```sh
python3 scripts/windows-rule-selection/amendment_01.py | diff - docs/windows-rule-selection/amendment-01/selected.csv
python3 scripts/windows-rule-selection/amendment_01.py --ranking | diff - docs/windows-rule-selection/amendment-01/ranking.csv
python3 -m unittest discover -s scripts/windows-rule-selection
```

The effective roster has 55 original selections and one amended selection. The draw column identifies the seed and frame associated with each rank. The [complete ranking](ranking.csv) and [amended roster](selected.csv) preserve both outputs.
