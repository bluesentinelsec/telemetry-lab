param([string]$Payload,[string]$Output,[switch]$DisposableStage,[string]$Runtime,[switch]$Resume,[string]$StudyTools)
$ErrorActionPreference = 'Stop'
if (!$DisposableStage) {throw 'Requires the disposable CDK qualification host'}
$evidence = (New-Item -Type Directory "$Output/evidence" -Force).FullName
foreach ($name in 'sysmon','python','detector') {
    if (!$StudyTools -and !$Resume) {Expand-Archive "$Payload/$name.zip" "$Output/$name"}
}
$toolsRoot = if ($StudyTools) {$StudyTools} else {$Output}
$sensor = if ($StudyTools) {'C:\lab\sysmon\Sysmon64.exe'} else {"$toolsRoot/sysmon/Sysmon64.exe"}
$python = "$toolsRoot/python/python.exe"
$detector = "$toolsRoot/detector/hayabusa-4.1.0-win-x64.exe"
$rule = "$toolsRoot/detector/rules/sigma/sysmon/emerging-threats/2025/Exploits/CVE-2025-33053/proc_access_win_exploit_cve_2025_33053.yml"
function Confirm-Digest($File, $Expected) {
    if ((Get-FileHash -LiteralPath $File).Hash -ne $Expected) {throw "Digest mismatch for $File"}
}
Confirm-Digest $sensor '83d31f2478dc6716cfdbf69e5c384bf043072b5f0d8d7b2eea365f709fda4352'
Confirm-Digest "$Payload/sysmon.xml" 'e7eac2830897792eb7621ae0fd6b5ccfa6827db532c8e51940dddcf182fedb21'
Confirm-Digest $rule '27ef6ad7813de45e4666a172933cc265529a55bbe46d66253086dccddd09bc94'
if (!$StudyTools -and !$Resume) {
& $sensor -accepteula -i "$Payload/sysmon.xml"
if ($LASTEXITCODE) {throw 'Sysmon install failed'}
Start-Sleep 5
}
& $python "$PSScriptRoot/check_sensor.py" $sensor "$Payload/sysmon.xml" "$evidence/sensor.txt"
if ($LASTEXITCODE) {throw 'Live Sysmon policy mismatch'}
Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,BuildNumber |
    ConvertTo-Json | Set-Content "$evidence/os.json" -Encoding UTF8
$channel = 'Microsoft-Windows-Sysmon/Operational'
$fixture = 'C:\lab\fixtures\access120'
[void](New-Item -Force:($Resume -or $StudyTools) -Type Directory -Path $fixture)
foreach ($name in 'control','DavWWWRoot') {
    [void](New-Item -Force:($Resume -or $StudyTools) -Type Directory -Path "$fixture/$name")
}
$localTrial = Get-Content "$Payload/trial.json" -Raw | ConvertFrom-Json
$image = if ($localTrial.source_role -eq 'approved-transient') {
    'C:\Windows\System32\CustomShellHost.exe'
} elseif ($localTrial.source_role -eq 'neutral-diagnostic') {
    "$fixture\LocalQuery.exe"
} else {throw 'Unknown source role'}

function Measure-Query($mode, $e, $hash, $buildDir) {
    $name = if ($mode -eq 'active') {'DavWWWRoot'} else {'control'}
    $target = "$fixture\$name\route.exe"
    Confirm-Digest $image $hash
    Confirm-Digest $target $hash
    $low = (Get-WinEvent -LogName $channel -MaxEvents 1).RecordId
    $proc = Start-Process -FilePath $image -ArgumentList $mode -WorkingDirectory $buildDir -Wait -PassThru -NoNewWindow -RedirectStandardOutput "$e/$mode-stdout.txt" -RedirectStandardError "$e/$mode-stderr.txt"
    if ($proc.ExitCode -ne 0) {throw "$mode process exited with code $($proc.ExitCode)"}
    $childPid = [uint32](Get-Content -Raw "$e/$mode-stdout.txt").Trim()
    @{pid=$proc.Id; exit_code=$proc.ExitCode; source=$image; child_pid=$childPid; target=$target; sha256=$hash} |
        ConvertTo-Json | Set-Content "$e/$mode-process.json" -Encoding UTF8
    Start-Sleep 8
    $high = (Get-WinEvent -LogName $channel -MaxEvents 1).RecordId
    & wevtutil epl $channel "$e/$mode.evtx" "/q:*[System[EventRecordID > $low and EventRecordID <= $high]]"
    if ($LASTEXITCODE) {throw 'Event export failed'}
    @(
        '<records>'
        Get-WinEvent -Path "$e/$mode.evtx" -Oldest | ForEach-Object { $_.ToXml() }
        '</records>'
    ) | Set-Content "$e/$mode.xml" -Encoding UTF8
    Push-Location "$toolsRoot/detector"
    try {
        & $detector dfir-timeline -f "$e/$mode.evtx" -o "$e/$mode-alerts.csv" -m low -p all-field-info --no-wizard > "$e/$mode-detector.log"
        if ($LASTEXITCODE) {throw 'Hayabusa evaluation failed'}
    } finally { Pop-Location }
}

