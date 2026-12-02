# Provision the inbox image under an administrator-owned directory on each fresh host.
$ErrorActionPreference = 'Stop'
$source = Join-Path $env:SystemRoot 'System32\drivers\Beep.sys'
$file = Get-Item -LiteralPath $source
$signature = Get-AuthenticodeSignature -LiteralPath $source
if ($signature.Status -ne 'Valid' -or $signature.SignerCertificate.Subject -notmatch '(?:^|, )CN=Microsoft Windows(?:,| )') {
    throw "Fixture requires a valid Microsoft Windows signature on $source"
}
$root = Join-Path $env:ProgramFiles 'TelemetryLabDriver93'
[void][IO.Directory]::CreateDirectory($root)
$fixture = Join-Path $root 'fixture.sys'
$hash = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
# Qualified on Windows Server 2025. A serviced image requires fresh qualification.
if ($hash -ne '98CDBD998CF136FBBB9ECCE829717B917374D0AF20780BFD02767303C2756D85') {
    throw "Unqualified inbox Beep.sys digest: $hash"
}
Copy-Item -LiteralPath $source -Destination $fixture -Force
if ((Get-FileHash -LiteralPath $fixture -Algorithm SHA256).Hash -ne $hash) {
    throw 'Fixture copy differs from the signed inbox driver'
}
[ordered]@{
    source = $source
    sha256 = $hash.ToLowerInvariant()
    file_version = $file.VersionInfo.FileVersion
    signer = $signature.SignerCertificate.Subject
    certificate_thumbprint = $signature.SignerCertificate.Thumbprint
    os_version = [Environment]::OSVersion.Version.ToString()
} | ConvertTo-Json | Set-Content (Join-Path $root 'provenance.json') -Encoding UTF8
