# Map the installed component in the boot runner before any experiment window.
param([Parameter(Mandatory)][string]$Image, [Parameter(Mandatory)][string]$Evidence)
$ErrorActionPreference = 'Stop'
$channel = 'Microsoft-Windows-Sysmon/Operational'
$low = (Get-WinEvent -LogName $channel -MaxEvents 1).RecordId
$timer = [Diagnostics.Stopwatch]::StartNew()
$expectedImage = (Get-Process -Id $PID).Path
$digest = (Get-FileHash -LiteralPath $Image).Hash
Add-Type @'
using System;
using System.Runtime.InteropServices;
public static class ComponentReadiness {
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    public static extern IntPtr LoadLibraryExW(string path, IntPtr file, uint flags);
    [DllImport("kernel32.dll")]
    public static extern bool FreeLibrary(IntPtr module);
}
'@
# DONT_RESOLVE_DLL_REFERENCES leaves imports unresolved and skips DLL initialization.
$module = [ComponentReadiness]::LoadLibraryExW($Image, [IntPtr]::Zero, 1)
if ($module -eq [IntPtr]::Zero) {throw 'Windows could not map the qualified component image'}
try {
    $query = "*[System[(EventID=7) and (EventRecordID > $low)] and EventData[Data[@Name='ImageLoaded']='$Image' and Data[@Name='ProcessId']='$PID']]"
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
    @{reference_pid=$PID; expected_image=$expectedImage; reference_image=$fields.Image; module=$Image
      hashes=$fields.Hashes; event_record_id=$record.RecordId; wait_seconds=$timer.Elapsed.TotalSeconds} |
        ConvertTo-Json | Set-Content -LiteralPath $Evidence -Encoding UTF8
    if ($fields.Image -ne $expectedImage -or "SHA256=$digest" -notin ($fields.Hashes -split ',')) {
        throw 'Component readiness record differs from the reference process or installed bytes'
    }
} finally {
    [void][ComponentReadiness]::FreeLibrary($module)
}
