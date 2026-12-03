param([string]$Payload,[string]$Output,[switch]$DisposableStage)
$ErrorActionPreference='Stop'
$d=New-Item -Force -Type Directory "$Output/evidence"
Start-Transcript "$d/pilot.txt"
try {
    Expand-Archive "$Payload/sysmon.zip" "$Output/sysmon"
    if ((Get-FileHash "$Output/sysmon/Sysmon64.exe").Hash -ne '83d31f2478dc6716cfdbf69e5c384bf043072b5f0d8d7b2eea365f709fda4352') {throw 'Sensor digest'}
    & "$Output/sysmon/Sysmon64.exe" -accepteula -i "$Payload/config.xml"
    if ($LASTEXITCODE) {throw 'Sensor install'}
    $root = 'C:\lab\blocking-probe'
    New-Item -ItemType Directory $root | Out-Null
    $tool = "$Payload/sdelete64.exe"
    if ((Get-FileHash $tool).Hash -ne 'a371980f5893f4ecf3b06b6cde388dc9c6ac2d311b7b5708d61eafa84c5c0b41') {throw 'Vendor digest'}
    $sig=Get-AuthenticodeSignature $tool
    "Signature $($sig.Status) $($sig.SignerCertificate.Subject)"
    if ($sig.SignerCertificate.Subject -notmatch 'CN=Microsoft Corporation') {throw 'Publisher mismatch'}
    $marker="$root\marker.txt"
    $log = 'Microsoft-Windows-Sysmon/Operational'
    & "$Output/sysmon/Sysmon64.exe" -c | Out-File "$d/live-config.txt"
    Copy-Item "$Payload/config.xml" "$d/profile.xml"
    fltmc instances | Out-File "$d/attached-filters.txt"
    $low = (Get-WinEvent -LogName $log -MaxEvents 1).RecordId
    $bytes=New-Object byte[] 8192
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    [IO.File]::WriteAllBytes($marker,$bytes)
    "Marker before $((Get-FileHash $marker).Hash)"
    Start-Sleep 4
    $start=Get-Date
    & $tool -accepteula -nobanner $marker
    "Vendor exit $LASTEXITCODE"
    if (Test-Path $marker) {"Marker after $((Get-FileHash $marker).Hash)"} else {'Marker absent'}
    Start-Sleep 8
    Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-Sysmon/Operational';Id=1,23,26,28;StartTime=$start} | Where-Object {$_.Message -like '*blocking-probe*' -or $_.Id -eq 28} | ForEach-Object {$_.ToXml()}
    Start-Sleep 30
    & wevtutil epl $log "$d/sysmon.evtx" "/q:*[System[EventRecordID > $low]]"
    if ($LASTEXITCODE) {throw 'Raw event export failed'}
} finally {Stop-Transcript}
