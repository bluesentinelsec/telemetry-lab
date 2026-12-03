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
  -c windowsOnly=true -c windowsQualificationOnly=true -c windowsRuntimeIsolation=true \
  -c windowsAmiId=ami-00ce2b1e465187776 -c stackName=WindowsAccess120Isolated \
  -c qualificationPayload="$RUN/qualification.zip" > "$RUN/template.yaml"
npx cdk --app "$RUN/assembly" deploy WindowsAccess120Isolated --outputs-file "$RUN/outputs.json"
```

To reproduce the single-build feasibility variant, compile `ttp-composite/windows/c/local_image_query/main.c` with `x86_64-w64-mingw32-gcc -std=c11 -O2 -Wall -Wextra -Werror -municode` and supply the resulting executable with `--binary` in place of `--builds`. Omitting `--approved-source` runs the pair under a private lab name. Use a fresh single-host stack without the runtime-isolation flag for the single C pilot.

CDK creates one fresh host per runtime in the same stack. Each host runs one same-binary control/active pair and publishes one private archive. Wait for all eight `native-qualification/<runtime>/evidence.zip` objects in the `DataBucketName` output. The following commands download the original archives, reproduce the evidence table and tear down the disposable stack. Run from the repository root with the offline Python environment described below.

```sh
BUCKET=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["WindowsAccess120Isolated"]["DataBucketName"])' "$RUN/outputs.json")
EVIDENCE="$RUN/evidence"
aws s3 sync "s3://$BUCKET/native-qualification/" "$EVIDENCE" --region us-west-2
python3 lab-environment/scripts/process-access-120/audit_evtx.py "$EVIDENCE" --summary > "$RUN/results.csv" &&
  (cd lab-environment && npx cdk --app "$RUN/assembly" destroy WindowsAccess120Isolated)
