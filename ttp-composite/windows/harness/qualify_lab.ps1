# Run from an extracted lab payload containing harness, builds, detector.zip, python.zip and config.xml.
[CmdletBinding()]
param([Parameter(Mandatory)][string]$Payload, [Parameter(Mandatory)][string]$Output, [string[]]$Cases, [switch]$DisposableStage, [string]$Runtime, [switch]$Resume, [string]$StudyTools)
$ErrorActionPreference = 'Stop'
$payloadPath = (Resolve-Path $Payload).Path
$catalog = Get-Content "$payloadPath/harness/selection.json" -Raw | ConvertFrom-Json
$fullDraw = !$Cases
if ($fullDraw) {
    # Canonical amended draw: lowercase IDs, ordinal order, one LF per ID.
    [string[]]$ids = @($catalog.candidates | ForEach-Object { $_.rule_id.ToLowerInvariant() })
    [Array]::Sort($ids, [StringComparer]::Ordinal)
    $bytes = [Text.Encoding]::ASCII.GetBytes(($ids -join "`n") + "`n")
    $hash = [Security.Cryptography.SHA256]::Create()
    try { $digest = [BitConverter]::ToString($hash.ComputeHash($bytes)).Replace('-', '').ToLowerInvariant() }
    finally { $hash.Dispose() }
    if ($ids.Count -ne 56 -or $digest -ne '63bb606e1da3b35dc118b0da5a00058f6d77b73484e848cf52afcab5c56f2ccc') {
        throw "Full run requires the 56 amended rule IDs. The implementation catalog has $($ids.Count). Supply an explicit case list for a partial run."
    }
    $Cases = @($catalog.candidates.case_id)
}
$supplemental = 'blocked_executable' -in $Cases
if ($supplemental -and ($Cases.Count -ne 1 -or $Runtime)) {
    throw 'The supplemental executable case requires a dedicated eight-build run'
}
if (!$supplemental -and (@($Cases | Select-Object -Unique).Count -ne $Cases.Count -or @($Cases | Where-Object {$_ -notin $catalog.candidates.case_id}).Count)) {
    throw 'Unknown or duplicate case in requested qualification'
}
. "$PSScriptRoot/qualification-profile.ps1"
$profile = Get-QualificationProfile $Cases
if ((Get-FileHash "$payloadPath/config.xml").Hash -ne $profile.sha256) {throw 'Unexpected qualification profile'}
$out = (New-Item -ItemType Directory -Force:$Resume -Path $Output).FullName
if ((Get-FileHash "$payloadPath/detector.zip").Hash -ne '4d304cc5baaa750ed08cc24b7b89c58ea058740c7e344502d7b82554637543a8') {throw 'Hayabusa archive mismatch'}
if ($StudyTools) {
    # The campaign host installs the pinned tools once and verifies the active profile before each block.
    $env:Path = "$StudyTools/python;$env:Path"
    $sys = 'C:\lab\sysmon\Sysmon64.exe'
    $hb = "$StudyTools/detector/hayabusa-4.1.0-win-x64.exe"
    & python "$PSScriptRoot/check_sensor.py" $sys "$payloadPath/config.xml" "$out/sensor-state.txt"
    if ($LASTEXITCODE) {throw 'Unexpected active study sensor policy'}
} else {
if (!$Resume) {Expand-Archive "$payloadPath/detector.zip" "$out/detector"}
if ((Get-FileHash "$payloadPath/python.zip").Hash -ne '4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3') {throw 'Python 3.12.10 embedded archive mismatch'}
if (!$Resume) {
Expand-Archive "$payloadPath/python.zip" "$out/python"
Add-Content "$out/python/python312._pth" "$payloadPath/harness" -Encoding ascii
}
$env:Path = "$out/python;$env:Path"
$sysDir = 'C:\lab\sysmon'
if (!$Resume) {
New-Item -Type Directory $sysDir | Out-Null
$sysmonArchive = "$payloadPath/sysmon.zip"
if (!(Test-Path $sysmonArchive)) {
    $sysmonArchive = "$out/sysmon.zip"
    Invoke-WebRequest -UseBasicParsing https://download.sysinternals.com/files/Sysmon.zip -OutFile $sysmonArchive
}
Expand-Archive $sysmonArchive $sysDir
}
$sys = "$sysDir/Sysmon64.exe"
if ((Get-FileHash $sys).Hash -ne '83d31f2478dc6716cfdbf69e5c384bf043072b5f0d8d7b2eea365f709fda4352') {throw 'Sysmon build mismatch'}
if (!$Resume) {
Copy-Item "$payloadPath/config.xml" "$sysDir/config.xml"
& $sys -accepteula -i "$sysDir/config.xml"
if ($LASTEXITCODE) {throw 'Sysmon installation failed'}
$hostsFile = "$env:SystemRoot/System32/drivers/etc/hosts"
Add-Content -Encoding ascii $hostsFile "`n127.0.0.42 katz-panel.com.localhost _ldap.fixture.localhost"
Clear-DnsClientCache
Start-Sleep -Seconds 5
} else {
    & python "$PSScriptRoot/check_sensor.py" $sys "$payloadPath/config.xml" "$out/resume-sensor.txt"
    if ($LASTEXITCODE) {throw 'Installed sensor profile differs from original payload'}
}
$hb = "$out/detector/hayabusa-4.1.0-win-x64.exe"
}
. "$PSScriptRoot/qualification-trials.ps1"
if ($supplemental) {
    $results = New-Item -ItemType Directory -Force:$Resume "$out/evidence"
    Invoke-QualificationTrials $payloadPath $results.FullName $Runtime {
        param($folder)
        if (!(Test-Path "$payloadPath/repetitions.json")) {
            & "$PSScriptRoot/qualify-blocked-executable.ps1" -Payload $payloadPath -Evidence $folder -Sensor $sys -Detector $hb
            return
        }
        $slots = @('active','control' | ForEach-Object {@{case_id='blocked_executable'; mode=$_}})
        $incomplete = $false
        foreach ($buildName in 'msvcrt','ucrt','libcxx','libstdcxx','go-static','go-cgo','rust-msvc-static','rust-msvc-dynamic') {
            try {
                Invoke-MeasurementRounds "$folder/$buildName" $slots $buildName {
                    param($capture, $plan)
                    [void][IO.Directory]::CreateDirectory($capture)
                    & "$PSScriptRoot/qualify-blocked-executable.ps1" -Payload $payloadPath -Evidence $capture -Sensor $sys -Detector $hb -BuildName $buildName -Plan $plan | Out-Host
                    $measured = Get-Content "$capture/results.json" -Raw | ConvertFrom-Json
                    $rows = @(foreach ($r in $measured) {
                        $fired = $r.selected_alert_records.Count -gt 0
                        $outcome = if ($r.mode -eq 'active') {if ($fired) {'alert'} else {'valid-miss'}}
                                   else {if ($fired) {'control-failed'} else {'control-pass'}}
                        [pscustomobject]@{runtime=$buildName; mode=$r.mode; case_id='blocked_executable';
                            rule_id='5dd9120c-635f-ace4-6acf-d10a14229f19'; valid=$r.valid; outcome=$outcome}
                    })
                    @{complete=$true; healthy=$true; attempts=$rows}
                }
            } catch {
                if (!$_.Exception.Data.Contains('unresolvedSlots')) {throw}
                $incomplete = $true
            }
        }
        if ($incomplete) {
            $err = [InvalidOperationException]::new('Supplemental measurements unresolved')
            $err.Data.Add('unresolvedSlots', $true)
            throw $err
        }
    }
    return
}
$builds = @(Get-ChildItem "$payloadPath/builds" -Directory)
if ($builds.Count -ne 8) {throw 'Expected eight runtime build artifacts'}
if ($Runtime) {
    if ($fullDraw) {throw 'Partitioned qualification requires an explicit case list'}
    $builds = @($builds | Where-Object {
        (Get-Content "$($_.FullName)/coverage/build-manifest.json" -Raw | ConvertFrom-Json).runtime -eq $Runtime
    })
    if ($builds.Count -ne 1) {throw 'Expected one manifest matching the assigned runtime'}
    if ('retained_marker' -in $Cases -and !(Test-Path "$payloadPath/retained-template.json")) {
        throw 'Runtime-isolated marker measurement requires the common compiled fixture'
    }
}
if ('retained_marker' -in $Cases -and (Test-Path "$payloadPath/retained-template.json")) {
    $receipt = Get-Content "$payloadPath/retained-template.json" -Raw | ConvertFrom-Json
    if ((Get-FileHash "$payloadPath/retained-template.exe").Hash -ne $receipt.sha256) {throw 'Common marker template digest mismatch'}
    Copy-Item -LiteralPath "$payloadPath/retained-template.exe" -Destination 'C:\lab\study-probes\RetainedMarker.template.exe' -Force
    $receipt.sha256 | Set-Content -Encoding ascii 'C:\lab\study-probes\retained.sha256'
}
# A resumed block (after a reboot mid-repetition) reuses its evidence folder and receipts.
$results = New-Item -Type Directory -Force:$Resume "$out/evidence"
@{
    sensor_profile = $profile.name
    profile_sha256 = $profile.sha256
    assigned_runtime = $Runtime
    requested_as_full_draw = $fullDraw
    draw_size = 56
    catalog_size = $catalog.candidates.Count
    selected = @($catalog.candidates | Where-Object {$_.case_id -in $Cases} | Select-Object case_id, rule_id)
    planned_attempts = $Cases.Count * $builds.Count * 2
} | ConvertTo-Json -Depth 4 | Set-Content "$out/evidence/scope.json" -Encoding UTF8
if ('component_image' -in $Cases -and (Test-Path "$payloadPath/fixtures/comsvcs.dll")) {
    $digest = '0b1990ca82e3df88ab60bd349d41a1794c4c5a5195324f1aac80e721678b1ab3'
    $source = "$payloadPath/fixtures/comsvcs.dll"
    if ((Get-FileHash -LiteralPath $source).Hash -ne $digest) {throw 'Component asset digest mismatch'}
    $fixture = Join-Path $env:ProgramFiles 'TelemetryLabComponents'
    [void][IO.Directory]::CreateDirectory($fixture)
    $image = Join-Path $fixture 'comsvcs.dll'
    Copy-Item -LiteralPath $source -Destination $image -Force
    if ((Get-FileHash -LiteralPath $image).Hash -ne $digest) {throw 'Staged component digest mismatch'}
    @{sha256=$digest; staged_path=$image; source='Microsoft Windows Server Core 10.0.17763.1697 AMD64'} |
        ConvertTo-Json | Set-Content "$out/evidence/component-image.json" -Encoding UTF8
    & "$PSScriptRoot/confirm-component-image.ps1" -Image $image -Evidence "$out/evidence/component-readiness.json"
}
Invoke-QualificationTrials $payloadPath $results.FullName $Runtime {
    param($folder)
    $failures = @()
    foreach ($build in $builds) {
        $destination = Join-Path $folder $build.Name
        if (Test-Path "$payloadPath/repetitions.json") {
            Invoke-RepeatedRuntime "$payloadPath/harness" "$($build.FullName)/coverage" $destination $hb $Cases $DisposableStage
            continue
        }
        try {
            & "$payloadPath/harness/run.ps1" -Programs "$($build.FullName)/coverage" -Output $destination -Hayabusa $hb -Cases $Cases -DisposableStage:$DisposableStage
        } catch {
            $failures += "$($build.Name) $_"
        }
        # A staging cleanup error can occur after collection and detector evaluation.
        # Preserve both the qualification rows and the original run failure.
        if (Test-Path "$destination/detector-exit.txt") {
            try {
                & python "$payloadPath/harness/check_results.py" $destination @Cases
                if ($LASTEXITCODE) {throw 'Invalid qualification observations'}
            } catch {
                $failures += "$($build.Name) $_"
            }
        } else {
            $failures += "$($build.Name) missing detector output"
        }
    }
    if ($failures.Count) {throw ($failures -join "`n")}
}
