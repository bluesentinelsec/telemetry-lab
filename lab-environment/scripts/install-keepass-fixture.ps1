[CmdletBinding()]
param([Parameter(Mandatory)][string]$SourceFile, [switch]$PrintWorker)
$ErrorActionPreference = 'Stop'
$SourceFile = (Resolve-Path -LiteralPath $SourceFile).Path
$directory = if ($PrintWorker) {'C:\lab\fixtures\print-worker-mock'} else {'C:\lab\fixtures\keepass-mock'}
$imageName = if ($PrintWorker) {'spoolsv.exe'} else {'KeePass.exe'}
$expectedIdentity = if ($PrintWorker) {'telemetry-lab-inert-print-worker'} else {'telemetry-lab-inert-target'}
[void][IO.Directory]::CreateDirectory($directory)
$compiler = Join-Path $env:SystemRoot 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
$output = Join-Path $directory $imageName
$sourceHash = (Get-FileHash $SourceFile).Hash
if (Test-Path $output) {
    $prior = Get-Content "$directory/provenance.json" -Raw | ConvertFrom-Json
    if ($prior.source_sha256 -ne $sourceHash -or $prior.binary_sha256 -ne (Get-FileHash $output).Hash) {
        throw 'An existing target fixture has different provenance'
    }
} else {
    & $compiler /nologo /target:exe /platform:x64 /optimize+ "/out:$output" $SourceFile
    if ($LASTEXITCODE) {throw 'Failed to compile lab-owned target fixture'}
}
$identity = & $output --identity
if ($LASTEXITCODE -or $identity -ne $expectedIdentity) {throw 'Target fixture identity mismatch'}
@{identity=$identity;source_sha256=$sourceHash;binary_sha256=(Get-FileHash $output).Hash;
  compiler=(Get-Item $compiler).VersionInfo.FileVersion} | ConvertTo-Json | Set-Content "$directory/provenance.json" -Encoding UTF8
