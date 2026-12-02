$ErrorActionPreference = 'Stop'
$actor = Join-Path $PSScriptRoot 'RetainedMarker.exe'
$receipt = Join-Path $PSScriptRoot 'retained.sha256'
if (Test-Path -LiteralPath $actor) {
    if ((Get-Content -LiteralPath $receipt) -ne (Get-FileHash -LiteralPath $actor).Hash) {
        throw 'Retained marker executable differs from its installation receipt'
    }
} else {
    Add-Type -TypeDefinition ([IO.File]::ReadAllText("$PSScriptRoot\RetainedMarker.cs")) -OutputAssembly $actor -OutputType ConsoleApplication
    (Get-FileHash -LiteralPath $actor).Hash | Set-Content -Encoding ascii $receipt
}