python3 -m unittest discover -s lab-environment/scripts/process-access-120
```

The audit reads each archived `status.txt` and checks the per-runtime `verdict.json` against the EVTX, detector CSV and build and fixture receipts. A single extracted runtime directory can also be re-evaluated with `evaluate.py DIRECTORY docs/windows-rule-selection/amendment-04/implementation-roster.csv`.

Qualification requires the selected rule UUID on the same Event 10 record as the access between the two verified process GUIDs, in their measured direction. A selected alert in the control window or an attributable alert from another sampled or working rule disqualifies the pair. Missing process evidence makes the pair invalid. A positive result supports alarm responsiveness to a local query with these fixture identities. The scope of inference excludes Microsoft component behavior, network-origin execution and exploit detection performance.

## December 3, 2026 trials

The first C diagnostic used a private source path. Each mode produced two attributable ProcessAccess records and zero selected alerts. Independent decoding of the raw EVTX located the query-only access at record 12547 in control and 17542 in active. This verifies that the local target and query were observable when the source predicate was absent. The private evidence archive is `windows-review-2026-12-03/access120-local-pilot/evidence.zip` (SHA-256 `410a36994139e94cf4b3ec511e97687c6b076a38819085d48888bb98c909eb1d`). The original CDK payload, including its collector and binary, is archived beside it (SHA-256 `c00d49199a792b33f4e3ddfb9146f1f377b152388dfe147c4f9ba8ba24744ab9`).

Eight Windows CI jobs built the language and runtime programs at commit `00cc4cc6`. The CDK packager takes the replacement from each runtime's supplemental build directory. All #120 trials use the study's default sensor profile. [Build run 47221379246](https://github.com/bluesentinelsec/telemetry-lab/actions/runs/47221379246)

For an independent decode of the EVTX itself, run the offline audit with a Python environment containing `evtx==0.8.9`. It checks the process identities, file hashes, lineage, Event 10 records and selected detector records against each runtime's verdict. It also identifies the records with query-only access and the subset carrying the selected alert.

```sh
python3 lab-environment/scripts/process-access-120/audit_evtx.py "$EVIDENCE/ucrt"
```

To produce the eight-build table from the eight private archives, use `python3 lab-environment/scripts/process-access-120/audit_evtx.py "$EVIDENCE" --summary`. The command also verifies the source fixture's removal after each build and checks that the detector selected an Event 10 carrying the query-only access mask. Its exit status indicates whether every build met those criteria.

On a separate fresh host, the single C feasibility build used the approved transient source. Control produced two attributable records (12391 and 12394), with zero selected alerts and zero attributable cohort alerts. Active produced two attributable records (16255 and 16259). The unmodified rule alerted on both. The independent EVTX decode identified 16259 as the query-only access. Record 12394 carried the same access mask in control. The source-removal receipt passed. Count this as one passing feasibility pair. Two matching records in one invocation do not constitute two independent trials. The private evidence archive is `windows-review-2026-12-03/access120-positive/evidence.zip` (SHA-256 `3f9033abc279fdef8f281fb34fcbb8d37f6e51c020e64c9b12b7f531655b3f04`). The archived CDK payload SHA-256 is `52b5658503e4d83002da9726ad2c2515e6ff67ced081f10edcdcb3cbd55fc75d`.


The first multi-build host ran the Go-cgo pair successfully. On the next pair, the Go-static file digest at staging matched its CI manifest, but the parent and child process creation records in both modes carried the preceding Go-cgo digest. The identity check rejected this trial. Its evidence is preserved separately in `windows-review-2026-12-03/access120-eight/evidence.zip` (SHA-256 `6efd9c407ded59752385553c104473112af272dbaaadc9c2ecc70ee76851c5bf`). Treat the Go-static result as invalid for attribution. The discrepancy is consistent with stale sensor hash information at a reused path. The cause is unverified. For the qualification run, the existing CDK runtime-isolation mode assigns one CI build to each fresh host and retains both modes of that build on the same host. All eight artifacts and the detector and sensor hashes are the same as in the shared-host attempt.

### Eight isolated builds

All eight builds raised the selected alert on a query-only Event 10, verified against the raw EVTX. Each active invocation generated two attributable records that matched the stock rule. Each control generated the measured process access, zero selected alerts and zero attributable cohort alerts. Count eight paired observations for this one rule. The language and runtime comparisons each use the CI binary identified in that row. [First isolated run, per-build event IDs and archive checksums](isolated-first-run.csv)

The CDK payload SHA-256 was `0d923fef6f4de4ffd96e47a9b17c4ebad932935d4977b4d45bef3acd3a012766`. Each original archive is retained at `windows-review-2026-12-03/access120-isolated/<runtime>/evidence.zip`. Seven hosts confirmed immediate removal of the transient source. For libc++, the removal command returned successfully but its immediate existence check still reported the path present. That row passes the alarm criterion and fails the cleanup criterion. The archive does not establish how long the path remained visible. All eight hosts were subsequently destroyed.

The libc++ repeat uses the exact same CI build, sensor profile and detector. The runner polls for source disappearance for up to 30 seconds after hash-checked removal and records the elapsed wait. To repeat that one pair, pass `--builds "$RUN/builds" --runtime libcxx --approved-source` to the packager and deploy a fresh single-host qualification stack. Keep its separate `native-qualification/evidence.zip`. The repeat payload SHA-256 was `7a127b65a5f9cecfd0537ebb6d7562bb9b7faf23e5276689e1581bc4915dc6c1`.

The libc++ repeat passed. The control's query-only access was record 12596, with zero selected or attributable cohort alerts. The active alerts were 17478 and 17484, including the query-only record 17484. The archived receipt confirms source removal, with a recorded cleanup check of 1 ms. The repeat establishes cleanup on its own host. It leaves the first host's immediate observation intact. Its private archive is `windows-review-2026-12-03/access120-libcxx-repeat/evidence.zip`, SHA-256 `42089e14f63e2d0cd8594fc28f5823557b923596406703bccad2a675fd18e828`.

**Final result.** All eight CI-built configurations qualified. Each active trial produced two attributable selected alerts, including the measured query-only access. Every same-binary control produced query-only access, zero selected alerts, and zero attributable cohort alerts. All eight accepted pairs have affirmative cleanup receipts. The [final evidence table](results.csv) uses the seven accepted first-run archives and the libc++ repeat. The reproducible input layout is `windows-review-2026-12-03/access120-qualified/<runtime>/evidence.zip`. Independent audits of the original and repeated libc++ archives remain reproducible from the [first-run table](isolated-first-run.csv) and the repeat archive named above.