$assigned = @($localTrial.runtimes)
if ($Runtime) {
    if ($Runtime -notin $assigned) {throw 'Host runtime does not belong to the supplied builds'}
    $assigned = @($Runtime)
} elseif ($assigned.Count -ne 1) {
    throw 'Use CDK windowsRuntimeIsolation=true for eight-build qualification'
}
. "$PSScriptRoot/qualification-trials.ps1"
function Invoke-LocalCapture($folder, $buildRuntime, $modes) {
        $buildDir = "$Payload/builds/$buildRuntime"
        $manifest = Get-Content "$buildDir/build-manifest.json" -Raw | ConvertFrom-Json
        $entry = @($manifest.programs | Where-Object {$_.case_id -eq 'local_image_query'})
        if ($manifest.runtime -ne $buildRuntime -or $entry.Count -ne 1) {throw 'Unexpected build manifest'}
        $hash = $entry[0].sha256
        $binary = "$buildDir/local_image_query.exe"
        Confirm-Digest $binary $hash
        foreach ($dll in $manifest.dependent_dlls) {Confirm-Digest "$buildDir/$($dll.name)" $dll.sha256}
        $e = (New-Item -Type Directory -Path "$folder/$buildRuntime").FullName
        Copy-Item "$buildDir/build-manifest.json" "$e/build-manifest.json"
        $owned = [System.Collections.Generic.List[string]]::new()
        $originalPath = $env:Path
        # A reboot or stop during a measurement leaves its copies behind (the finally block never
        # ran). Remove only files that are byte-identical to one of this payload's measured
        # programs; anything else at these paths stops the measurement.
        $measured = @(Get-ChildItem "$Payload/builds" -Directory | ForEach-Object {
            $m = Get-Content "$($_.FullName)/build-manifest.json" -Raw | ConvertFrom-Json
            @($m.programs | Where-Object {$_.case_id -eq 'local_image_query'}).sha256.ToUpperInvariant()
        })
        $stale = @()
        foreach ($path in @("$fixture\control\route.exe","$fixture\DavWWWRoot\route.exe",$image)) {
            if (!(Test-Path -LiteralPath $path)) {continue}
            $digest = (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
            if ($digest -notin $measured) {throw "Unexpected file at fixture path $path"}
            Remove-Item -LiteralPath $path -ErrorAction Stop
            $wait = [Diagnostics.Stopwatch]::StartNew()
            while ((Test-Path -LiteralPath $path) -and $wait.Elapsed.TotalSeconds -lt 30) {Start-Sleep -Milliseconds 200}
            if (Test-Path -LiteralPath $path) {throw "Could not remove the interrupted copy at $path"}
            $stale += @{path=$path; sha256=$digest}
        }
        if ($stale) {@{removed=$stale} | ConvertTo-Json -Depth 3 | Set-Content "$e/stale-fixture.json" -Encoding UTF8}
        try {
            foreach ($path in @("$fixture\control\route.exe","$fixture\DavWWWRoot\route.exe",$image)) {
                [IO.File]::Copy($binary, $path, $false)
                $owned.Add($path)
            }
            $env:Path = "$buildDir;$originalPath"
            foreach ($mode in $modes) {Measure-Query $mode $e $hash $buildDir}
        } finally {
            $env:Path = $originalPath
            foreach ($path in $owned) {
                Confirm-Digest $path $hash
                Remove-Item -LiteralPath $path -ErrorAction Stop
            }
        }
        # Windows can finish deleting an image after Remove-Item returns.
        $timer = [Diagnostics.Stopwatch]::StartNew()
        while ((Test-Path -LiteralPath $image) -and $timer.Elapsed.TotalSeconds -lt 30) {
            Start-Sleep -Milliseconds 200
        }
        $removed = !(Test-Path -LiteralPath $image)
        @{source_role=$localTrial.source_role; image=$image; sha256=$hash; target_origin='local disk';
          source_removed=$removed; cleanup_wait_ms=$timer.ElapsedMilliseconds} |
            ConvertTo-Json | Set-Content "$e/fixture.json" -Encoding UTF8
        if (!$removed) {throw 'Transient source still present after the cleanup wait'}
        if (@($modes).Count -eq 2) {
            & $python "$PSScriptRoot/evaluate.py" $e "$Payload/roster.csv"
        } else {
            & $python "$PSScriptRoot/evaluate.py" $e "$Payload/roster.csv" $modes[0]
        }
        if ($LASTEXITCODE) {throw 'Incomplete or inconsistent evidence. Inspect private run archive.'}
}

Invoke-QualificationTrials $Payload $evidence $Runtime {
    param($folder)
    foreach ($buildRuntime in $assigned) {
        if (!(Test-Path "$Payload/repetitions.json")) {
            Invoke-LocalCapture $folder $buildRuntime @('control','active')
            continue
        }
        $slots = @('active','control' | ForEach-Object {@{case_id='local_image_query'; mode=$_}})
        Invoke-MeasurementRounds "$folder/$buildRuntime" $slots $buildRuntime {
            param($capture, $plan)
            $rows = @(foreach ($slot in (Get-Content $plan -Raw | ConvertFrom-Json)) {
                $mode = $slot.mode
                $modeDir = "$capture/$mode"
                [void][IO.Directory]::CreateDirectory($modeDir)
                $valid = $false
                try {
                    Invoke-LocalCapture $modeDir $buildRuntime @($mode) | Out-Host
                    $v = Get-Content "$modeDir/$buildRuntime/verdict.json" -Raw | ConvertFrom-Json
                    $valid = $true
                    $outcome = if ($mode -eq 'active') {if ($v.attributable_alerts.Count) {'alert'} else {'valid-miss'}}
                               else {if ($v.cohort_alerts.Count) {'control-failed'} else {'control-pass'}}
                } catch {$outcome = $_.Exception.Message}
                [pscustomobject]@{runtime=$buildRuntime; case_id='local_image_query'; mode=$mode;
                    rule_id='a326b83d-b560-be08-8200-0f2cd7ab7ac7'; valid=$valid; outcome=$outcome}
            })
            @{healthy=$true; complete=$true; attempts=$rows}
        }
    }
}
