# The fixture accepts no disk identifier or device path from a caller.
param([ValidateSet('Install','Mount','Dismount')][string]$Action = 'Install')
$ErrorActionPreference = 'Stop'
$root = Join-Path $env:ProgramFiles 'TelemetryLabReadProbe'
$vhd = "$root\scratch.vhd"
$reference = "$root\reference.bin"
$alias = 'TelemetryLabReadProbe'
if ($Action -eq 'Install') {
    [void][IO.Directory]::CreateDirectory($root)
    if (!(Test-Path $vhd)) {
        $plan = "$root\create.txt"
        [IO.File]::WriteAllText($plan, "create vdisk file=`"$vhd`" maximum=8 type=fixed`r`nexit`r`n")
        & "$env:SystemRoot\System32\diskpart.exe" /s $plan | Out-Null
        if ($LASTEXITCODE -or !(Test-Path $vhd)) { throw 'Scratch VHD creation failed' }
        $marker = New-Object byte[] 4096
        # An ASCII marker on a zero-filled virtual device, with no partition table.
        [Text.Encoding]::ASCII.GetBytes([guid]::NewGuid().ToString('N')).CopyTo($marker,0)
        $file = [IO.File]::OpenWrite($vhd)
        try { $file.Write($marker,0,$marker.Length) } finally { $file.Dispose() }
        [IO.File]::WriteAllBytes($reference,$marker)
    }
    if ((Get-Item $reference).Length -ne 4096) {throw 'Missing scratch sector reference'}
    return
}
Add-Type -TypeDefinition @'
using System.Runtime.InteropServices;
using System.Text;
public static class ScratchAlias {
 [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
 public static extern uint QueryDosDevice(string name, StringBuilder target, int capacity);
 [DllImport("kernel32.dll", CharSet=CharSet.Unicode, SetLastError=true)]
 public static extern bool DefineDosDevice(uint flags, string name, string target);
}
'@
function Resolve-Name([string]$name) {
    $text = New-Object Text.StringBuilder 2048
    if ([ScratchAlias]::QueryDosDevice($name,$text,$text.Capacity)) {return $text.ToString()}
    if ([Runtime.InteropServices.Marshal]::GetLastWin32Error() -ne 2) {throw "Cannot inspect $name"}
}
function Attached-Target {
    $image = Get-DiskImage -ImagePath $vhd
    if (!$image.Attached -or $image.ImagePath -ne $vhd -or $image.DevicePath -notmatch '^\\\\\.\\(PhysicalDrive[0-9]+)$') {
        throw 'Scratch image is not uniquely attached'
    }
    $name = $Matches[1]
    $disk = $image | Get-Disk
    if (!$disk.IsReadOnly -or $disk.Size -ne 8MB) {throw 'Expected the fixed read-only 8 MiB virtual disk'}
    $target = Resolve-Name $name
    if (!$target) {throw 'Missing native scratch device name'}
    return $target
}
if ($Action -eq 'Mount') {
    if ((Resolve-Name $alias) -or (Get-DiskImage -ImagePath $vhd).Attached) {throw 'Scratch fixture is in use'}
    Mount-DiskImage -ImagePath $vhd -Access ReadOnly -NoDriveLetter -ErrorAction Stop | Out-Null
    try {
        $target = Attached-Target
        if (![ScratchAlias]::DefineDosDevice(1,$alias,$target)) {throw 'Scratch alias registration failed'}
        Write-Output $target
    } catch {
        Dismount-DiskImage -ImagePath $vhd | Out-Null
        throw
    }
} else {
    $target = Attached-Target
    if ((Resolve-Name $alias) -ne $target) {throw 'Refusing to release an unrelated alias'}
    if (![ScratchAlias]::DefineDosDevice(7,$alias,$target)) {throw 'Scratch alias release failed'}
    Dismount-DiskImage -ImagePath $vhd | Out-Null
}
