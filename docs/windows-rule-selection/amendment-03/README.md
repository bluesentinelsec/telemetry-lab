# Process Access seat replacement

Replace the WOW64 Logger rule in the working implementation roster. Retain sampled rule `98aafef9-cf68-98a0-abc1-0a647363e325` and its failed feasibility observation in the research record. The prior WOW64 child-accounting pilot contained 315 Sysmon ProcessAccess records. Record 12135 met the source-image and access-mask predicates. Its first frames resolved to ntdll.dll and wow64.dll. None of the 315 records had the selected trace prefix.

## Selection decision

Use the pinned Hayabusa 4.1.0 eligible Sigma frame. Retain rules in the same Process Access family (Sysmon Event 10) carrying the same publisher ATT&CK tag, `attack.t1548.002`. Exclude IDs already sampled or assigned an implementation seat. Exactly one of the 29 previously unselected family members qualifies, out of 31 eligible rules in the family. No seed is needed. This equivalence criterion was chosen after the WOW64 pilot and after inspection of the available corpus. Preserve that timing when reporting toolchain results.

The resulting working rule is **Function Call From Undocumented COM Interface EditionUpgradeManager**, `802d822e-40ea-c4d1-273d-32cc37aa88cb`. Its detection requires the Sysmon Operational channel, Event 10 and a CallTrace containing `editionupgrademanagerobj.dll`. The two rules share an event family and sub-technique. Their detection predicates differ. The original selected rule remains a miss in sampled-rule analyses.

## Feasibility decision before measurement

Use the inbox DISM executable for a read-only query of the installed Windows edition on a fresh Server 2025 CDK host. Use the same executable for a read-only international-settings query as control. Use the stock detector pack and frozen sensor policy. Preserve the process IDs, command outputs, EVTX and detector CSVs for each mode. Count a positive only when the selected UUID alerts on an Event 10 with the required trace attributable to the DISM process or a traced descendant. Require zero selected alerts in the control. Successful command output or a DLL load alone cannot qualify the pilot. A passing pilot would establish a candidate behavior for subsequent four-language qualification.

## Reproduction

[frame.csv](frame.csv) records all 31 family members, the publisher rule hashes, both eligibility decisions and the sole qualifying UUID. The [working roster](implementation-roster.csv) keeps 56 unique implementation IDs and carries the sampled UUID alongside each. Reproduce both files from the release ZIP with Python 3 and PyYAML.

```sh
python3 scripts/windows-rule-selection/amendment_03.py "$DETECTOR_ZIP" --frame | diff - docs/windows-rule-selection/amendment-03/frame.csv
python3 scripts/windows-rule-selection/amendment_03.py "$DETECTOR_ZIP" | diff - docs/windows-rule-selection/amendment-03/implementation-roster.csv
python3 -m unittest discover -s scripts/windows-rule-selection
```

The read-only pilot uses the standard [CDK qualification host](../../../lab-environment/README.md#Windows-driver-load-qualification-issue-93). Use an absolute input directory with the study's pinned `detector.zip`, `sysmon.zip` and `python.zip`. Run from the repository root.

```sh
python3 lab-environment/scripts/edition-query/package.py "$INPUT" "$INPUT/edition-pilot.zip"
cd lab-environment
npm ci
npx cdk deploy -c stackName=WindowsEditionQueryPilot -c region=us-west-2 \
  -c windowsOnly=true -c windowsQualificationOnly=true -c windowsAmiId=ami-00ce2b1e465187776 \
  -c qualificationPayload="$INPUT/edition-pilot.zip" --outputs-file "$INPUT/outputs.json"
```

Download `native-qualification/evidence.zip` from the private output bucket before teardown. In the archive, `status.txt` indicates whether collection and evaluation completed. The separate `pilot_qualified` field in `verdict.json` reports the alarm outcome. To re-evaluate an extracted archive, run `python3 lab-environment/scripts/edition-query/evaluate.py "$EVIDENCE"`.

## Archived telemetry check

Before the new pilot, a retrospective scan of 56 distinct EVTX files in the private December 3 Windows review archive found 8,311 Event 10 observations and zero CallTrace values containing the selected module name (case-insensitive). The count is across files and can include overlapping capture intervals. Those earlier runs tested other behaviors. The replacement is tracked in [#118](https://github.com/bluesentinelsec/telemetry-lab/issues/118), and [#96](https://github.com/bluesentinelsec/telemetry-lab/issues/96) retains the original decision and outcome.

## December 3, 2026 pilot result

The documented edition query completed on Windows Server 2025 Datacenter (image build 10.0.26100.33822) and returned `ServerDatacenter`. The international-settings control also exited successfully. Neither produced the selected Sigma alert. For each query, the DISM process tree was identified from the root process creation record, binary hash, command line and parent GUIDs. Each tree generated two ProcessAccess records. None contained the required module in CallTrace. An independent decode of the raw EVTX agreed with the stock Hayabusa CSVs.

| Query | Root Event 1 record | Processes in tree | Tree Event 10 | Host Event 10 in window | Selected alerts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Control, Get-Intl | 7102 | 2 | 2 | 137 | 0 |
| Active, Get-CurrentEdition | 12370 | 2 | 2 | 119 | 0 |

The private archive is `windows-review-2026-12-03/edition-query-amend03-verified/evidence.zip`, SHA-256 `fa5f6ff2f9660edf900c2f99c6a139b643de3c6c445fa986beb7bdb65c2e8835`. The active EVTX SHA-256 is `fcd882c863b0494cc1f561ae136f500340efe44469d99a4759c8e6350a46e472`. The control EVTX SHA-256 is `f2ac4d512d7789960105e1cb28db850f319b5ba9dc021855ec09f69117d3ea5b`. The CDK payload SHA-256 is `99d3b4abdc0caf3aeda33d30081368101f258f6811df17f16c6eb6882c8afe21`.

An earlier run on a separate fresh host also recorded two attributable Event 10s and zero selected alerts in each mode. Its on-host evaluator used incorrect capitalization for Sysmon's `SourceProcessGUID` field and exited with an error. The raw EVTX and detector CSVs were preserved and checked independently. That diagnostic archive has SHA-256 `4c627b13e9fd4a9eb8e6487701049c2fe5707cf31fcc6af8bf03bb8112a9a535`. The table uses the corrected automated run.

This feasibility result rules out counting the tested DISM path as a positive composite. At the time of this pilot the implementation count was 54 of 56. The investigator subsequently retired this implementation candidate. [Issue #118 closed as superseded](https://github.com/bluesentinelsec/telemetry-lab/issues/118#issuecomment-7394325944), and [amendment 04](../amendment-04/README.md) assigns the same seat to #120. Retain the DISM results under the EditionUpgradeManager UUID.
