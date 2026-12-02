$ErrorActionPreference = 'Stop'
$root = 'C:\lab\fixtures\command-actors'
$share = "$root\share"
[void][IO.Directory]::CreateDirectory($share)
$marker = [guid]::NewGuid().ToString('N')
[IO.File]::WriteAllText("$share\marker.txt", $marker)
foreach ($name in 'package.usb','package.txt') {
    [IO.File]::WriteAllText("$root\$name", 'https://example.invalid/fixture.msi')
}
$key = New-Item -Path HKLM:\SOFTWARE\TelemetryLab\CommandActor -Force
New-ItemProperty -Path $key.PSPath -Name Marker -PropertyType String -Value $marker -Force | Out-Null
$existing = Get-SmbShare -Name TelemetryLabMarkers -ErrorAction SilentlyContinue
if ($existing -and $existing.Path -ne $share) { throw 'Fixture share name already in use' }
if (!$existing) {
    New-SmbShare -Name TelemetryLabMarkers -Path $share -ReadAccess 'BUILTIN\Administrators','NT AUTHORITY\SYSTEM' | Out-Null
}
$compiler = "$env:SystemRoot\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
& $compiler /nologo /target:exe "/out:$root\CommandActor.exe" "$PSScriptRoot\CommandActor.cs"
if ($LASTEXITCODE) { throw 'Command actor compilation failed' }
foreach ($name in 'cmd','msiexec','rundll32','sc','calc','TelemetryCalculator') {
    Copy-Item "$root\CommandActor.exe" "$root\$name.exe" -Force
}
(Get-FileHash "$root\CommandActor.exe").Hash | Set-Content "$root\actor.sha256" -Encoding ascii
