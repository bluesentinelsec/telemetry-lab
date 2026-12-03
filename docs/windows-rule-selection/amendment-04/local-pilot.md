# Local Process Access qualification for #120

The investigator approved a local target directory and a transient mock at one of the source paths in the stock rule. The measured program starts its own inert child by absolute path, opens it with query-only access, reads back its image path and verifies its normal exit. The same build supplies the parent and both targets. Across active and control modes the only treatment difference is one directory component in the target image path. Both modes request the same access rights and both must produce a genuine process-access record. C and C++ share a Windows API helper. Go and Rust implement the same operation within their respective programs.

The read-only inventory collected on the Server 2025 Datacenter study image, build 26100.33822, found the Program Files source path occupied and the System32 source path vacant. CDK stages the approved mock only for the trial, using an exclusive copy. The runner checks its hash before removing it after each pair, including on an exception. Dependent libraries stay in the private build directory. The program receives no caller-supplied executable, PID or network destination. The inventory archive SHA-256 is `0ced766a9b86e5ef4d77ef9b1c7df89d6b6028043406998e158a7a09e00e9106`. [Read-only inventory script](../../../lab-environment/scripts/process-access-120/inventory.ps1)

## Reproduce the trial

Start in the repository root. Set `INPUT` to the absolute directory containing the study's verified `detector.zip`, `python.zip` and `sysmon.zip`. Set `BUILD_RUN` to the CI run identified in the results. The Windows build job verifies each executable's identity and runtime imports. The packaging step verifies the eight build manifests and hashes. The qualification runner verifies the active Sysmon configuration and the bundled rule file.

```sh
RUN=$(mktemp -d)
PROBE=lab-environment/scripts/process-access-120
gh run download "$BUILD_RUN" --pattern 'composite-windows-*' --dir "$RUN/builds"
python3 "$PROBE/package.py" "$INPUT" "$RUN/qualification.zip" --builds "$RUN/builds" --approved-source
cd lab-environment
npm ci
npx cdk synth -o "$RUN/assembly" -c region=us-west-2 \
  -c windowsOnly=true -c windowsQualificationOnly=true \
  -c windowsAmiId=ami-00ce2b1e465187776 -c stackName=WindowsAccess120Qualification \
  -c qualificationPayload="$RUN/qualification.zip" > "$RUN/template.yaml"
npx cdk --app "$RUN/assembly" deploy WindowsAccess120Qualification --outputs-file "$RUN/outputs.json"
```

To reproduce the single-build feasibility variant, compile `ttp-composite/windows/c/local_image_query/main.c` with `x86_64-w64-mingw32-gcc -std=c11 -O2 -Wall -Wextra -Werror -municode` and supply the resulting executable with `--binary` in place of `--builds`. Omitting `--approved-source` runs the pair under a private lab name. Each trial uses a fresh stack.

Download `native-qualification/evidence.zip` from the private `DataBucketName` output before teardown. Save the object and its SHA-256. The archive's `status.txt` reports collection status. Each runtime's `verdict.json` reports the alarm outcome. To re-evaluate the exported event XML and detector CSV, extract the archive, set `EVIDENCE` to the extracted directory and run from the repository root.

```sh
for runtime in msvcrt ucrt libstdcxx libcxx go-static go-cgo rust-msvc-static rust-msvc-dynamic; do
  python3 lab-environment/scripts/process-access-120/evaluate.py "$EVIDENCE/$runtime" \
    docs/windows-rule-selection/amendment-04/implementation-roster.csv || exit 1
done
python3 -m unittest discover -s lab-environment/scripts/process-access-120
(cd lab-environment && npx cdk --app "$RUN/assembly" destroy WindowsAccess120Qualification)
```

Qualification requires the selected rule UUID on the same Event 10 record as the access between the two verified process GUIDs, in their measured direction. A selected alert in the control window or an attributable alert from another sampled or working rule disqualifies the pair. Missing process evidence makes the pair invalid. A positive result supports alarm responsiveness to a local query with these fixture identities. The scope of inference excludes Microsoft component behavior, network-origin execution and exploit detection performance.

## December 3, 2026 trials

The first C diagnostic used a private source path. Each mode produced two attributable ProcessAccess records and zero selected alerts. Independent decoding of the raw EVTX located the query-only access at record 12547 in control and 17542 in active. This verifies that the local target and query were observable when the source predicate was absent. The private evidence archive is `windows-review-2026-12-03/access120-local-pilot/evidence.zip` (SHA-256 `410a36994139e94cf4b3ec511e97687c6b076a38819085d48888bb98c909eb1d`). The original CDK payload, including its collector and binary, is archived beside it (SHA-256 `c00d49199a792b33f4e3ddfb9146f1f377b152388dfe147c4f9ba8ba24744ab9`).

Eight Windows CI jobs built the language and runtime programs at commit `00cc4cc6`. The CDK packager takes the replacement from each runtime's supplemental build directory. All #120 trials use the study's default sensor profile. [Build run 47221379246](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/47221379246)

For an independent decode of the EVTX itself, run the offline audit with a Python environment containing `evtx==0.8.9`. It checks the process identities, file hashes, lineage, Event 10 records and selected detector records against each runtime's verdict. It also identifies the records with query-only access and the subset carrying the selected alert.

```sh
python3 lab-environment/scripts/process-access-120/audit_evtx.py "$EVIDENCE/ucrt"
```

To produce the eight-build table from the private archive, use `python3 lab-environment/scripts/process-access-120/audit_evtx.py "$EVIDENCE" --summary`. The command also verifies the source fixture's removal after each build and checks that the detector selected an Event 10 carrying the query-only access mask. Its exit status indicates whether every build met those criteria.
