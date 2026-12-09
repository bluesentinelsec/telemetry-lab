# First boot only (EC2Launch, as the local administrator): make this a measurement host that
# needs no operator. The study queue and its watchdog run as SYSTEM scheduled tasks, so they
# survive reboots, restart within minutes if they ever stop, and never depend on EC2Launch.
$ErrorActionPreference = 'Stop'
$here = $PSScriptRoot
$powershell = Join-Path $PSHOME 'powershell.exe'

# Nothing outside the experiment may restart or change this host during a campaign: turn off
# automatic Windows Update, Store app updates and the Microsoft Edge updater (each installed
# packages mid-run before). Edge has its own updater, separate from Windows Update: in the
# v0.9.0 campaign it installed an update on 42 of 100 hosts about 12 minutes after start, Sysmon
# logged error events during it, and the health gate discarded and repeated those captures.
$policies = @{
    'HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate\AU' = @{NoAutoUpdate = 1; NoAutoRebootWithLoggedOnUsers = 1}
    'HKLM:\SOFTWARE\Policies\Microsoft\WindowsStore' = @{AutoDownload = 2}
    'HKLM:\SOFTWARE\Policies\Microsoft\EdgeUpdate' = @{UpdateDefault = 0; AutoUpdateCheckPeriodMinutes = 0}
}
foreach ($key in $policies.Keys) {
    New-Item -Path $key -Force | Out-Null
    foreach ($name in $policies[$key].Keys) {
        New-ItemProperty -Path $key -Name $name -Value $policies[$key][$name] -PropertyType DWord -Force | Out-Null
    }
}
foreach ($service in 'wuauserv', 'UsoSvc', 'edgeupdate', 'edgeupdatem') {
    try {
        Stop-Service -Name $service -Force -ErrorAction Stop
        Set-Service -Name $service -StartupType Disabled -ErrorAction Stop
    } catch {Write-Warning "Could not disable ${service}: $($_.Exception.Message)"}
}
# The Edge updater is also started by its own scheduled tasks, and the policy above is only
# honored on domain-joined machines, so disable the tasks and stop an update already running.
try {
    Get-ScheduledTask -TaskName 'MicrosoftEdgeUpdateTask*' -ErrorAction Stop | Disable-ScheduledTask -ErrorAction Stop | Out-Null
} catch {Write-Warning "Could not disable the Edge update tasks: $($_.Exception.Message)"}
Get-Process -Name 'MicrosoftEdgeUpdate' -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue

# The lab measures the detection pipeline under test (Sysmon + Hayabusa), not an antivirus
# product: exclude the lab paths, turn real-time and behavior monitoring off, then remove
# Defender. Left on, it scanned every measured program (Sysmon event 10 from MsMpEng.exe) and
# fixture reads failed with EINVAL, the error Windows returns for a file it blocks as a threat.
# The removal completes at the next boot, which the queue takes before measuring.
$labPaths = 'C:\lab', 'C:\Temp', $here
try {
    Add-MpPreference -ExclusionPath $labPaths -ErrorAction Stop
    Set-MpPreference -DisableRealtimeMonitoring $true -DisableBehaviorMonitoring $true -DisableIOAVProtection $true `
        -DisableScriptScanning $true -MAPSReporting Disabled -SubmitSamplesConsent NeverSend -ErrorAction Stop
} catch {Write-Warning "Could not configure Defender before removal: $($_.Exception.Message)"}
if ((Get-WindowsFeature -Name Windows-Defender).InstallState -eq 'Installed') {
    Uninstall-WindowsFeature -Name Windows-Defender -ErrorAction Stop | Out-Null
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
