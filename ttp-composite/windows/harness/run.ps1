[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Programs,
    [Parameter(Mandatory)][string]$Output,
    [string[]]$Cases, [string[]]$Modes = @('control','active'), [string]$PlanFile,
    [string]$Hayabusa, [string]$Sysmon = 'C:\lab\sysmon\Sysmon64.exe',
    [string]$Profile = 'C:\lab\sysmon\config.xml', [switch]$ReturnBehaviorFailures, [switch]$DisposableStage
)
$ErrorActionPreference = 'Stop'
function Remove-OwnedFile([string]$path) {
  # Verify the cleanup postcondition: a sensor can delay or veto deletion
  # without Remove-Item raising an exception. Only harness-owned paths enter here.
  $lastError='File still exists after deletion request'
  for($retry=0;$retry -le 100;$retry++) {
    if (!(Test-Path -LiteralPath $path)) { return }
    try { Remove-Item -LiteralPath $path -Force -ErrorAction Stop }
    catch [System.IO.IOException], [System.UnauthorizedAccessException] { $lastError=$_.Exception.Message }
    if (!(Test-Path -LiteralPath $path)) {
      if($retry){@{path=$path;retries=$retry;removed=$true} | ConvertTo-Json -Compress | Add-Content "$Output\cleanup-retries.jsonl"}
      return
    }
    if($retry -lt 100){Start-Sleep -Milliseconds 100}
  }
  @{path=$path;retries=100;removed=$false;error=$lastError} | ConvertTo-Json -Compress | Add-Content "$Output\cleanup-retries.jsonl"
  throw [System.IO.IOException]::new("Cleanup postcondition failed for ${path}: $lastError")
}

