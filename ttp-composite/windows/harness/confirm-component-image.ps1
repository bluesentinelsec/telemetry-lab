# Run once at provision time, before the first measured capture window.
param([Parameter(Mandatory)][string]$Image, [Parameter(Mandatory)][string]$Evidence)
$ErrorActionPreference = 'Stop'
$channel = 'Microsoft-Windows-Sysmon/Operational'
$low = (Get-WinEvent -LogName $channel -MaxEvents 1).RecordId
$timer = [Diagnostics.Stopwatch]::StartNew()
# Keep the installed basename. The reference process is the embedded Python
# interpreter. Neither characteristic satisfies the selected image-load rule.
$actorPid = & python -c 'import ctypes, os, sys; image = ctypes.WinDLL(sys.argv[1], winmode=1); print(os.getpid())' $Image
if ($LASTEXITCODE -ne 0 -or $actorPid -notmatch '^\d+$') {throw 'Windows could not map the qualified component image'}
$query = "*[System[(EventID=7) and (EventRecordID > $low)] and EventData[Data[@Name='ImageLoaded']='$Image' and Data[@Name='ProcessId']='$actorPid']]"
do {
    try {
        $record = Get-WinEvent -LogName $channel -FilterXPath $query -MaxEvents 1 -ErrorAction Stop
    } catch {
        if ($_.FullyQualifiedErrorId -notlike 'NoMatchingEventsFound*') {throw}
        $record = $null
    }
    if ($record) {break}
    if ($timer.Elapsed.TotalSeconds -ge 180) {throw 'Sysmon did not publish the component readiness record'}
    Start-Sleep -Seconds 1
} while ($true)
$xml = [xml]$record.ToXml()
$fields = @{}
foreach ($field in $xml.Event.EventData.Data) {$fields[$field.Name] = [string]$field.'#text'}
$digest = (Get-FileHash -LiteralPath $Image).Hash
if ($fields.Image -ne (Get-Command python).Source -or "SHA256=$digest" -notin ($fields.Hashes -split ',')) {
    throw 'Component readiness record differs from the reference process or installed bytes'
}
@{reference_pid=$actorPid; reference_image=$fields.Image; module=$Image; hashes=$fields.Hashes
  event_record_id=$record.RecordId; wait_seconds=$timer.Elapsed.TotalSeconds} |
    ConvertTo-Json | Set-Content -LiteralPath $Evidence -Encoding UTF8
