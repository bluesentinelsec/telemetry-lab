# Local editor recovery pilot for #103

This feasibility experiment uses a mock editor with two actions. Both launches
register the editor's recovery callback. The parent sends a request through
the child's private working directory. The control closes its mock document
normally. The active raises an unhandled software exception in the editor's own
process. If Windows invokes the callback, the editor saves its PID and a recovery
marker. Each child can access only its own working files through this interface.

Build the payload from a frozen-profile qualification ZIP with the study's
Sysmon and Hayabusa archives. The packager checks all three input digests
and builds the fixture with the x86-64 MinGW-w64 compiler. From this directory:

```sh
python3 package.py "$FROZEN_QUALIFICATION_ZIP" "$PILOT_ZIP"
cd ../..
npx cdk deploy -c region=us-west-2 -c stackName=WindowsLocalRecoveryPilot \
  -c windowsOnly=true -c windowsQualificationOnly=true -c windowsOfflineQualification=true \
  -c windowsAmiId=ami-00ce2b1e465187776 -c qualificationPayload="$PILOT_ZIP" \
  --outputs-file outputs.json
```

Use absolute paths for the ZIPs. The offline host has isolated subnets, with
no internet gateway or NAT. Its S3 endpoint allows reads of the two project
assets and writes to the private evidence prefix. CDK starts collection at boot.
Windows Error Reporting queues reports locally with its UI suppressed.
The collector exports the two launch receipts, markers, operational EVTX and
detector CSV. Its evidence archive contains no crash dump or report queue.

Download and unpack `native-qualification/evidence.zip` from the output bucket
before destroying the stack. On a workstation with the Python `evtx` package,
run `python3 audit.py /path/to/extracted-directory` with the original ZIP in the
same directory. The audit joins the editor's PID, parent PID, image digest and
Sysmon process GUID to its thread events and exact-rule alerts. A registered
callback, a saved document and a matching thread alert are separate observations.
The pilot is outside the four-language implementation count.

[Microsoft application recovery documentation](https://learn.microsoft.com/en-us/windows/win32/recovery/registering-for-application-recovery) · [Microsoft WER settings](https://learn.microsoft.com/en-us/windows/win32/wer/wer-settings)

## Server 2025 observation, December 3

Both editor instances registered a callback. The ordinary close wrote its
expected marker and exited zero. The faulting editor wrote its own PID and the
recovery marker from the registered callback. It exited with status 255.
The original EVTX contained 3,449 events, zero Event 8 records and zero
Sysmon error events. Hayabusa produced zero alerts for the selected rule in
the exported window. This establishes a working application recovery path.
The required remote-thread telemetry was absent, so #103 remains open.

The host had a private IPv4 address only. Inspection of all three live VPC
route tables and the S3 endpoint policy verified that the local VPC and the
restricted S3 gateway were its only routes. The three WER settings were read
back before launching the children. The exported ZIP contained the recorded
evidence files and no crash report or dump. Input SHA-256
`b3da36c4c37bd8b1e064ccbf4904b794792f2f42a4ea6998b25547defff48cab`.
[Receipts, start records, thread counts and evidence hash](observations.json)
