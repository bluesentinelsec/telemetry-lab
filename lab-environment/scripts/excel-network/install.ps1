[CmdletBinding()]
param([Parameter(Mandatory)][string]$SourceFile)
$ErrorActionPreference = 'Stop'
$directory = 'C:\lab\fixtures\excel-mock'
[void][IO.Directory]::CreateDirectory($directory)
$compiler = Join-Path $env:SystemRoot 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$output = Join-Path $directory 'Excel.exe'
$SourceFile = (Resolve-Path -LiteralPath $SourceFile).ProviderPath
$sourceHash = (Get-FileHash $SourceFile).Hash
if (Test-Path $output) {
    $prior = Get-Content "$directory/provenance.json" -Raw | ConvertFrom-Json
    if ($prior.source_sha256 -ne $sourceHash -or $prior.binary_sha256 -ne (Get-FileHash $output).Hash) {
        throw 'Existing Excel fixture differs from the recorded source or binary'
    }
} else {
    & $compiler /nologo /target:exe /platform:x64 /optimize+ "/out:$output" $SourceFile
    if ($LASTEXITCODE) {throw 'Excel fixture compilation failed'}
}
$identity = & $output --identity
if ($LASTEXITCODE -or $identity -ne 'telemetry-lab-excel-network-fixture') {throw 'Excel fixture identity mismatch'}
@{identity=$identity;source_sha256=$sourceHash;binary_sha256=(Get-FileHash $output).Hash;
  compiler=(Get-Item $compiler).VersionInfo.FileVersion} | ConvertTo-Json | Set-Content "$directory/provenance.json" -Encoding UTF8
