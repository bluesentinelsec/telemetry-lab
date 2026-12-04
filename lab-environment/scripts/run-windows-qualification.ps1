# Executed on the disposable host with its CDK-assigned instance role.
param([Parameter(Mandatory)][string]$AssetBucket, [Parameter(Mandatory)][string]$AssetKey,
      [Parameter(Mandatory)][string]$OutputBucket, [Parameter(Mandatory)][string]$Region, [string]$Runtime, [switch]$SystemVersionQuery, [switch]$Resume)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$root = 'C:\lab\native-qualification'
[void][IO.Directory]::CreateDirectory($root)
$evidence = "$root/run/evidence"
$lock = [Threading.Mutex]::new($false, 'Global\TelemetryLabWindowsQualification')
try {$owned = $lock.WaitOne(0)} catch [Threading.AbandonedMutexException] {$owned = $true}
if (!$owned) {$lock.Dispose(); throw 'A qualification is already running on this host'}
$status = 'failed'
try {
    if (!$Resume) {
        $invocation = @{AssetBucket=$AssetBucket; AssetKey=$AssetKey; OutputBucket=$OutputBucket; Region=$Region}
        if ($Runtime) {$invocation.Runtime=$Runtime}
        if ($SystemVersionQuery) {$invocation.SystemVersionQuery=$true}
        $invocation | Export-Clixml "$root/assignment.xml"
    }
    $deadline = (Get-Date).AddMinutes(4)
    do {
        try {
            Read-S3Object -BucketName $AssetBucket -Key $AssetKey -File "$root/input.zip" -Region $Region | Out-Null
            break
        } catch {
            if ((Get-Date) -ge $deadline) {throw}
            Start-Sleep -Seconds 5
        }
    } while ($true)
    $hash = (Get-FileHash "$root/input.zip").Hash
    if ($Resume) {
        if (!(Test-Path "$root/payload.sha256") -or (Get-Content "$root/payload.sha256") -ne $hash) {
            throw 'Resume requires the original CDK payload'
        }
    } else {
        Expand-Archive "$root/input.zip" "$root/input"
        $hash | Set-Content "$root/payload.sha256"
    }
    $argsForRun = @{Payload="$root/input"; Output="$root/run"; DisposableStage=$true}
    if ($Resume) {$argsForRun.Resume=$true}
    if ($Runtime) {$argsForRun.Runtime = $Runtime}
    if (Test-Path "$root/input/cases.json") {
        $cases = Get-Content "$root/input/cases.json" -Raw | ConvertFrom-Json
        if (!$cases.Count) {throw 'Empty qualification case list'}
        $argsForRun.Cases = @($cases)
    }
    if ($SystemVersionQuery) {
        if (@($argsForRun.Cases).Count -ne 1 -or $argsForRun.Cases[0] -ne 'inherited_shell') {
            throw 'The SYSTEM version-query host requires the dedicated inherited_shell payload'
        }
        $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
        if (!$identity.IsSystem) {throw 'EC2Launch did not supply LocalSystem for the version query'}
    }
    $env:TELEMETRY_RESULTS_BUCKET = $OutputBucket
    $env:TELEMETRY_RESULTS_REGION = $Region
    & "$root/input/harness/qualify_lab.ps1" @argsForRun
    $status = 'completed'
} catch {
    [void][IO.Directory]::CreateDirectory($evidence)
    $_ | Out-String | Set-Content "$evidence/qualification-error.txt" -Encoding UTF8
} finally {
    [void][IO.Directory]::CreateDirectory($evidence)
    foreach ($fixture in @('keepass-mock', 'print-worker-mock', 'excel-mock', 'defaultpack-mock')) {
        $provenance = "C:/lab/fixtures/$fixture/provenance.json"
        if (Test-Path $provenance) {Copy-Item $provenance "$evidence/$fixture-provenance.json"}
    }
    [IO.File]::WriteAllText("$evidence/status.txt", $status)
    Compress-Archive "$evidence/*" "$root/evidence.zip" -Force
    $key = if ($Runtime) {"native-qualification/$Runtime/evidence.zip"} else {'native-qualification/evidence.zip'}
    Write-S3Object -BucketName $OutputBucket -Key $key -File "$root/evidence.zip" -Region $Region | Out-Null
}
$lock.ReleaseMutex()
$lock.Dispose()
if ($status -ne 'completed') {throw 'Windows qualification failed; inspect the private evidence archive'}
