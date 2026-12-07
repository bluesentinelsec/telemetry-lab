# First boot only (EC2Launch, as the local administrator): make this a measurement host that
# needs no operator. The study queue and its watchdog run as SYSTEM scheduled tasks, so they
# survive reboots, restart within minutes if they ever stop, and never depend on EC2Launch.
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$powershell = Join-Path $PSHOME 'powershell.exe'

# Nothing outside the experiment may restart or change this host during a campaign: turn off
# automatic Windows Update and Store app updates (both installed packages mid-run before).
$policies = @{
    'HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU' = @{NoAutoUpdate = 1; NoAutoRebootWithLoggedOnUsers = 1}
    'HKLM:\SOFTWARE\Policies\Microsoft\WindowsStore' = @{AutoDownload = 2}
}
foreach ($key in $policies.Keys) {
    New-Item -Path $key -Force | Out-Null
    foreach ($name in $policies[$key].Keys) {
        New-ItemProperty -Path $key -Name $name -Value $policies[$key][$name] -PropertyType DWord -Force | Out-Null
    }
}
foreach ($service in 'wuauserv', 'UsoSvc') {
    try {
        Stop-Service -Name $service -Force -ErrorAction Stop
        Set-Service -Name $service -StartupType Disabled -ErrorAction Stop
    } catch {Write-Warning "Could not disable ${service}: $($_.Exception.Message)"}
}

$settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew `
    -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -StartWhenAvailable
$system = New-ScheduledTaskPrincipal -UserId 'NT AUTHORITY\SYSTEM' -LogonType ServiceAccount -RunLevel Highest
function Register-Every([string]$Name, [string]$Script, [int]$Minutes, [switch]$AtStartup) {
    $action = New-ScheduledTaskAction -Execute $powershell `
        -Argument "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File `"$here\$Script`""
    $triggers = @(New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes $Minutes))
    if ($AtStartup) {
        $boot = New-ScheduledTaskTrigger -AtStartup
        $boot.Delay = 'PT30S'
        $triggers += $boot
    }
    Register-ScheduledTask -TaskName $Name -Action $action -Trigger $triggers -Settings $settings -Principal $system -Force | Out-Null
}
Register-Every 'TelemetryLab-Queue' 'single-host-queue.ps1' 5 -AtStartup
Register-Every 'TelemetryLab-Watch' 'single-host-watch.ps1' 10
Start-ScheduledTask -TaskName 'TelemetryLab-Queue'
