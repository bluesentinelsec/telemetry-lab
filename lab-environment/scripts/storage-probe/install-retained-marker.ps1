$ErrorActionPreference = 'Stop'
$actor = Join-Path $PSScriptRoot 'RetainedMarker.template.exe'
$receipt = Join-Path $PSScriptRoot 'retained.sha256'
if (Test-Path -LiteralPath $actor) {
    if ((Get-Content -LiteralPath $receipt) -ne (Get-FileHash -LiteralPath $actor).Hash) {
        throw 'Retained marker executable differs from its installation receipt'
    }
} else {
    $compiler = "$env:SystemRoot\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
    & $compiler /nologo /target:exe "/out:$actor" "$PSScriptRoot\RetainedMarker.cs"
    if ($LASTEXITCODE) {throw 'Retained marker compilation failed'}
    (Get-FileHash -LiteralPath $actor).Hash | Set-Content -Encoding ascii $receipt
}
