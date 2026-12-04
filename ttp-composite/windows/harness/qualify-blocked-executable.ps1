param([string]$Payload, [string]$Evidence, [string]$Sensor, [string]$Detector, [string]$BuildName, [string]$Plan)
$ErrorActionPreference = 'Stop'
$channel = 'Microsoft-Windows-Sysmon/Operational'
$helper = "$PSScriptRoot/blocked_executable_case.py"
$catalog = Get-Content "$PSScriptRoot/selection.json" -Raw | ConvertFrom-Json
if ((Get-FileHash $Detector).Hash -ne $catalog.provenance.executable_sha256) {throw 'Detector binary mismatch'}
Copy-Item "$Payload/config.xml" "$evidence/profile.xml"
& python "$PSScriptRoot/check_sensor.py" $Sensor "$evidence/profile.xml" "$evidence/sensor.txt"
if ($LASTEXITCODE) {throw 'Installed sensor profile mismatch'}
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,BuildNumber | ConvertTo-Json |
    Set-Content "$evidence/os.json" -Encoding UTF8
$low = (Get-WinEvent -LogName $channel -MaxEvents 1).RecordId
$selection = @()
if ($Plan) {$selection = @($BuildName, $Plan)}
& python $helper measure "$Payload/builds" $evidence @selection
if ($LASTEXITCODE) {throw 'Native pair collection failed'}
try {
Start-Sleep -Seconds 8
$high = (Get-WinEvent -LogName $channel -MaxEvents 1).RecordId
$query = "*[System[(EventID=1 or EventID=27) and EventRecordID > $low and EventRecordID <= $high]]"
& wevtutil epl $channel "$evidence/events.evtx" "/q:$query"
if ($LASTEXITCODE) {throw 'Sysmon export failed'}
@(
    '<records>'
    Get-WinEvent -Path "$evidence/events.evtx" -Oldest | ForEach-Object { $_.ToXml() }
    '</records>'
) | Set-Content "$evidence/events.xml" -Encoding UTF8
$exclusions = Join-Path (Split-Path $Detector) 'rules/config/exclude_rules.txt'
$original = [IO.File]::ReadAllBytes($exclusions)
Push-Location (Split-Path $Detector)
try {
    foreach ($profile in 'reference','supplemental') {
        if ($profile -eq 'supplemental') {
            & python $helper enable (Get-Location).Path > "$evidence/detector-amendment.json"
            if ($LASTEXITCODE) {throw 'Detector profile amendment failed'}
        }
        & $Detector dfir-timeline -f "$evidence/events.evtx" -o "$evidence/$profile.csv" -m low -p all-field-info --no-wizard > "$evidence/$profile.log"
        if ($LASTEXITCODE) {throw "Detector evaluation failed for $profile"}
    }
} finally { [IO.File]::WriteAllBytes($exclusions, $original); Pop-Location }
& python $helper qualify $evidence @selection
if ($LASTEXITCODE) {throw 'Event 27, alarm or same-binary control failed'}

} finally {
if (Test-Path "$Payload/repetitions.json") {
    & python $helper cleanup $evidence
    if ($LASTEXITCODE) {throw 'Owned blocking fixture cleanup failed'}
}
}
