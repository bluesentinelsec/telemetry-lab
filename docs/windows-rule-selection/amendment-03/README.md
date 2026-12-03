# Process Access seat replacement

Replace the WOW64 Logger rule in the working implementation roster. Retain sampled rule `98aafef9-cf68-98a0-abc1-0a647363e325` and its failed feasibility observation in the research record. The prior WOW64 child-accounting pilot contained 315 Sysmon ProcessAccess records. Record 12135 met the source-image and access-mask predicates. Its first frames resolved to ntdll.dll and wow64.dll. None of the 315 records had the selected trace prefix.

## Selection decision

Use the pinned Hayabusa 4.1.0 eligible Sigma frame. Retain rules in the same Process Access family (Sysmon Event 10) carrying the same publisher ATT&CK tag, `attack.t1548.002`. Exclude IDs already sampled or assigned an implementation seat. Exactly one of the 29 previously unselected family members qualifies, out of 31 eligible rules in the family. No seed is needed. This equivalence criterion was chosen after the WOW64 pilot and after inspection of the available corpus. Preserve that timing when reporting toolchain results.

The resulting working rule is **Function Call From Undocumented COM Interface EditionUpgradeManager**, `802d822e-40ea-c4d1-273d-32cc37aa88cb`. Its detection requires the Sysmon Operational channel, Event 10 and a CallTrace containing `editionupgrademanagerobj.dll`. The two rules share an event family and sub-technique. Their detection predicates differ. The original selected rule remains a miss in sampled-rule analyses.

## Feasibility decision before measurement

Use the inbox DISM executable for a read-only query of the installed Windows edition on a fresh Server 2025 CDK host. Use the same executable for a read-only international-settings query as control. Use the stock detector pack and frozen sensor policy. Preserve the process IDs, command outputs, EVTX and detector CSVs for each mode. Count a positive only when the selected UUID alerts on an Event 10 with the required trace attributable to the DISM process or a traced descendant. Require zero selected alerts in the control. Successful command output or a DLL load alone cannot qualify the pilot. A passing pilot would establish a candidate behavior for subsequent four-language qualification.
