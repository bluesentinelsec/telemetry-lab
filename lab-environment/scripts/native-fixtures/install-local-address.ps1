# Scope a benchmarking address to the local Windows host for the lifetime of this boot.
$ErrorActionPreference = 'Stop'
$address = '198.18.0.42'
$loopback = Get-NetIPAddress -AddressFamily IPv4 -IPAddress '127.0.0.1'
$existing = @(Get-NetIPAddress -AddressFamily IPv4 | Where-Object IPAddress -eq $address)
if (!$existing.Count) {
    New-NetIPAddress -IPAddress $address -PrefixLength 32 -InterfaceIndex $loopback.InterfaceIndex -SkipAsSource $true -PolicyStore ActiveStore | Out-Null
}
$assigned = @(Get-NetIPAddress -InterfaceIndex $loopback.InterfaceIndex -IPAddress $address)
if ($assigned.Count -ne 1 -or $assigned[0].PrefixLength -ne 32) {throw 'Host-local fixture address unavailable'}
