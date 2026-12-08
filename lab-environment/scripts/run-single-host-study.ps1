# Invoked by the single-host queue (single-host-queue.ps1), a SYSTEM scheduled task that runs at
# every boot and every few minutes. EC2Launch only calls it once, as the local administrator, with
# -RegisterOnly to create the administrator task. When a build boundary needs a reboot, the admin
# phase leaves reboot-<generation>.json for the current boot and returns; the queue reboots.
[CmdletBinding(DefaultParameterSetName='Campaign')]
param([Parameter(Mandatory,ParameterSetName='Campaign')][string]$AssetBucket,
      [Parameter(Mandatory,ParameterSetName='Campaign')][string]$AssetKey,
      [Parameter(Mandatory,ParameterSetName='Campaign')][string]$Bucket,
      [Parameter(Mandatory,ParameterSetName='Campaign')][string]$Region,
      [Parameter(Mandatory,ParameterSetName='Campaign')][ValidatePattern('^[a-f0-9]{24}$')][string]$StudyId,
      [Parameter(Mandatory,ParameterSetName='Campaign')][ValidateSet('admin','version')][string]$Phase,
      # Optional key prefix (for example a campaign archive folder ending in '/') for all study objects.
      [Parameter(ParameterSetName='Campaign')][ValidatePattern('^$|^[A-Za-z0-9._/-]+/$')][string]$KeyPrefix = '',
      # Host pool: this host's share of the repetitions (0 = the payload's count) and its
      # starting position in the build rotation.
      [Parameter(ParameterSetName='Campaign')][ValidateRange(0,100000)][int]$Repetitions = 0,
      [Parameter(ParameterSetName='Campaign')][ValidateRange(0,100000)][int]$RuntimeOffset = 0,
      # Host pool: this host's seed. It draws the order of the builds in each block and, in the
      # harness, the order of the cases in each capture. Without one the builds rotate.
      [Parameter(ParameterSetName='Campaign')][long]$Seed = -1,
      # First boot only: register the administrator task as the administrator, then return.
      [Parameter(ParameterSetName='Campaign')][switch]$RegisterOnly,
      [Parameter(Mandatory,ParameterSetName='Scheduled')][switch]$RunAdminRequest)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
