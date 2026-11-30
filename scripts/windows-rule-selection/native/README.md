# Native Windows draw cases

Builds use the two repository configurations per language. Each configuration produces a probe executable. The runner fixes the operation and its inputs from the coverage contract and supplies the same binary for active and control runs. Each invocation is a fresh process with a fresh fixture. Source/destination preparation, byte comparison and cleanup run outside the measured process. The binary path, hash, PID, UTC time window, mode, rule ID and behavior receipt are retained as JSON Lines. The runner records a failed fixture or occupied mandatory path and returns a failing status.

Download a build from the Windows draw behavior workflow, then run on a Windows host with Python 3.12. Keep the bundled runtime DLLs beside the executable.

```powershell
python scripts/windows-rule-selection/native/run_native.py --program .\draw-build\probe.exe --output receipts.jsonl
```

Use repeatable `--case` and `--mode` arguments for a subset. The output must be a new file. A passing receipt establishes an observable behavior or its corresponding control. Detector qualification requires a separate attributed capture on the study's instrumented host.

## Operating-system event fixtures

The measured process resolves two reserved names. Map both names to 127.0.0.42 in the disposable host's local resolver before running DNS cases. The names are `katz-panel.com.localhost` and `_ldap.fixture.localhost`. The captured address must match. A resolver failure or unavailable system DLL is recorded as a behavior failure.

Registry values exist only under a fresh per-attempt HKCU subtree. The runner independently reads the value and type. A separate pipe client verifies a per-attempt challenge after the measured process acquires an exclusive local pipe. The library case loads the system copy of vss_ps.dll, reports the mapped module path and releases the handle. C and C++ share Win32 calls for operations that lack a language library interface. The Go and Rust DNS cases use their standard resolver interfaces.

## Live qualification

The Windows draw workflow also runs all eight builds serially on one disposable Windows Server 2025 host with the pinned Sysmon 15.22 executable, study profile and Hayabusa 4.1.0 archive. Each native case receives one active and one control observation per configuration. Qualification checks process identity, hash, creation and termination, sensor health and exact target-rule attribution. A successful behavior with healthy collection and zero attributable target matches is retained. The `windows-draw-qualification` artifact includes raw probe EVTX, the time and record window, join fields, detector output and per-attempt receipts. Capture is restricted to the measured image, with separate PID checks for ambiguous network attribution. These native cases do not rely on descendant processes.
