# Invoked by EC2Launch in the account assigned to this phase by CDK.
[CmdletBinding()]
param([Parameter(Mandatory)][string]$AssetBucket, [Parameter(Mandatory)][string]$AssetKey,
      [Parameter(Mandatory)][string]$Bucket, [Parameter(Mandatory)][string]$Region,
      [Parameter(Mandatory)][ValidatePattern('^[a-f0-9]{24}$')][string]$StudyId,
      [ValidateSet('admin','version')][string]$Phase)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$root = "C:\lab\s-$StudyId"
$prefix = "studies/$StudyId"
[void][IO.Directory]::CreateDirectory($root)
$epochPath = "$root/generation.txt"
if (!(Test-Path $epochPath)) {'1' | Set-Content $epochPath}
$generation = [int](Get-Content $epochPath)
$terminal = "$root/$Phase-$generation.json"
$publish = @{BucketName=$Bucket; Region=$Region; ErrorAction='Stop'}
$key = "$prefix/campaign/status/$generation/$Phase.json"
if (Test-Path $terminal) {
    Write-S3Object @publish -Key $key -File $terminal | Out-Null
    return
}
# EC2Launch can run "admin" user data as SYSTEM after the first boot. Use the
# built-in local administrator's passwordless batch logon in that case.
if ($Phase -eq 'admin' -and [Security.Principal.WindowsIdentity]::GetCurrent().IsSystem) {
    try {
        $admin = Get-LocalUser | Where-Object {$_.SID.Value -match '-500$'}
        if (@($admin).Count -ne 1 -or !$admin.Enabled) {throw 'Enabled local administrator not found'}
        $task = "TelemetryLab-Admin-$StudyId"
        $principal = New-ScheduledTaskPrincipal -UserId $admin.SID.Value -LogonType S4U -RunLevel Highest
        $arguments = "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File `"$PSCommandPath`" -AssetBucket $AssetBucket -AssetKey $AssetKey -Bucket $Bucket -Region $Region -StudyId $StudyId -Phase admin"
        $action = New-ScheduledTaskAction -Execute "$PSHOME/powershell.exe" -Argument $arguments
        $settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero)
        Register-ScheduledTask -TaskName $task -Principal $principal -Action $action -Settings $settings -Force | Out-Null
        try {
            Start-ScheduledTask -TaskName $task
            do {
                Start-Sleep -Seconds 3
                $state = (Get-ScheduledTask -TaskName $task).State
            } while ($state -in 'Running','Queued')
            if (!(Test-Path $terminal)) {
                $code = (Get-ScheduledTaskInfo -TaskName $task).LastTaskResult
                throw "Administrator task stopped without a terminal receipt (result $code)"
            }
        } finally {Unregister-ScheduledTask -TaskName $task -Confirm:$false}
    } catch {
        $problem = @{phase=$Phase; generation=$generation; planned=0; accepted=0; complete=$false;
                     account_sid='S-1-5-18'; error=$_.Exception.Message}
        $problem | ConvertTo-Json | Set-Content "$terminal.tmp" -Encoding UTF8
        Move-Item -LiteralPath "$terminal.tmp" -Destination $terminal
        Write-S3Object @publish -Key $key -File $terminal | Out-Null
    }
    return
}
$mutex = [Threading.Mutex]::new($false, 'Global\TelemetryLabExperiment')
try {$owned = $mutex.WaitOne(0)} catch [Threading.AbandonedMutexException] {$owned = $true}
if (!$owned) {$mutex.Dispose(); throw 'Another measurement is using this host'}
$instance = $null
$accepted = 0
$planned = 0
$errText = $null
$failed = @()
$initialPath = $env:Path
try {
    $token = Invoke-RestMethod -Method Put -Uri 'http://169.254.169.254/latest/api/token' -Headers @{'X-aws-ec2-metadata-token-ttl-seconds'='60'}
    $instance = Invoke-RestMethod -Uri 'http://169.254.169.254/latest/meta-data/instance-id' -Headers @{'X-aws-ec2-metadata-token'=$token}
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    $isSystem = $identity.IsSystem
    if ($Phase -eq 'admin' -and $identity.User.Value -notmatch '-500$') {throw 'The admin phase requires the local administrator'}
    if (($Phase -eq 'version') -ne $isSystem) {throw "Incorrect Windows account for $Phase"}
    if (!(Test-Path "$root/inputs.ready")) {
        Read-S3Object -BucketName $AssetBucket -Key $AssetKey -File "$root/input.zip" -Region $Region | Out-Null
        Expand-Archive "$root/input.zip" "$root/input" -Force
        $manifest = Get-Content "$root/input/campaign.json" -Raw | ConvertFrom-Json
        foreach ($profile in $manifest.profiles) {
            $zip = "$root/input/$($profile.name).zip"
            if ((Get-FileHash $zip).Hash -ne $profile.sha256) {throw "Invalid payload digest for $($profile.name)"}
            Expand-Archive $zip "$root/input/$($profile.name)" -Force
        }
        $tools = "$root/tools"
        foreach ($tool in 'detector','python') {
            Expand-Archive "$root/input/standard/$tool.zip" "$tools/$tool" -Force
        }
        Add-Content "$tools/python/python312._pth" "$root/input/standard/harness" -Encoding ascii
        Expand-Archive "$root/input/standard/sysmon.zip" 'C:\lab\sysmon' -Force
        $hostsFile = "$env:SystemRoot/System32/drivers/etc/hosts"
        $entry = '127.0.0.42 katz-panel.com.localhost _ldap.fixture.localhost'
        if ($entry -notin (Get-Content $hostsFile)) {Add-Content -Encoding ascii $hostsFile "`n$entry"}
        Clear-DnsClientCache
        $AssetKey | Set-Content "$root/inputs.ready"
    }
    if ((Get-Content "$root/inputs.ready") -ne $AssetKey) {throw 'Existing study uses a different CDK payload'}
    $manifest = Get-Content "$root/input/campaign.json" -Raw | ConvertFrom-Json
    $env:TELEMETRY_STUDY_PREFIX = $prefix
    $env:TELEMETRY_RESULTS_BUCKET = $Bucket
    $env:TELEMETRY_RESULTS_REGION = $Region
    $tools = "$root/tools"
    $env:Path = "$tools/python;$initialPath"
    foreach ($profile in $manifest.profiles) {
        $name = $profile.name
        if (($name -eq 'version') -ne ($Phase -eq 'version')) {continue}
        $inputDir = "$root/input/$name"
        $policy = if ($name -eq 'local') {"$inputDir/sysmon.xml"} else {"$inputDir/config.xml"}
        $sensor = 'C:\lab\sysmon\Sysmon64.exe'
        if ((Get-FileHash $sensor).Hash -ne '83d31f2478dc6716cfdbf69e5c384bf043072b5f0d8d7b2eea365f709fda4352') {throw 'Unexpected Sysmon binary'}
        Copy-Item $policy 'C:\lab\sysmon\config.xml' -Force
        $env:TELEMETRY_STUDY_PROFILE = $name
        $runs = @($manifest.runtimes)
        if ($name -eq 'blocking') {$runs = @('all')}
        $perRep = $profile.cases.Count * 2
        if ($name -eq 'blocking') {$perRep *= $manifest.runtimes.Count}
        $planned += $perRep * $runs.Count * $manifest.repetitions
        for ($first = 1; $first -le $manifest.repetitions; $first += $manifest.block_size) {
            $count = [Math]::Min($manifest.block_size, $manifest.repetitions - $first + 1)
            $env:TELEMETRY_STUDY_FIRST = "$first"
            $env:TELEMETRY_STUDY_COUNT = "$count"
            $block = [int](($first - 1) / $manifest.block_size)
            for ($i = 0; $i -lt $runs.Count; $i++) {
                $runtime = $runs[($i+$block) % $runs.Count]
                $work = "$root/work/$name/$runtime"
                $checkpoint = "$work/block-$first.json"
                if (Test-Path $checkpoint) {
                    $prior = Get-Content $checkpoint -Raw | ConvertFrom-Json
                    if ($prior.accepted -ne $perRep*$count -or $prior.instance -ne $instance) {throw "Invalid checkpoint $checkpoint"}
                    $accepted += $prior.accepted
                    continue
                }
                $params = @{Payload=$inputDir; Output=$work; StudyTools=$tools; DisposableStage=$true; Resume=(Test-Path $work)}
                if ($name -ne 'local') {$params.Cases = @($profile.cases)}
                if ($runtime -ne 'all') {$params.Runtime=$runtime}
                try {
                    # Reused paths can carry a previous build's cached Sysmon image hash.
                    # Reset between blocks, after the previous raw capture has closed.
                    if (Get-Service Sysmon64 -ErrorAction SilentlyContinue) {
                        & $sensor -u | Out-Host
                        if ($LASTEXITCODE) {throw "Could not stop the prior sensor for $name/$runtime"}
                    }
                    & $sensor -accepteula -i 'C:\lab\sysmon\config.xml' | Out-Host
                    if ($LASTEXITCODE) {throw "Could not install the sensor for $name/$runtime"}
                    Start-Sleep -Seconds 5
                    & "$tools/python/python.exe" "$inputDir/harness/check_sensor.py" $sensor $policy "$root/$name-$runtime-sensor.txt"
                    if ($LASTEXITCODE) {throw "Unverified active policy for $name/$runtime"}
                    & "$inputDir/harness/qualify_lab.ps1" @params
                    $n = [int](Get-Content "$work/evidence/accepted-count.txt")
                    if ($n -ne $perRep * $count) {throw "Expected $($perRep*$count) accepted, found $n"}
                    $row = @{profile=$name; runtime=$runtime; first=$first; repetitions=$count; accepted=$n; instance=$instance}
                    $row | ConvertTo-Json | Set-Content "$checkpoint.tmp" -Encoding UTF8
                    Write-S3Object @publish -Key "$prefix/campaign/blocks/$name/$runtime/$first.json" -File "$checkpoint.tmp" | Out-Null
                    Move-Item -LiteralPath "$checkpoint.tmp" -Destination $checkpoint
                    $accepted += $n
                } catch {
                    $failed += @{profile=$name; runtime=$runtime; first=$first; error=$_.Exception.Message}
                }
            }
        }
    }
} catch {$errText = $_.Exception.Message}
finally {
    $env:Path = $initialPath
    $mutex.ReleaseMutex()
    $mutex.Dispose()
}
$complete = !$errText -and $failed.Count -eq 0 -and $planned -gt 0 -and $accepted -eq $planned
@{phase=$Phase; account_sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value; generation=$generation; instance=$instance; complete=$complete; accepted=$accepted;
  planned=$planned; error=$errText; failed=$failed} | ConvertTo-Json -Depth 6 | Set-Content "$terminal.tmp" -Encoding UTF8
Move-Item -LiteralPath "$terminal.tmp" -Destination $terminal
Write-S3Object @publish -Key $key -File $terminal | Out-Null
# EC2Launch must continue to the next phase even if some measurements need investigation.