# Both the controller and the request are in an administrator-writable directory.
$requestPath = Join-Path $PSScriptRoot 'admin-request.json'
if ($RunAdminRequest) {
    $request = Get-Content -LiteralPath $requestPath -Raw | ConvertFrom-Json
    $AssetBucket = $request.AssetBucket
    $AssetKey = $request.AssetKey
    $Bucket = $request.Bucket
    $Region = $request.Region
    $StudyId = $request.StudyId
    $KeyPrefix = [string]$request.KeyPrefix
    $Repetitions = [int]$request.Repetitions
    $RuntimeOffset = [int]$request.RuntimeOffset
    $Seed = if ($null -eq $request.Seed) {-1} else {[long]$request.Seed}
    $Phase = 'admin'
}
$root = "C:\lab\s-$StudyId"
$prefix = "${KeyPrefix}studies/$StudyId"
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
# Only the first-boot Administrator registers its own passwordless task.
# On later boots SYSTEM can start the same task without changing its principal.
$boot = (Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-Kernel-General'; Id=12} -MaxEvents 1).RecordId
$rebootFile = "$root/reboot-$generation.json"
if ($Phase -eq 'version' -and !(Test-Path "$root/admin-$generation.json")) {return}
if ($Phase -eq 'admin' -and !$RunAdminRequest) {
    $task = 'TelemetryLab-AdministratorStudy'
    $identity = [Security.Principal.WindowsIdentity]::GetCurrent()
    try {
        $admin = Get-LocalUser | Where-Object {$_.SID.Value -match '-500$'}
        if (@($admin).Count -ne 1 -or !$admin.Enabled) {throw 'Enabled local administrator not found'}
        $exe = Join-Path $PSHOME 'powershell.exe'
        $arguments = "-NoProfile -NonInteractive -ExecutionPolicy Bypass -File `"$PSCommandPath`" -RunAdminRequest"
        $registered = Get-ScheduledTask -TaskName $task -ErrorAction SilentlyContinue
        if (!$registered) {
            if ($identity.User.Value -ne $admin.SID.Value) {throw 'First boot must register the task under the local administrator'}
            $localName = "$env:COMPUTERNAME\$($admin.Name)"
            $principal = New-ScheduledTaskPrincipal -UserId $localName -LogonType S4U -RunLevel Highest
            $action = New-ScheduledTaskAction -Execute $exe -Argument $arguments
            $settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero)
            $registered = Register-ScheduledTask -TaskName $task -Principal $principal -Action $action -Settings $settings
        }
        $ids = @($admin.SID.Value, $admin.Name, "$env:COMPUTERNAME\$($admin.Name)")
        if ($registered.Principal.UserId -notin $ids -or $registered.Principal.LogonType -ne 'S4U' -or
            @($registered.Actions).Count -ne 1 -or $registered.Actions[0].Execute -ne $exe -or
            $registered.Actions[0].Arguments -ne $arguments) {throw 'Unexpected administrator task definition'}
        if ($RegisterOnly) {return}
        # A queue restarted while the study is still measuring waits for that same run.
        if ($registered.State -notin 'Running','Queued') {
            @{AssetBucket=$AssetBucket; AssetKey=$AssetKey; Bucket=$Bucket; Region=$Region; StudyId=$StudyId; KeyPrefix=$KeyPrefix;
              Repetitions=$Repetitions; RuntimeOffset=$RuntimeOffset; Seed=$Seed} |
                ConvertTo-Json | Set-Content "$requestPath.tmp" -Encoding UTF8
            Move-Item -Force -LiteralPath "$requestPath.tmp" -Destination $requestPath
            Start-ScheduledTask -TaskName $task
        }
        do {
            Start-Sleep -Seconds 3
            $state = (Get-ScheduledTask -TaskName $task).State
        } while ($state -in 'Running','Queued')
        # The caller (the queue) reboots; nothing else may run after the reboot is requested.
        if ((Test-Path $rebootFile) -and (Get-Content $rebootFile -Raw | ConvertFrom-Json).boot -eq $boot) {return}
        if (!(Test-Path $terminal)) {
            $code = (Get-ScheduledTaskInfo -TaskName $task).LastTaskResult
            throw "Administrator task stopped without a terminal receipt (result $code)"
        }
    } catch {
        $problem = @{phase=$Phase; generation=$generation; planned=0; accepted=0; complete=$false;
                     account_sid=$identity.User.Value; error=$_.Exception.Message; operation=$_.InvocationInfo.Line}
        $problem | ConvertTo-Json | Set-Content "$terminal.tmp" -Encoding UTF8
        Move-Item -LiteralPath "$terminal.tmp" -Destination $terminal
        Write-S3Object @publish -Key $key -File $terminal | Out-Null
    }
    return
}
# Each capture copies its build into a disposable C:\Temp\TelemetryLab-* stage that outlives the
# capture for asynchronous Sysmon processing. Once a block has exported and checkpointed (or
# recorded its failure), no measurement uses those stages; remove them so 200 repetitions of
# all eight builds fit on one volume. Undeletable files are logged and retried after the next block.
function Clear-CompletedStages([string]$Log) {
    foreach ($dir in @(Get-ChildItem -LiteralPath 'C:\Temp' -Directory -Filter 'TelemetryLab-*' -ErrorAction SilentlyContinue)) {
        $row = @{path=$dir.FullName; time=(Get-Date).ToUniversalTime().ToString('o'); removed=$true; error=$null}
        try {Remove-Item -LiteralPath $dir.FullName -Recurse -Force -ErrorAction Stop}
        catch {$row.removed = $false; $row.error = $_.Exception.Message}
        Add-Content -LiteralPath $Log -Value ($row | ConvertTo-Json -Compress) -Encoding UTF8
    }
}
# The builds of a block run in an order drawn from the host's seed, so no build always follows
# the same build. The draw depends only on the seed, the profile and the block, so a host that
# reboots or retries meets the same order and skips what it has already finished.
function Get-SeededOrder([object[]]$Items, [string]$Label) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try {$digest = $sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($Label))}
    finally {$sha.Dispose()}
    $rng = [Random]::new([BitConverter]::ToInt32($digest, 0))
    if (!$Items) {return @()}
    $order = $Items.Clone()  # never reorder the caller's array
    for ($i = $order.Count - 1; $i -gt 0; $i--) {
        $j = $rng.Next($i + 1)
        $order[$i], $order[$j] = $order[$j], $order[$i]
    }
    return $order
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
$needsReboot = $false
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
    $repetitions = if ($Repetitions -gt 0) {$Repetitions} else {[int]$manifest.repetitions}
    $env:TELEMETRY_STUDY_PREFIX = $prefix
    $env:TELEMETRY_RESULTS_BUCKET = $Bucket
    $env:TELEMETRY_RESULTS_REGION = $Region
    # The harness draws the order of the cases in each capture from the same seed.
    if ($Seed -ge 0) {$env:TELEMETRY_STUDY_SEED = "$Seed"} else {Remove-Item Env:TELEMETRY_STUDY_SEED -ErrorAction SilentlyContinue}
    $tools = "$root/tools"
    $env:Path = "$tools/python;$initialPath"
    :campaign foreach ($profile in $manifest.profiles) {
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
        $planned += $perRep * $runs.Count * $repetitions
        for ($first = 1; $first -le $repetitions; $first += $manifest.block_size) {
            $count = [Math]::Min($manifest.block_size, $repetitions - $first + 1)
            $env:TELEMETRY_STUDY_FIRST = "$first"
            $env:TELEMETRY_STUDY_COUNT = "$count"
            $block = [int](($first - 1) / $manifest.block_size)
            # Assigned as a statement: an `if` used as an expression unrolls a one-item list
            # into its item, and indexing that string would yield a character.
            $order = $null
            if ($Seed -ge 0) {[object[]]$order = @(Get-SeededOrder $runs "$Seed/$name/$block")}
            for ($i = 0; $i -lt $runs.Count; $i++) {
                $runtime = if ($order) {$order[$i]} else {$runs[($i+$block+$RuntimeOffset) % $runs.Count]}
                $work = "$root/work/$name/$runtime"
                $checkpoint = "$work/block-$first.json"
                if (Test-Path $checkpoint) {
                    $prior = Get-Content $checkpoint -Raw | ConvertFrom-Json
                    if ($prior.accepted -ne $perRep*$count -or $prior.instance -ne $instance) {throw "Invalid checkpoint $checkpoint"}
                    $accepted += $prior.accepted
                    continue
                }
                $failure = "$work/block-$first.failed-$generation.json"
                if (Test-Path $failure) {
                    $failed += Get-Content $failure -Raw | ConvertFrom-Json
                    continue
                }
                $params = @{Payload=$inputDir; Output=$work; StudyTools=$tools; DisposableStage=$true; Resume=(Test-Path $work)}
                if ($name -ne 'local') {$params.Cases = @($profile.cases)}
                if ($runtime -ne 'all') {$params.Runtime=$runtime}
                try {
                    if ($name -eq 'local') {
                        # Sysmon can retain an earlier build's hash at this rule's fixed image path.
                        # A normal reboot separates different builds using that path on this same VM.
                        $lastPath = "$root/local-build.json"
                        if (Test-Path $lastPath) {
                            $last = Get-Content $lastPath -Raw | ConvertFrom-Json
                            if ($last.runtime -ne $runtime -and $last.boot -eq $boot) {
                                @{boot=$boot; next_runtime=$runtime} | ConvertTo-Json | Set-Content $rebootFile
                                $needsReboot = $true
                                break campaign
                            }
                        }
                        @{boot=$boot; runtime=$runtime} | ConvertTo-Json | Set-Content $lastPath
                    }
                    if (Get-Service Sysmon64 -ErrorAction SilentlyContinue) {
                        & $sensor -c 'C:\lab\sysmon\config.xml' | Out-Host
                    } else {
                        & $sensor -accepteula -i 'C:\lab\sysmon\config.xml' | Out-Host
                    }
                    if ($LASTEXITCODE) {throw "Could not activate sensor policy for $name/$runtime"}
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
                    Clear-CompletedStages "$root/stage-cleanup.jsonl"
                } catch {
                    $reason = @{profile=$name; runtime=$runtime; first=$first; error=$_.Exception.Message}
                    $failed += $reason
                    [void][IO.Directory]::CreateDirectory($work)
                    $reason | ConvertTo-Json | Set-Content "$failure.tmp"
                    Move-Item -LiteralPath "$failure.tmp" -Destination $failure
                    Clear-CompletedStages "$root/stage-cleanup.jsonl"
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
if ($needsReboot) {return}
$complete = !$errText -and $failed.Count -eq 0 -and $planned -gt 0 -and $accepted -eq $planned
@{phase=$Phase; account_sid=[Security.Principal.WindowsIdentity]::GetCurrent().User.Value; generation=$generation; instance=$instance; complete=$complete; accepted=$accepted;
  planned=$planned; error=$errText; failed=$failed} | ConvertTo-Json -Depth 6 | Set-Content "$terminal.tmp" -Encoding UTF8
Move-Item -LiteralPath "$terminal.tmp" -Destination $terminal
Write-S3Object @publish -Key $key -File $terminal | Out-Null
# The queue continues to the next phase even if some measurements need investigation.
