# Marker policy comparison

Issue #91 investigates whether the study sensor prevents the approved SDelete
operation. The reference profile follows Appendix B of a published Windows 11
experiment. Its Event 28 policy covers all files. A second profile differs
only in the Event 28 filename filter. On a fresh Windows Server 2025 host the
collector applies the filename profile, then the reference profile, then
restores the filename profile. It verifies each live configuration digest.

Each arm uses the same signed SDelete 2.06 binary, one newly created marker
at the same path, and the same starting contents. It records the vendor PID,
exit code and post-operation marker digest or absence. An ordinary deletion
and a copy of the inbox hostname utility to a policy-matched filename test
normal deletion and Event 27 enforcement independently. No copied executable
is launched. A short inbox kernel file-I/O trace covers the vendor invocation.

The detector runs separately on the raw lab EVTX and on a published XML
example converted to its JSON input format. The latter is an offline check of
rule evaluation and receives no experimental credit. The conversion verifies
the archived source XML digest and preserves the original record number,
event ID, channel, provider, timestamp and event data.
[Published policy, Appendix B](https://uia.brage.unit.no/uia-xmlui/bitstream/handle/11250/3082196/no.uia%3Ainspera%3A145680144%3A67445879.pdf?sequence=1) ·
[Published XML, record 1177](https://www.ultimatewindowssecurity.com/securitylog/encyclopedia/event.aspx?eventid=90028)

## Reproduction

Use absolute paths. Save the published HTML locally. The diagnostic ZIP and
qualification ZIP contain the previously approved Microsoft binaries and the
study's Windows detector release. The packager verifies each input by SHA-256.

```sh
cd lab-environment/scripts/marker-diagnostic/reference
python3 published_record.py "$SAVED_HTML" > "$REFERENCE_JSONL"
python3 package.py "$DIAGNOSTIC_ZIP" "$QUALIFICATION_ZIP" "$REFERENCE_JSONL" "$PILOT_ZIP"
cd ../../..
npx cdk deploy -c region=us-west-2 -c stackName=WindowsMarkerReferenceRepeat \
  -c windowsOnly=true -c windowsQualificationOnly=true -c windowsMarkerDiagnostic=true \
  -c windowsAmiId=ami-00ce2b1e465187776 -c qualificationPayload="$PILOT_ZIP" \
  --outputs-file outputs.json
```

Download `native-qualification/evidence.zip` from the output bucket and unpack
it before teardown. Run `audit.py` on the local evidence directory, keeping the
original ZIP alongside the extracted files. The audit uses Python's `evtx`
package to read native event record numbers, process GUIDs and target paths.
Only a matching raw Event 28 and the selected alert on that record would
support the live detector check. An Event 27 independently tests prevention
of an executable copy. Each diagnostic remains separate from the runtime study.

To reconstruct the write-completion counts from the private ETL files, run
`python3 audit_fileio.py "$EVIDENCE_DIR"` with `dissect.etl==3.14`. The
decoder uses the x64 Microsoft-Windows-Kernel-File templates present in this
cohort. It matches file objects or named file keys for the marker and the
vendor PID, then pairs write requests with their completion status.