$channel = 'Microsoft-Windows-Sysmon/Operational'
$catalog = Get-Content "$PSScriptRoot/selection.json" -Raw | ConvertFrom-Json
if (!$Hayabusa) {
    $Hayabusa = (Get-ChildItem 'C:\lab\hayabusa' -Recurse -Filter 'hayabusa-*-win-x64.exe' | Select-Object -First 1).FullName
}
$hb = (Resolve-Path $Hayabusa).Path
if ((Get-FileHash $hb).Hash -ne $catalog.provenance.executable_sha256) { throw 'Hayabusa binary mismatch' }
if ((Get-FileHash $Sysmon).Hash -ne '83d31f2478dc6716cfdbf69e5c384bf043072b5f0d8d7b2eea365f709fda4352') { throw 'Sysmon binary mismatch' }
$ruleRoot = Join-Path (Split-Path $hb) 'rules'
foreach ($case in $catalog.candidates) {
    if ((Get-FileHash (Join-Path $ruleRoot $case.path)).Hash -ne $case.sha256) {throw "Rule digest mismatch for $($case.rule_id)"}
}
$out = (New-Item -ItemType Directory -Path $Output).FullName
& python "$PSScriptRoot/check_sensor.py" $Sysmon $Profile "$out/sensor.txt"
if ($LASTEXITCODE) {throw 'Running sensor configuration differs'}
if (!$Cases) {$Cases = @($catalog.candidates | Where-Object { !$_.profile -or $_.profile -eq "frozen" } | ForEach-Object case_id)}
$slots = if ($PlanFile) {Get-Content $PlanFile -Raw | ConvertFrom-Json} else {
    foreach ($case in $Cases) {foreach ($mode in $Modes) {@{case_id=$case;mode=$mode}}}
}
. "$PSScriptRoot/qualification-profile.ps1"
$expectedProfile = Get-QualificationProfile @($slots | ForEach-Object { $_.case_id })
if ((Get-FileHash $Profile).Hash -ne $expectedProfile.sha256) {throw 'Collection profile mismatch'}
ConvertTo-Json -InputObject @($slots) | Set-Content "$out/slots.json" -Encoding UTF8
@{slots=@($slots);expected_attempts=@($slots).Count} | ConvertTo-Json -Depth 5 | Set-Content "$out/run-plan.json" -Encoding UTF8
$stage = "C:\Temp\TelemetryLab-$([guid]::NewGuid())"
New-Item -ItemType Directory -Force -Path 'C:\Temp' | Out-Null
New-Item -ItemType Directory -Path $stage | Out-Null
try {
    Copy-Item "$Programs/*" $stage
    $build = Get-Content "$stage/build-manifest.json" -Raw | ConvertFrom-Json
    foreach ($dll in $build.dependent_dlls) {
        if ((Get-FileHash "$stage/$($dll.name)").Hash -ne $dll.sha256) {throw 'Staged runtime DLL mismatch'}
    }
    $low = (Get-WinEvent -LogName $channel -MaxEvents 1).RecordId
    $workspaceArgs = @()
    if ($DisposableStage) {
        $workspaceArgs = @('--disposable-stage')
        @{path=$stage; lifetime='disposable Windows instance'; cleanup='CDK stack teardown'} |
            ConvertTo-Json | Set-Content "$out/stage-lifetime.json" -Encoding UTF8
    }
    & python "$PSScriptRoot/run_native.py" --programs $stage --plan "$out/slots.json" --output "$out/behavior.jsonl" @workspaceArgs
    $nativeExit = $LASTEXITCODE
    $attempts = @(Get-Content "$out/behavior.jsonl" -Encoding UTF8 | ForEach-Object {
        $r = $_ | ConvertFrom-Json
        $r | Add-Member -NotePropertyName process -NotePropertyValue @{pid=$r.pid;start_utc=$r.start_utc;end_utc=$r.end_utc}
        $r | Add-Member -NotePropertyName staged_sha256 -NotePropertyValue $r.executable_sha256
        $r
    })
    ConvertTo-Json -InputObject $attempts -Depth 6 | Set-Content "$out/attempts.json" -Encoding UTF8
    Start-Sleep -Seconds 6
    # Event 6 carries the load time, but Sysmon may publish it after signature
    # processing. Wait for both test-owned paths before exporting this runtime.
    $driverPaths = @($attempts | Where-Object { $_.case_id -in 'driver_temp','driver_name' -and $_.behavior_ok } |
        ForEach-Object { $_.driver_path })
    if ($driverPaths.Count) {
        $timer = [Diagnostics.Stopwatch]::StartNew()
        $missing = $driverPaths
        do {
            try {
                $loads = @(Get-WinEvent -LogName $channel -FilterXPath "*[System[(EventID=6) and (EventRecordID > $low)]]" -ErrorAction Stop)
            } catch {
                if ($_.FullyQualifiedErrorId -notlike 'NoMatchingEventsFound*') { throw }
                $loads = @()
            }
            $observed = foreach ($record in $loads) {
                $xml = [xml]$record.ToXml()
                ($xml.Event.EventData.Data | Where-Object Name -eq 'ImageLoaded').'#text'
            }
            $missing = @($driverPaths | Where-Object { $_ -notin $observed })
            if (!$missing.Count -or $timer.Elapsed.TotalSeconds -ge 120) { break }
            Start-Sleep -Seconds 1
        } while ($true)
        @{expected=$driverPaths; missing=$missing; wait_seconds=$timer.Elapsed.TotalSeconds; limit_seconds=120} |
            ConvertTo-Json | Set-Content "$out/driver-event-drain.json" -Encoding UTF8
    }
    # Event 7 can arrive after the image has been unmapped. Wait on the exact
    # successful readback path before closing this runtime's window.
    foreach ($attempt in @($attempts | Where-Object { $_.case_id -eq 'component_image' -and $_.mode -eq 'active' -and $_.behavior_ok })) {
        $imagePath = $attempt.stdout.Trim()
        if ($imagePath -ne (Join-Path $attempt.attempt_workspace 'component-image-fixture.dll')) {
            throw 'Unexpected component readback path'
        }
        $query = "*[System[(EventID=7) and (EventRecordID > $low)] and EventData[Data[@Name='ImageLoaded']='$imagePath']]"
        $timer = [Diagnostics.Stopwatch]::StartNew()
        do {
            try {
                $record = Get-WinEvent -LogName $channel -FilterXPath $query -MaxEvents 1 -ErrorAction Stop
            } catch {
                if ($_.FullyQualifiedErrorId -notlike 'NoMatchingEventsFound*') {throw}
                $record = $null
            }
            if ($record -or $timer.Elapsed.TotalSeconds -ge 120) {break}
            Start-Sleep -Seconds 1
        } while ($true)
        @{image=$imagePath; observed=[bool]$record; wait_seconds=$timer.Elapsed.TotalSeconds} |
            ConvertTo-Json | Set-Content "$out/component-event-drain.json" -Encoding UTF8
    }
    $high = (Get-WinEvent -LogName $channel -MaxEvents 1).RecordId
    & wevtutil epl $channel "$out/events.evtx" "/q:*[System[EventRecordID > $low and EventRecordID <= $high]]"
    if ($LASTEXITCODE) {throw 'Sysmon event export failed'}
    $events = @(Get-WinEvent -Path "$out/events.evtx" -Oldest | ForEach-Object {
        $event = $_
        $xml = [xml]$event.ToXml()
        $fields = @{}
        foreach ($f in $xml.Event.EventData.Data) {
            if ($f.Name -in 'Image','ProcessId','SourceProcessId','SourceProcessGuid','SourceImage','TargetImage','TargetProcessId','TargetProcessGuid','StartFunction','ParentProcessGuid','ProcessGuid','ParentImage','CommandLine','User','LogonId',
                            'DestinationIp','DestinationPort','DestinationHostname','Initiated','ImageLoaded','Device','Name','Type','Operation','Destination','UtcTime','Hash','Hashes','TargetObject','Details','TargetFilename','CreationUtcTime') {
                $fields[$f.Name] = [string]$f.'#text'
            }
        }
        @{event_id=$event.Id;record_id=$event.RecordId;time_utc=$event.TimeCreated.ToUniversalTime().ToString('o');fields=$fields}
    })
    ConvertTo-Json -InputObject $events -Depth 5 -Compress | Set-Content "$out/events.json" -Encoding UTF8
    $first = (Get-WinEvent -LogName $channel -MaxEvents 1 -Oldest).RecordId
    @{start_record=$low;end_record=$high;log_overwritten=($first -gt $low+1);sysmon_service=(Get-Service Sysmon64).Status.ToString();
      error_events=@($events | Where-Object {$_.event_id -in 4,16,255})} | ConvertTo-Json -Depth 6 | Set-Content "$out/health.json" -Encoding UTF8
    Copy-Item "$stage/build-manifest.json" $out
    @{runtime=$build.runtime;os_build=[Environment]::OSVersion.Version.ToString();sysmon_sha256=(Get-FileHash $Sysmon).Hash;
      config_sha256=(Get-FileHash $Profile).Hash;hayabusa_sha256=(Get-FileHash $hb).Hash} | ConvertTo-Json | Set-Content "$out/inventory.json" -Encoding UTF8
    Push-Location (Split-Path $hb)
    try {
        & $hb dfir-timeline -f "$out/events.evtx" -o "$out/alerts.csv" -m low -p all-field-info --no-wizard > "$out/detector.log"
        [IO.File]::WriteAllText("$out/detector-exit.txt", [string]$LASTEXITCODE)
        if ($LASTEXITCODE) {throw 'Hayabusa evaluation failed'}
    } finally {Pop-Location}
    if ($nativeExit -and !$ReturnBehaviorFailures) {throw 'Native behavior failures recorded'}
} finally {
    if ($DisposableStage -and $env:TELEMETRY_STUDY_PROFILE) {
        # Exported capture data and per-trial fixture evidence stay intact. Release only the
        # ordinary build files this invocation copied into its own newly created directory.
        foreach ($source in (Get-ChildItem -LiteralPath $Programs -File)) {
            $copy = Join-Path $stage $source.Name
            if (Test-Path -LiteralPath $copy) {Remove-OwnedFile $copy}
        }
    }
    if (!$DisposableStage) {
        try {
            Get-ChildItem -LiteralPath $stage -File -Recurse | ForEach-Object {Remove-OwnedFile $_.FullName}
            Remove-Item -LiteralPath $stage -Recurse -Force
        } catch {
            $_ | Out-String | Set-Content "$out/cleanup-error.txt"
            throw
        }
    }
}
