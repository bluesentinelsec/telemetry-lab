param([string]$Payload,[string]$Output,[switch]$DisposableStage)
$ErrorActionPreference = 'Stop'
$e = (New-Item -Type Directory "$Output/evidence" -Force).FullName
foreach ($name in 'sysmon','python','detector') {
    Expand-Archive "$Payload/$name.zip" "$Output/$name"
}
$sensor = "$Output/sysmon/Sysmon64.exe"
$python = "$Output/python/python.exe"
$detector = "$Output/detector/hayabusa-4.1.0-win-x64.exe"
$rule = "$Output/detector/rules/sigma/sysmon/process_access/proc_access_win_uac_bypass_editionupgrademanagerobj.yml"
function Confirm-Digest($File, $Expected) {
    if ((Get-FileHash -LiteralPath $File).Hash -ne $Expected) {throw "Digest mismatch for $File"}
}
Confirm-Digest $sensor '83d31f2478dc6716cfdbf69e5c384bf043072b5f0d8d7b2eea365f709fda4352'
Confirm-Digest "$Payload/sysmon.xml" 'e7eac2830897792eb7621ae0fd6b5ccfa6827db532c8e51940dddcf182fedb21'
Confirm-Digest $rule '83c60601fd21dc05a3d8c545aba796d01147ded17a5eb976661679cf8d8ade3a'
& $sensor -accepteula -i "$Payload/sysmon.xml"
if ($LASTEXITCODE) {throw 'Sysmon install failed'}
Start-Sleep 5
& $python "$PSScriptRoot/check_sensor.py" $sensor "$Payload/sysmon.xml" "$e/sensor.txt"
if ($LASTEXITCODE) {throw 'Live Sysmon policy mismatch'}
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,BuildNumber |
    ConvertTo-Json | Set-Content "$e/os.json" -Encoding UTF8
$channel = 'Microsoft-Windows-Sysmon/Operational'
$image = "$env:SystemRoot\System32\dism.exe"
foreach ($mode in 'control','active') {
    $low = (Get-WinEvent -LogName $channel -MaxEvents 1).RecordId
    $query = if ($mode -eq 'active') {'/Get-CurrentEdition'} else {'/Get-Intl'}
    $proc = Start-Process -FilePath $image -ArgumentList '/Online','/English',$query -Wait -PassThru -NoNewWindow -RedirectStandardOutput "$e/$mode-stdout.txt" -RedirectStandardError "$e/$mode-stderr.txt"
    @{mode=$mode; pid=$proc.Id; exit_code=$proc.ExitCode; query=$query; image=$image; sha256=(Get-FileHash $image).Hash} |
        ConvertTo-Json | Set-Content "$e/$mode-process.json" -Encoding UTF8
    Start-Sleep 8
    $high = (Get-WinEvent -LogName $channel -MaxEvents 1).RecordId
    & wevtutil epl $channel "$e/$mode.evtx" "/q:*[System[(EventID=1 or EventID=7 or EventID=10) and EventRecordID > $low and EventRecordID <= $high]]"
    if ($LASTEXITCODE) {throw 'Event export failed'}
    @(
        '<records>'
        Get-WinEvent -Path "$e/$mode.evtx" -Oldest | ForEach-Object { $_.ToXml() }
        '</records>'
    ) | Set-Content "$e/$mode.xml" -Encoding UTF8
    Push-Location "$Output/detector"
    try {
        & $detector dfir-timeline -f "$e/$mode.evtx" -o "$e/$mode-alerts.csv" -m low -p all-field-info --no-wizard > "$e/$mode-detector.log"
        if ($LASTEXITCODE) {throw 'Hayabusa evaluation failed'}
    } finally { Pop-Location }
}
& $python "$PSScriptRoot/evaluate.py" $e
if ($LASTEXITCODE) {throw 'Incomplete or inconsistent evidence. Inspect private run archive.'}
