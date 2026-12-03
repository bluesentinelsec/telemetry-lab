# Read-only inventory on the study image, invoked by run-windows-qualification.ps1.
param([Parameter(Mandatory)][string]$Payload, [Parameter(Mandatory)][string]$Output, [switch]$DisposableStage)
$ErrorActionPreference = 'Stop'
$version = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$paths = @(
    'C:\Program Files\internet explorer\iediagcmd.exe'
    'C:\Windows\System32\CustomShellHost.exe'
)
$images = foreach ($path in $paths) {
    $exists = Test-Path -LiteralPath $path -PathType Leaf
    $entry = [ordered]@{path=$path; exists=$exists; parent_exists=(Test-Path -LiteralPath (Split-Path $path) -PathType Container)}
    if ($exists) {
        $entry.sha256 = (Get-FileHash -Algorithm SHA256 -LiteralPath $path).Hash
        $entry.version = (Get-Item -LiteralPath $path).VersionInfo.FileVersion
    }
    [pscustomobject]$entry
}
$evidence = Join-Path $Output 'evidence'
[void][IO.Directory]::CreateDirectory($evidence)
[ordered]@{
    edition=$version.EditionID
    installation=$version.InstallationType
    build=$version.CurrentBuild
    revision=$version.UBR
    sources=@($images)
} | ConvertTo-Json -Depth 4 | Set-Content -Encoding UTF8 (Join-Path $evidence 'inventory.json')
