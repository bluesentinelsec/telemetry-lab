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

## Investigator-authorized amendment

Amendment 01 replaces the original Dropbox seat after the investigator declined an external network dependency. The parent roster and original protocol are preserved. Use the [amended 56-rule roster](amendment-01/selected.csv) for sampled-rule analyses and report the [exception and replacement draw](amendment-01/README.md).

Use the [56-case implementation roster](amendment-04/implementation-roster.csv) for development and review. [Amendment 04](amendment-04/README.md) records the seeded Process Access replacement for #118. [Amendment 03](amendment-03/README.md) records the same-family, same-sub-technique substitution for the WOW64 Process Access seat. [Amendment 02](amendment-02/README.md) documents the investigator-selected Blocking replacement, its dedicated detector profile and the original sampled outcome.
