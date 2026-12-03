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
cd ../../..
cd lab-environment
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
