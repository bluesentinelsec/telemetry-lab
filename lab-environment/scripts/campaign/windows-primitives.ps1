# Hands-off Windows campaign tail. The single-host queue (a SYSTEM scheduled task) runs this on
# every pass, after the administrator and version-query composite phases. It does nothing until both
# composite phases have published terminal receipts for the current generation; then it
# runs the TTP primitives to the requested accepted repetitions, archives the evidence to
# the permanent bucket, publishes a done receipt and optionally stops the instance once.
param([Parameter(Mandatory)][string]$Config,
      [Parameter(Mandatory)][ValidatePattern('^[a-f0-9]{24}$')][string]$StudyId,
      # Host pool: this host's evidence folder, recorded id, repetitions and seed.
      [ValidatePattern('^[a-z0-9/-]+$')][string]$HostPath = 'windows',
      [ValidatePattern('^[a-z0-9-]+$')][string]$HostId = 'windows',
      [int]$Repetitions = 0,
      [long]$Seed = -1)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$c = Get-Content -LiteralPath $Config -Raw | ConvertFrom-Json
$study = "C:\lab\s-$StudyId"
$root = 'C:\lab\campaign'
$prefix = "$($c.prefix)/$HostPath"
$repetitions = if ($Repetitions -gt 0) {$Repetitions} else {[int]$c.repetitions}
$seed = if ($Seed -ge 0) {$Seed} else {[long]$c.seed}
$publish = @{BucketName = $c.bucket; Region = $c.region}
$maxPasses = 3
# A generation that finishes with unresolved work is retried after a reboot, as `campaign.py resume`
# does, up to this many generations in all. Later generations reuse every accepted measurement.
$maxGenerations = if ($c.max_generations) {[int]$c.max_generations} else {3}
foreach ($dir in 'state', 'logs', 'evidence') {[void][IO.Directory]::CreateDirectory("$root\$dir")}
Set-Location $root
function Log([string]$Message) {
    Add-Content -LiteralPath "$root\logs\queue.log" -Value "$((Get-Date).ToUniversalTime().ToString('s'))Z $Message" -Encoding UTF8
}
function Upload([string]$File, [string]$Key) {
    Write-S3Object @publish -Key "$prefix/$Key" -File $File | Out-Null
    $remote = (Get-S3ObjectMetadata @publish -Key "$prefix/$Key").ContentLength
    if ($remote -ne (Get-Item -LiteralPath $File).Length) {throw "Archive size mismatch for $Key"}
}
$generationFile = "$study\generation.txt"
if (!(Test-Path $generationFile)) {return}
$generation = [int](Get-Content $generationFile)
$admin = "$study\admin-$generation.json"
$version = "$study\version-$generation.json"
if (!(Test-Path $admin) -or !(Test-Path $version)) {return}  # composite phases still running

