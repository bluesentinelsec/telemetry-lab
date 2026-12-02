# Fixture addresses exist only on the Windows loopback interface for this boot.
$ErrorActionPreference = 'Stop'
$loopback = Get-NetIPAddress -AddressFamily IPv4 -IPAddress '127.0.0.1'
foreach ($address in '198.18.0.42', '198.18.0.43') {
    $existing = @(Get-NetIPAddress -AddressFamily IPv4 | Where-Object IPAddress -eq $address)
    if (!$existing.Count) {
        New-NetIPAddress -IPAddress $address -PrefixLength 32 -InterfaceIndex $loopback.InterfaceIndex -SkipAsSource $true -PolicyStore ActiveStore | Out-Null
    }
    $assigned = @(Get-NetIPAddress -InterfaceIndex $loopback.InterfaceIndex -IPAddress $address)
    if ($assigned.Count -ne 1 -or $assigned[0].PrefixLength -ne 32) {throw 'Host-local fixture address unavailable'}
}
$hostsFile = Join-Path $env:SystemRoot 'System32/drivers/etc/hosts'
$mapping = '198.18.0.43 telemetry-fixture.azurewebsites.net'
$entries = @(Get-Content $hostsFile | ForEach-Object {($_ -split '#', 2)[0].Trim() -replace '\s+', ' '} |
    Where-Object {($_ -split ' ') -contains 'telemetry-fixture.azurewebsites.net' -or ($_ -split ' ')[0] -eq '198.18.0.43'})
if (!$entries.Count) {
    Add-Content -Encoding ascii $hostsFile "`n$mapping"
} elseif ($entries.Count -ne 1 -or $entries[0] -ne $mapping) {
    throw 'Conflicting hosts entry for the network fixture'
}
Clear-DnsClientCache
