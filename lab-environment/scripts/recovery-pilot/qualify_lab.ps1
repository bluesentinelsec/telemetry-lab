param([string]$Payload, [string]$Output, [switch]$DisposableStage)
$ErrorActionPreference = 'Stop'
$evidence = (New-Item -ItemType Directory "$Output/evidence" -Force).FullName
Start-Transcript "$evidence/pilot.txt"
$channel = 'Microsoft-Windows-Sysmon/Operational'
try {
    $wer = 'HKLM:\SOFTWARE\Microsoft\Windows\Windows Error Reporting'
    [void](New-Item -Path $wer -Force)
    foreach ($setting in 'ForceQueue','DontShowUI','DontSendAdditionalData') {
        New-ItemProperty $wer $setting -PropertyType DWord -Value 1 -Force | Out-Null
        if ((Get-ItemPropertyValue $wer $setting) -ne 1) {throw "WER setting failed: $setting"}
    }
    Get-ItemProperty $wer | Select-Object ForceQueue,DontShowUI,DontSendAdditionalData |
        ConvertTo-Json | Set-Content "$evidence/wer-settings.json"
    foreach ($name in 'sysmon','detector') {Expand-Archive "$Payload/$name.zip" "$Output/$name"}
    & "$Output/sysmon/Sysmon64.exe" -accepteula -i "$Payload/config.xml"
    if ($LASTEXITCODE) {throw 'Unable to install sensor'}
    & "$Output/sysmon/Sysmon64.exe" -c | Out-File "$evidence/live-config.txt"
    $editor = (Resolve-Path "$Payload/notepad.exe").Path
    (Get-FileHash $editor).Hash | Set-Content "$evidence/editor-sha256.txt"
    Start-Sleep 4
    $low = (Get-WinEvent -LogName $channel -MaxEvents 1).RecordId
    try {
        foreach ($mode in 'close','recover') {
            $work = (New-Item -Type Directory "$evidence/$mode").FullName
            $child = Start-Process -FilePath $editor -WorkingDirectory $work -PassThru
            try {
                $deadline = (Get-Date).AddSeconds(15)
                while (!(Test-Path "$work/ready.txt") -and (Get-Date) -lt $deadline -and !$child.HasExited) {Start-Sleep -Milliseconds 100}
                if ((Get-Content "$work/ready.txt") -ne "$($child.Id) registered") {throw 'Child registration failed'}
                $mode | Set-Content -Encoding ASCII "$work/request.tmp"
                Move-Item "$work/request.tmp" "$work/request.txt"
                $finished = $child.WaitForExit(120000)
                $exitCode = if ($finished) {$child.ExitCode} else {$null}
                @{parent=$PID; child=$child.Id; image=$editor; mode=$mode; finished=$finished; exit_code=$exitCode} |
                    ConvertTo-Json | Set-Content "$work/launch.json"
            } finally {
                if (!$child.HasExited) {$child.Kill(); $child.WaitForExit()}
                $child.Dispose()
            }
        }
    } finally {
        Start-Sleep 12
        & wevtutil epl $channel "$evidence/events.evtx" "/q:*[System[EventRecordID > $low]]"
        if ($LASTEXITCODE) {throw 'Raw event export failed'}
        Push-Location "$Output/detector"
        try {
            & '.\hayabusa-4.1.0-win-x64.exe' dfir-timeline -f "$evidence/events.evtx" -o "$evidence/alerts.csv" -m low -p all-field-info --no-wizard > "$evidence/detector.log"
            if ($LASTEXITCODE) {throw 'Detector run failed'}
        } finally {Pop-Location}
    }
} finally {Stop-Transcript}
