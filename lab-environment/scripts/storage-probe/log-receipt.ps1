param([ValidateSet('Before','Inspect','Release')][string]$Action,
      [ValidatePattern('^[0-9a-f]{32}$')][string]$Token)
$ErrorActionPreference='Stop'
$name = "TelemetryLog$Token"
$ns = 'root\subscription'
$filter = Get-WmiObject -Namespace $ns -Class __EventFilter -Filter "Name='$name'"
$sink = Get-WmiObject -Namespace $ns -Class LogFileEventConsumer -Filter "Name='$name'"
$bindings = @(Get-WmiObject -Namespace $ns -Class __FilterToConsumerBinding | Where-Object {
    ([System.Management.ManagementPath]$_.Filter).RelativePath -eq "__EventFilter.Name=`"$name`"" -and ([System.Management.ManagementPath]$_.Consumer).RelativePath -eq "LogFileEventConsumer.Name=`"$name`""
})
if ($Action -eq 'Before') {
    if ($filter -or $sink -or $bindings.Count) {throw 'WMI fixture name collision'}
} elseif ($Action -eq 'Release') {
    foreach ($binding in $bindings) {$binding.Delete()}
    if ($sink) {$sink.Delete()}
    if ($filter) {$filter.Delete()}
} else {
    if (!$sink -or !$filter -or $bindings.Count -ne 1) {throw 'Incomplete WMI log subscription'}
    Write-Output $sink.FileName
}
