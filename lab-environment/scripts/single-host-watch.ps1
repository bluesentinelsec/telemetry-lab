# Heartbeat and hang watchdog for the Windows single-host queue (a SYSTEM scheduled task every
# few minutes). It publishes what the host is doing for `campaign.py status`. If the queue has
# not finished and no measurement file has changed for a long time, it reboots the host: the
# queue resumes from its receipts at the next boot. Watchdog reboots are capped per generation,
# so a persistent fault ends in a visible stall rather than a reboot loop.
param([string]$Config = (Join-Path $PSScriptRoot 'queue.json'),
      [int]$StallMinutes = 90,
      [int]$MaxReboots = 3)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$c = Get-Content -LiteralPath $Config -Raw | ConvertFrom-Json
$state = Join-Path $PSScriptRoot 'state'
[void][IO.Directory]::CreateDirectory($state)
$now = (Get-Date).ToUniversalTime()
$study = "C:\lab\s-$($c.StudyId)"
$generation = if (Test-Path "$study\generation.txt") {[int](Get-Content "$study\generation.txt")} else {1}
$finished = if ($c.CampaignKit) {Test-Path "C:\lab\campaign\done-$generation.json"}
            else {(Test-Path "$study\admin-$generation.json") -and (Test-Path "$study\version-$generation.json")}
$lastBoot = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime.ToUniversalTime()

# Progress is the newest measurement output. Completed repetitions are archived and removed, so
# the composite work tree stays small; the primitive runner appends one ledger line per attempt.
$progress = $lastBoot
$files = @('C:\lab\campaign\evidence\primitives\attempts.jsonl')
try {
    $files += @(Get-ChildItem -LiteralPath $study -File -ErrorAction SilentlyContinue | ForEach-Object FullName)
    if (Test-Path "$study\work") {$files += @([IO.Directory]::EnumerateFiles("$study\work", '*', 'AllDirectories'))}
} catch {}  # a repetition folder removed mid-scan; the next beat rescans
foreach ($file in $files) {
    if ([IO.File]::Exists($file)) {
        $t = [IO.File]::GetLastWriteTimeUtc($file)
        if ($t -gt $progress) {$progress = $t}
    }
}
$reboots = @(Get-ChildItem -LiteralPath $state -Filter "watchdog-$generation-*.json" -ErrorAction SilentlyContinue).Count
$queueTask = Get-ScheduledTask -TaskName 'TelemetryLab-Queue' -ErrorAction SilentlyContinue
$beat = [ordered]@{
    time = $now.ToString('o'); generation = $generation; finished = $finished
    boot_time = $lastBoot.ToString('o'); last_progress = $progress.ToString('o')
    idle_minutes = [Math]::Round(($now - $progress).TotalMinutes, 1)
    queue = if ($queueTask) {[string]$queueTask.State} else {'missing'}
    # Plain strings: Windows PowerShell 5.1 serializes Get-Content lines with their file metadata.
    queue_log = @(Get-Content -LiteralPath "$state\queue.log" -Tail 3 -ErrorAction SilentlyContinue | ForEach-Object {[string]$_})
    watchdog_reboots = $reboots; action = 'none'
}
$stalled = !$finished -and ($now - $lastBoot).TotalMinutes -ge $StallMinutes -and ($now - $progress).TotalMinutes -ge $StallMinutes
if ($stalled) {
    $beat.action = if ($reboots -lt $MaxReboots) {'reboot'} else {'stalled: watchdog reboot limit reached'}
}
$beat | ConvertTo-Json -Depth 4 | Set-Content "$state\heartbeat.json" -Encoding UTF8
try {Write-S3Object -BucketName $c.Bucket -Region $c.Region -Key $c.HeartbeatKey -File "$state\heartbeat.json" | Out-Null} catch {}
if ($beat.action -eq 'reboot') {
    Copy-Item "$state\heartbeat.json" "$state\watchdog-$generation-$($reboots + 1).json"
    Add-Content -LiteralPath "$state\queue.log" -Value "$($now.ToString('s'))Z watchdog: no progress for $($beat.idle_minutes) min; rebooting" -Encoding UTF8
    Restart-Computer -Force
}