$python = "$root\python\python.exe"
function Publish-Status([string]$Phase) {
    # Composite receipts travel with the status so one object describes the whole host.
    $extra = @{composites = @{generation = $generation
                              admin = (Get-Content $admin -Raw | ConvertFrom-Json)
                              version = (Get-Content $version -Raw | ConvertFrom-Json)}}
    $extra.extra_complete = [bool]($extra.composites.admin.complete -and $extra.composites.version.complete)
    $extra | ConvertTo-Json -Depth 8 | Set-Content "$root\extra.json" -Encoding UTF8
    try {
        & $python -B "$root\campaign_status.py" windows $root $Phase --cohorts primitives --extra "$root\extra.json" --output "$root\status.json"
        if ($LASTEXITCODE -eq 0) {Write-S3Object @publish -Key "$prefix/status.json" -File "$root\status.json" | Out-Null}
    } catch {Log "Status publication failed: $($_.Exception.Message)"}
}
try {
    if (!(Test-Path 'state\started')) {(Get-Date).ToUniversalTime().ToString('s') + 'Z' | Set-Content 'state\started'}
    Remove-Item 'state\error' -ErrorAction SilentlyContinue
    if (!(Test-Path 'state\staged')) {
        Log "Staging $($c.windows.key)"
        Read-S3Object @publish -Key $c.windows.key -File "$root\bundle.zip" | Out-Null
        if ((Get-FileHash "$root\bundle.zip").Hash -ne $c.windows.sha256) {throw 'Release bundle digest mismatch'}
        Remove-Item -Recurse -Force "$root\release", "$root\python" -ErrorAction SilentlyContinue
        [void][IO.Directory]::CreateDirectory("$root\release")
        & tar.exe -xf "$root\bundle.zip" -C "$root\release"
        if ($LASTEXITCODE) {throw 'Bundle extraction failed'}
        # The pinned embedded Python arrives with the composite study payload.
        Expand-Archive "$study\input\standard\python.zip" "$root\python" -Force
        Copy-Item (Join-Path $PSScriptRoot 'campaign_status.py') "$root\campaign_status.py" -Force
        $bundle = (Get-ChildItem "$root\release" -Directory -Filter 'telemetry-lab-*-windows' | Select-Object -First 1).FullName
        if (!$bundle) {throw 'Bundle has no telemetry-lab-*-windows directory'}
        $pth = Get-ChildItem "$root\python" -Filter 'python*._pth' | Select-Object -First 1
        Add-Content -LiteralPath $pth.FullName -Value "$bundle\experiment" -Encoding ascii
        & powershell.exe -NoProfile -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'inventory-windows.ps1') `
            -Output "$root\inventory.json" -Bundle $bundle -Archive "$root\bundle.zip" *> "$root\logs\inventory.log"
        if (!(Test-Path "$root\inventory.json")) {throw 'Host inventory failed'}
        $bundle | Set-Content 'state\staged'
    }
    $bundle = (Get-Content 'state\staged').Trim()
    $out = "$root\evidence\primitives"
    if (!(Test-Path 'state\primitives.done')) {
        Publish-Status primitives
        for ($pass = 1; $pass -le $maxPasses; $pass++) {
            $runnerArgs = @('-B', "$bundle\experiment\run.py", $bundle, $out, '--cohort', 'primitives',
                            '--repetitions', "$repetitions", '--seed', "$seed", '--host-id', $HostId,
                            '--inventory', "$root\inventory.json")
            if (Test-Path "$out\plan.json") {$runnerArgs += '--resume'}
            New-Item -ItemType File "state\primitives.pass-$((Get-Date).ToUniversalTime().ToString('yyyyMMddTHHmmssZ'))" | Out-Null
            Log "primitives pass $pass"
            $quoted = $runnerArgs | ForEach-Object {if ($_ -match '\s') {'"' + $_ + '"'} else {$_}}
            $proc = Start-Process -FilePath $python -ArgumentList $quoted -NoNewWindow -PassThru `
                -RedirectStandardOutput "$root\logs\primitives-pass$pass.out" -RedirectStandardError "$root\logs\primitives-pass$pass.err"
            [void]$proc.Handle  # Own the handle so Windows PowerShell 5.1 reports the exit code.
            while (!$proc.WaitForExit(300000)) {Publish-Status primitives}
            if (!(Test-Path "$out\summary.json")) {throw "Primitive runner exited $($proc.ExitCode) without a summary"}
            $summary = Get-Content "$out\summary.json" -Raw | ConvertFrom-Json
            if ($summary.complete) {break}
            if ($summary.aborted) {Log "primitives aborted: $($summary.aborted); not retrying automatically"; break}
        }
        Publish-Status archiving
        Get-Content "$root\logs\primitives-pass*.out", "$root\logs\primitives-pass*.err" | Set-Content "$root\logs\primitives.log" -Encoding UTF8
        & tar.exe -czf "$root\primitives.tgz" -C $root 'evidence/primitives' 'logs/primitives.log'
        if ($LASTEXITCODE) {throw 'Primitive evidence archive failed'}
        $sha = (Get-FileHash "$root\primitives.tgz").Hash.ToLowerInvariant()
        "$sha  raw.tgz" | Set-Content "$root\primitives.tgz.sha256" -Encoding ascii
        Upload "$root\primitives.tgz" 'primitives/raw.tgz'
        Upload "$root\primitives.tgz.sha256" 'primitives/raw.tgz.sha256'
        Upload "$out\summary.json" 'primitives/summary.json'
        Upload "$root\logs\primitives.log" 'primitives/runner.log'
        Upload "$root\inventory.json" 'setup/inventory.json'
        Remove-Item "$root\primitives.tgz"
        New-Item -ItemType File 'state\primitives.done' | Out-Null
    }
    Publish-Status done
    if (!(Get-Content "$root\status.json" -Raw | ConvertFrom-Json).complete -and $generation -lt $maxGenerations) {
        # Unresolved slots have so far been a sensor fault that a reboot clears (Sysmon reporting a
        # WMI consumer as a stale filter). Reopen incomplete primitives, advance the generation and
        # ask the queue, which owns every reboot, to restart the computer.
        $summary = "$out\summary.json"
        if ((Test-Path $summary) -and !((Get-Content $summary -Raw | ConvertFrom-Json).complete)) {
            Remove-Item 'state\primitives.done' -ErrorAction SilentlyContinue
        }
        Publish-Status retrying
        Set-Content $generationFile ($generation + 1)
        $boot = (Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-Kernel-General'; Id=12} -MaxEvents 1).RecordId
        "$boot" | Set-Content 'state\retry-boot.txt'
        Log "Generation $generation finished with unresolved work; retrying it in generation $($generation + 1) after a reboot"
        Upload "$root\logs\queue.log" 'queue.log'
        return
    }
    Copy-Item "$root\status.json" "$root\done-$generation.json" -Force
    Upload "$root\done-$generation.json" 'done.json'
    Log "Campaign queue finished for generation $generation"
    $stop = $c.stop_when_done -and !(Test-Path "state\stopped-$generation")
    if ($stop) {
        New-Item -ItemType File "state\stopped-$generation" | Out-Null
        Log 'Stopping this instance; the stack and its volumes remain until you destroy them'
    }
    # Upload the queue log last so the archived copy is complete.
    Upload "$root\logs\queue.log" 'queue.log'
    if ($stop) {Stop-Computer -Force}
} catch {
    $_.Exception.Message | Set-Content 'state\error'
    Log "ERROR: $($_.Exception.Message)"
    Publish-Status failed
    throw
}
