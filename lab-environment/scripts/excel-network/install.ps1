[CmdletBinding()]
param([Parameter(Mandatory)][string]$SourceFile, [ValidateSet('excel','defaultpack')][string]$Actor = 'excel')
$ErrorActionPreference = 'Stop'
$directory = "C:\lab\fixtures\$Actor-mock"
$name = if ($Actor -eq 'excel') {'Excel.exe'} else {'DefaultPack.exe'}
$expected = if ($Actor -eq 'excel') {'telemetry-lab-excel-network-fixture'} else {'telemetry-lab-defaultpack-parent'}
[void][IO.Directory]::CreateDirectory($directory)
$compiler = Join-Path $env:SystemRoot 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$output = Join-Path $directory $name
$SourceFile = (Resolve-Path -LiteralPath $SourceFile).ProviderPath
$sourceHash = (Get-FileHash $SourceFile).Hash
if (Test-Path $output) {
    $prior = Get-Content "$directory/provenance.json" -Raw | ConvertFrom-Json
    if ($prior.source_sha256 -ne $sourceHash -or $prior.binary_sha256 -ne (Get-FileHash $output).Hash) {
        throw 'Existing actor fixture differs from the recorded source or binary'
    }
} else {
    & $compiler /nologo /target:exe /platform:x64 /optimize+ "/out:$output" $SourceFile
    if ($LASTEXITCODE) {throw 'Actor fixture compilation failed'}
}
$identity = & $output --identity
if ($LASTEXITCODE -or $identity -ne $expected) {throw 'Actor fixture identity mismatch'}
@{identity=$identity;source_sha256=$sourceHash;binary_sha256=(Get-FileHash $output).Hash;
  compiler=(Get-Item $compiler).VersionInfo.FileVersion} | ConvertTo-Json | Set-Content "$directory/provenance.json" -Encoding UTF8
