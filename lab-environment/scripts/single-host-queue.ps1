# The Windows single-host queue: a SYSTEM scheduled task that runs at every boot and again every
# few minutes (a new start is ignored while one is running). Each pass runs the study phases in
# order (administrator composites, version-query composites, then the campaign's TTP primitives).
# Every phase is idempotent and resumes from its own receipts, so a pass that dies, a missed boot
# or an unplanned reboot costs at most one trigger interval.
#
# The queue owns every planned reboot: the administrator phase only records that a build boundary
# needs one, and nothing else is running when the queue restarts the computer. (EC2Launch is not
# in this loop. It resumes an interrupted script list after a reboot, which once skipped the study.)
param([string]$Config = (Join-Path $PSScriptRoot 'queue.json'))
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$c = Get-Content -LiteralPath $Config -Raw | ConvertFrom-Json
$state = Join-Path $PSScriptRoot 'state'
[void][IO.Directory]::CreateDirectory($state)
function Log([string]$Message) {
    Add-Content -LiteralPath "$state\queue.log" -Value "$((Get-Date).ToUniversalTime().ToString('s'))Z $Message" -Encoding UTF8
}
$boot = (Get-WinEvent -FilterHashtable @{LogName='System'; ProviderName='Microsoft-Windows-Kernel-General'; Id=12} -MaxEvents 1).RecordId
# A reboot this queue requested is under way: start nothing new in this boot.
$rebooting = "$state\rebooting.txt"
if ((Test-Path $rebooting) -and (Get-Content $rebooting) -eq "$boot") {return}
$study = "C:\lab\s-$($c.StudyId)"
$generation = if (Test-Path "$study\generation.txt") {[int](Get-Content "$study\generation.txt")} else {1}
if ($c.CampaignKit -and (Test-Path "C:\lab\campaign\done-$generation.json")) {return}
if (!$c.CampaignKit -and (Test-Path "$study\admin-$generation.json") -and (Test-Path "$study\version-$generation.json")) {return}

# Wait for the network: a pass that starts before the instance metadata service and S3 answer
# exits and the next trigger tries again, so no phase records a failure for an early boot.
try {
    $token = Invoke-RestMethod -Method Put -Uri 'http://169.254.169.254/latest/api/token' -TimeoutSec 5 `
        -Headers @{'X-aws-ec2-metadata-token-ttl-seconds'='60'}
    [void](Invoke-RestMethod -Uri 'http://169.254.169.254/latest/meta-data/instance-id' -TimeoutSec 5 -Headers @{'X-aws-ec2-metadata-token'=$token})
    [void](Get-S3ObjectMetadata -BucketName $c.AssetBucket -Key $c.AssetKey -Region $c.Region)
} catch {
    Log "network not ready (boot $boot): $($_.Exception.Message)"
    return
}

# Defender's removal (first-boot setup) completes at a reboot; until then the WinDefend service
# still runs (the feature already reads 'Available'). Measure only after it is gone.
if (Get-Service -Name WinDefend -ErrorAction SilentlyContinue) {
    $attempts = @(Get-Content "$state\defender-reboots.txt" -ErrorAction SilentlyContinue)
    if ([string](Get-WindowsFeature -Name Windows-Defender).InstallState -eq 'Installed' -or $attempts.Count -ge 2) {
        Log 'ERROR: Windows Defender is still present; not measuring'
        throw 'Windows Defender is still present'
    }
    Add-Content "$state\defender-reboots.txt" "$boot"
    "$boot" | Set-Content $rebooting
    Log 'Windows Defender removal completes at reboot; rebooting'
    Restart-Computer -Force
    return
}
$controller = Join-Path $PSScriptRoot 'run-single-host-study.ps1'
$study_args = @{StudyId=$c.StudyId; AssetBucket=$c.AssetBucket; AssetKey=$c.AssetKey; Bucket=$c.Bucket; Region=$c.Region; KeyPrefix=[string]$c.KeyPrefix}
# In a host pool this host runs its own share of the repetitions, and its own seed draws the
# order of the builds and of the cases, so no two hosts run the composites in the same order.
if ($c.Host) {$study_args.Repetitions = [int]$c.Host.Repetitions; $study_args.RuntimeOffset = [int]$c.Host.Index; $study_args.Seed = [long]$c.Host.Seed}
try {
    Log "pass started (boot $boot, generation $generation)"
    Start-Service AmazonSSMAgent -ErrorAction SilentlyContinue
    & 'C:\lab\install-local-address.ps1'
    & $controller @study_args -Phase admin
    $generation = [int](Get-Content "$study\generation.txt")
    $request = "$study\reboot-$generation.json"
    if (!(Test-Path "$study\admin-$generation.json") -and (Test-Path $request) -and
        (Get-Content $request -Raw | ConvertFrom-Json).boot -eq $boot) {
        "$boot" | Set-Content $rebooting
        Log "build boundary: rebooting before $((Get-Content $request -Raw | ConvertFrom-Json).next_runtime)"
        Restart-Computer -Force
        return
    }
    & $controller @study_args -Phase version
    if ($c.CampaignKit) {
        $kit = Join-Path $PSScriptRoot 'campaign'
        if (!(Test-Path "$kit\windows-primitives.ps1")) {
            [void][IO.Directory]::CreateDirectory($kit)
            Read-S3Object -BucketName $c.CampaignKit.Bucket -Key $c.CampaignKit.Key -Region $c.Region -File "$kit\kit.zip" | Out-Null
            Expand-Archive -Force "$kit\kit.zip" $kit
        }
        $tail = @{Config="$kit\campaign.json"; StudyId=$c.StudyId}
        if ($c.Host) {$tail += @{HostPath=[string]$c.Host.Path; HostId=[string]$c.Host.Id; Repetitions=[int]$c.Host.Repetitions; Seed=[long]$c.Host.Seed}}
        & "$kit\windows-primitives.ps1" @tail
        # The tail advanced the generation to retry unresolved work: reboot, and the next boot runs it.
        $retry = 'C:\lab\campaign\state\retry-boot.txt'
        if ((Test-Path $retry) -and (Get-Content $retry) -eq "$boot") {
            "$boot" | Set-Content $rebooting
            Log 'unresolved work: rebooting to retry it in the next generation'
            Restart-Computer -Force
            return
        }
    }
    Log 'pass finished'
} catch {
    Log "ERROR: $($_.Exception.Message) at $($_.InvocationInfo.PositionMessage)"
    throw
}
