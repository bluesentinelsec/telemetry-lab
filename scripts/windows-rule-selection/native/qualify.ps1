# Run on an instrumented Windows host. Capture native events, then invoke the pinned detector.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Program,
    [Parameter(Mandatory)][string]$Runtime,
    [Parameter(Mandatory)][string]$Hayabusa,
    [Parameter(Mandatory)][string]$Output,
    [Parameter(Mandatory)][string]$Sysmon
)
$ErrorActionPreference = 'Stop'
$channel = 'Microsoft-Windows-Sysmon/Operational'
$exe = (Resolve-Path $Program).Path
$hb = (Resolve-Path $Hayabusa).Path
$sys = (Resolve-Path $Sysmon).Path
$profile = (Resolve-Path "$PSScriptRoot/../../../lab-environment/config/sysmon.xml").Path
if ((Get-FileHash $sys).Hash -ne '83d31f2478dc6716cfdbf69e5c384bf043072b5f0d8d7b2eea365f709fda4352') { throw 'Sysmon executable mismatch' }
if ((Get-FileHash $hb).Hash -ne 'a9603a988b6a8360684dde95d9a65b1793e9415a6ee7cd8b40c601cf3036e623') { throw 'Hayabusa executable mismatch' }
if ((Get-FileHash $profile).Hash -ne 'e7eac2830897792eb7621ae0fd6b5ccfa6827db532c8e51940dddcf182fedb21') { throw 'Unexpected collection profile' }
if ($exe.Contains("'")) {throw 'Apostrophe in probe path is unsupported for the event query'}
$out = (New-Item -ItemType Directory -Path $Output).FullName
& $sys -c | Out-File "$out/sensor.txt" -Encoding utf8
if ($LASTEXITCODE) { throw 'Cannot inspect running Sysmon configuration' }
# Sysmon prints the active config-file digest in its configuration dump.
if ((Get-Content "$out/sensor.txt" -Raw) -notmatch (Get-FileHash $profile).Hash) { throw 'Running Sysmon profile mismatch' }
$low = (Get-WinEvent -LogName $channel -MaxEvents 1).RecordId
& python "$PSScriptRoot/run_native.py" --program $exe --output "$out/behavior.jsonl"
$behaviorExit = $LASTEXITCODE
Start-Sleep -Seconds 6
$high = (Get-WinEvent -LogName $channel -MaxEvents 1).RecordId
$oldest = (Get-WinEvent -LogName $channel -Oldest -MaxEvents 1).RecordId
if ($oldest -gt $low + 1) { throw 'Sensor log wrapped across the measurement window' }
$window = "EventRecordID > $low and EventRecordID <= $high"
$errors = @(Get-WinEvent -LogName $channel -FilterXPath "*[System[($window) and (EventID=255 or EventID=4 or EventID=16)]]" -ErrorAction SilentlyContinue)
@{runtime=$Runtime;start_record=$low;end_record=$high;sensor_errors_or_changes=$errors.Count;
  behavior_exit=$behaviorExit;binary_sha256=(Get-FileHash $exe).Hash;
  sysmon_sha256=(Get-FileHash $sys).Hash;config_sha256=(Get-FileHash $profile).Hash;
  hayabusa_sha256=(Get-FileHash $hb).Hash;os_build=[Environment]::OSVersion.Version.ToString()} |
    ConvertTo-Json | Set-Content "$out/inventory.json" -Encoding utf8
# Scope the shared artifact to events from the measured image. Native cases have no child-process actions.
$query = "*[System[$window] and EventData[Data[@Name='Image']='$exe']]"
& wevtutil epl $channel "$out/events.evtx" "/q:$query"
if ($LASTEXITCODE) {throw 'Probe event export failed'}
$attempts = @(Get-Content "$out/behavior.jsonl" | ForEach-Object { $_ | ConvertFrom-Json })
$ids = @($attempts | Where-Object pid | Select-Object -ExpandProperty pid -Unique)
$eventMap = @{}
function Add-JoinEvent($e) {
    if ($eventMap.ContainsKey($e.RecordId)) {return}
    $xml = [xml]$e.ToXml()
    $fields = @{}
    foreach ($f in $xml.Event.EventData.Data) {
        if ($f.Name -in 'ProcessId','ProcessGuid','ParentProcessGuid','Image') {
            $fields[$f.Name] = [string]$f.'#text'
        }
    }
    $eventMap[$e.RecordId] = @{record_id=$e.RecordId;event_id=$e.Id;time_utc=$e.TimeCreated.ToUniversalTime().ToString('o');fields=$fields}
}
Get-WinEvent -Path "$out/events.evtx" -Oldest | ForEach-Object {Add-JoinEvent $_}
# Inspect late, missing-GUID or stale-GUID attribution even if Sysmon lost the image name.
# Query measured PIDs in small groups to stay below the Windows Event Log expression limit.
for ($i=0; $i -lt $ids.Count; $i+=5) {
    $last = [Math]::Min($i+4,$ids.Count-1)
    $terms = ($ids[$i..$last] | ForEach-Object { "Data[@Name='ProcessId']='$_'" }) -join ' or '
    $q = "*[System[($window) and (EventID=1 or EventID=3 or EventID=22)] and EventData[$terms]]"
    Get-WinEvent -LogName $channel -FilterXPath $q -ErrorAction Stop | ForEach-Object {Add-JoinEvent $_}
}
ConvertTo-Json -Depth 6 -InputObject @($eventMap.Values) | Set-Content "$out/joins.json" -Encoding utf8
Push-Location (Split-Path $hb)
try {
    & $hb dfir-timeline -f "$out/events.evtx" -o "$out/alerts.csv" -m low -p all-field-info --no-wizard *> "$out/detector.log"
    if ($LASTEXITCODE) {throw 'Hayabusa evaluation failed'}
} finally {Pop-Location}
& python "$PSScriptRoot/qualify.py" $out
if ($LASTEXITCODE) { throw 'Qualification contains invalid or incomplete observations; see results.json' }
