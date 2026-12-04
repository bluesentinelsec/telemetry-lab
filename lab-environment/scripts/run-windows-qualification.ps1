# Executed on the disposable host with its CDK-assigned instance role.
param([Parameter(Mandatory)][string]$AssetBucket, [Parameter(Mandatory)][string]$AssetKey,
      [Parameter(Mandatory)][string]$OutputBucket, [Parameter(Mandatory)][string]$Region, [string]$Runtime, [switch]$SystemVersionQuery)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$root = 'C:\lab\native-qualification'
[void][IO.Directory]::CreateDirectory($root)
$evidence = "$root/run/evidence"
$status = 'failed'
try {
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
    Expand-Archive "$root/input.zip" "$root/input"
    $argsForRun = @{Payload="$root/input"; Output="$root/run"; DisposableStage=$true}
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
    Compress-Archive "$evidence/*" "$root/evidence.zip"
    $key = if ($Runtime) {"native-qualification/$Runtime/evidence.zip"} else {'native-qualification/evidence.zip'}
    Write-S3Object -BucketName $OutputBucket -Key $key -File "$root/evidence.zip" -Region $Region | Out-Null
}
if ($status -ne 'completed') {throw 'Windows qualification failed; inspect the private evidence archive'}
