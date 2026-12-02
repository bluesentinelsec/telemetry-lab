# Windows rule selection

The [selected roster](selected.csv) contains 56 Sigma-derived rules drawn from the pinned Hayabusa 4.1.0 Windows inventory. Each row records the rule ID and title, its referenced Sysmon event family, the population and quota of that family, its rank within the family, and its ranking digest.

From the repository root, reproduce the roster with Python 3. The default draw uses the standard library and runs offline.

```sh
python3 scripts/windows-rule-selection/select_rules.py
python3 scripts/windows-rule-selection/select_rules.py --all > ranked.csv
python3 -m unittest discover -s scripts/windows-rule-selection -v
```

## Protocol

1. Start with the pinned [4,987-ID inventory](../../ttp-composite/windows/harness/rule-inventory.csv). Keep its 2,234 Sigma-origin rules marked statically eligible. Join by exact rule ID to [event metadata](event-metadata.csv) and keep rules whose referenced channel set is exactly `Microsoft-Windows-Sysmon/Operational`. This yields 2,233 rules. The selector verifies both input file digests.
2. Assign each rule to its referenced Sysmon event family. The [selector](../../scripts/windows-rule-selection/select_rules.py) lists the event IDs per family. Collect IDs from detection predicates, including filters and alternatives. If the nonempty set of IDs fits entirely within one group, assign that family. Otherwise assign the mixed/unspecified group. The pinned frame occupies 17 families. A referenced event ID describes rule structure. Demonstrating an event pathway requires experimental evidence.
3. Use a fixed workload budget of 56 rules. Allocate up to two places to every nonempty family, using the entire population for smaller families. Distribute the remaining 24 places proportionally to each family's remaining capacity. Use integer quotients first, then assign leftover places by descending remainder with exact ties broken by ascending family label. This allocation gives broad family coverage and additional representation to larger families. A rule's sampling fraction is its family quota divided by its family population.
4. Apply the published seed `b63c4fff8dcf47a372a1c39c385a037c367c2fc3dae6575ad3ef4af9b1f2e445`, generated once using Python's `secrets.token_hex(32)` before inspecting the draw. Hash the UTF-8 text consisting of the lowercase hexadecimal seed **as text**, one literal pipe character, and the lowercase rule ID, with no trailing whitespace. Within each family sort by ascending SHA-256 digest, breaking digest ties by ascending rule ID. Select the first quota-many IDs. The `--all` view includes every candidate and its selection flag.
5. Preserve every selected ID in subsequent reports. Record an untestable rule and its reason at its assigned place. A verified behavior with healthy collection and zero target alerts is a measured outcome. Subsequent ranks serve as an audit trail. Existing cases, prior alert outcomes, and feasibility judgments have no role in the draw.

## Recheck the source metadata

The snapshot contains only rule IDs, referenced channels, and referenced event IDs for the 2,234 prefiltered rules. To independently verify it, obtain the [original Hayabusa release archive](https://github.com/Yamato-Security/hayabusa/releases/download/v4.1.0/hayabusa-4.1.0-win-x64.zip) and install PyYAML. The verifier checks the archive SHA-256, verifies each candidate's rule file against the inventory, reads the YAML document with the matching ID, and checks the extracted metadata against the snapshot before emitting the roster.

```sh
python3 -m pip install PyYAML==6.0.2
python3 scripts/windows-rule-selection/select_rules.py --verify-archive hayabusa-4.1.0-win-x64.zip
```

Rule provenance and attribution are available in the [pinned Hayabusa rule sources](https://github.com/Yamato-Security/hayabusa-rules/tree/fffbdd179c8c8c7554368c443f9ba2917877f108) and the [Detection Rule License](../../ttp-composite/windows/harness/RULE-LICENSE.md).

## Behavior coverage

[Coverage ledger](coverage.csv) joins each selected ID to its exact rule file, file hash, condition, authors and prospective behavior contract. Read the predicate in the [pinned upstream source](https://github.com/Yamato-Security/hayabusa-rules/tree/fffbdd179c8c8c7554368c443f9ba2917877f108) using the listed path. Six IDs already have four-language programs in the historical composite suite. Sixteen have new native fixture contracts. The remaining 34 have a rule-specific reason for event-only validation. These are implementation dispositions. A live result requires a verified behavior, attributable Sysmon capture, and a recorded Hayabusa decision for that exact rule ID. An offline event test contributes no runtime observations.

## Offline detector validation

[Paired event fixtures](replay.json) exercise each selected ID with one positive synthetic record and one control. Use the pinned Windows Hayabusa 4.1.0 distribution, with its binary, config and rules together. For a different operating system, place that platform's 4.1.0 executable beside the Windows distribution's config and rules. Run from the repository root.

```sh
python scripts/windows-rule-selection/replay.py --hayabusa /path/to/hayabusa --output replay-evidence
```

The verifier checks the 56 rule-file hashes, evaluates the synthetic records with the actual engine, and checks each exact rule ID and record number. It preserves its generated input, detector log, alerts and per-record decisions. Fixture field values are data supplied to the detector. They are never executed. A successful replay establishes a predicate match and control result, with no attribution to a runtime configuration.

## November 30 qualification

The [rule-level results](qualification-2026-11-30.csv) cover all 56 selected IDs. The six historical overlaps link to their earlier qualification records. The 34 event-only rows have empty native outcome counts. All 56 rules passed one positive and one control synthetic event in the [pinned Windows detector replay](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/46464937025).

The [live qualification run](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/46473300032) measured the 16 new native cases on one Windows Server 2025 runner under Sysmon 15.22 and Hayabusa 4.1.0. One active and one same-binary control in each of eight configurations yielded 256 valid observations. All 128 controls ran without a target-rule alert. Fourteen rules alerted in all eight active configurations (112 alerts). The other two, **Sysmon File Executable Creation Detected** and **Potentially Suspicious Self Extraction Directive File Created**, produced 16 valid misses. Their files were created and verified, and their rules require Event ID 29. The study profile did not enable that event type and the captures contained no attributable Event ID 29 for those attempts. All 16 native rules had the same binary alert outcome across the eight configurations in this single pass. Repeated measurements are required to estimate alert rates.

The run used commit `bb9e59fcde8cb89bd0dfe2a1ef1a07e558d21df8`. The [live evidence ZIP](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/46473300032/artifacts/15404333477) has SHA-256 `a18db7af6dd0b02e8dc95517dbfef4143b399c3c763833a7b58f56a51e8199b1`. Reprocessing all eight EVTX files with the pinned rule bytes reproduced every detector rule-ID/record-ID pair and all 256 per-attempt decisions. The earlier [aborted qualification](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/46465287610) stopped while reading the UTF-16 sensor configuration dump, before any measured attempts.
