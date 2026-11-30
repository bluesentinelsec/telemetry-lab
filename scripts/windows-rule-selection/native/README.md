# Native Windows draw cases

Builds use the two repository configurations per language. Each configuration produces a probe executable. The runner fixes the operation and its inputs from the coverage contract and supplies the same binary for active and control runs. Each invocation is a fresh process with a fresh fixture. Source/destination preparation, byte comparison and cleanup run outside the measured process. The binary path, hash, PID, UTC time window, mode, rule ID and behavior receipt are retained as JSON Lines. The runner records a failed fixture or occupied mandatory path and returns a failing status.

Download a build from the Windows draw behavior workflow, then run on a Windows host with Python 3.12. Keep the bundled runtime DLLs beside the executable.

```powershell
python scripts/windows-rule-selection/native/run_native.py --program .\draw-build\probe.exe --output receipts.jsonl
```

Use repeatable `--case` and `--mode` arguments for a subset. The output must be a new file. A passing receipt establishes an observable behavior or its corresponding control. Detector qualification requires a separate attributed capture on the study's instrumented host.
