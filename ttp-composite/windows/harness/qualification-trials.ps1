# Each repetition gets its own raw export. The single-run layout stays compatible
# with the original qualification archive and its offline auditors.
function Invoke-QualificationTrials($Payload, $Evidence, $Runtime, [scriptblock]$Collect) {
    $spec = Join-Path $Payload 'repetitions.json'
    if (!(Test-Path -LiteralPath $spec)) {
        & $Collect $Evidence
        return
    }
    $trials = Get-Content -LiteralPath $spec -Raw | ConvertFrom-Json
    if ($trials.count -isnot [int] -and $trials.count -isnot [long]) {throw 'Expected integer repetition count'}
    if ($trials.count -lt 1 -or !$env:TELEMETRY_RESULTS_BUCKET -or !$env:TELEMETRY_RESULTS_REGION) {
        throw 'Repeated qualification requires a positive count and the CDK output bucket'
    }
    $first = if ($null -eq $trials.first) {1} else {$trials.first}
    if (($first -isnot [int] -and $first -isnot [long]) -or $first -lt 1) {throw 'Expected positive integer first repetition'}
    if ($env:TELEMETRY_STUDY_PROFILE) {
        $first = [int]$env:TELEMETRY_STUDY_FIRST
        $count = [int]$env:TELEMETRY_STUDY_COUNT
        if ($first -lt 1 -or $count -lt 1 -or ($first + $count - 1) -gt $trials.count) {throw 'Invalid campaign block'}
        $trials.count = $count
    }
    $partition = if ($Runtime) {$Runtime} else {'all'}
    $scratch = New-Item -Force -Type Directory -Path (Join-Path (Split-Path $Evidence) 'trials')
    $incomplete = 0
    $acceptedTotal = 0
    for ($rep = $first; $rep -lt $first + $trials.count; $rep++) {
        $key = "measurements/$partition/rep-$rep"
        if ($env:TELEMETRY_STUDY_PROFILE) {$key = "$env:TELEMETRY_STUDY_PREFIX/profiles/$env:TELEMETRY_STUDY_PROFILE/$key"}
        $receipt = Join-Path $scratch.FullName "rep-$rep.receipt.json"
        $saved = $null
        if (Test-Path $receipt) {
            $saved = Get-Content -LiteralPath $receipt -Raw | ConvertFrom-Json
            if ($saved.repetition -ne $rep -or $saved.partition -ne $partition) {throw "Unexpected receipt at $receipt"}
            if ($saved.complete) {$acceptedTotal += $saved.accepted; continue}
        }
        $trialPath = Join-Path $scratch.FullName ("rep-{0:D4}" -f $rep)
        $restore = $env:TELEMETRY_STUDY_PROFILE -and $saved -and !(Test-Path $trialPath)
        if ($restore) {
            $archive = "$trialPath.restore.tar.gz"
            $staging = "$trialPath.restore"
            if (Test-Path $staging) {Remove-Item -LiteralPath $staging -Recurse -Force}
            [void][IO.Directory]::CreateDirectory($staging)
            try {
                Read-S3Object -BucketName $env:TELEMETRY_RESULTS_BUCKET -Region $env:TELEMETRY_RESULTS_REGION -Key $saved.raw_key -File $archive -ErrorAction Stop | Out-Null
                if ((Get-FileHash $archive).Hash -ne $saved.raw_sha256) {throw "Saved evidence checksum mismatch for $key"}
                & tar.exe -xzf $archive -C $staging
                if ($LASTEXITCODE) {throw "Could not restore evidence for $key"}
                Move-Item -LiteralPath $staging -Destination $trialPath
            } finally {
                if (Test-Path $archive) {Remove-Item -LiteralPath $archive}
                if (Test-Path $staging) {Remove-Item -LiteralPath $staging -Recurse -Force}
            }
        }
        $trial = [IO.Directory]::CreateDirectory($trialPath).FullName
        $success = $false
        $unresolvedSlots = $false
        try {
            & $Collect $trial
            $success = $true
        } catch {
            $unresolvedSlots = $_.Exception.Data.Contains("unresolvedSlots")
            $_ | Out-String | Set-Content "$trial/error.txt"
        }
        $reports = @(Get-ChildItem -LiteralPath $trial -Recurse -File | Where-Object {
            $_.Name -in 'accepted-rows.json','results.json','verdict.json' -and
                $_.FullName.Substring($trial.Length+1) -notmatch '(^|[\\/])capture-\d+[\\/]'
        } | ForEach-Object {
            @{path=$_.FullName.Substring($trial.Length+1); result=(Get-Content -LiteralPath $_.FullName -Raw | ConvertFrom-Json)}
        })
        $validCount = 0
        foreach ($result in $reports) {
            if ($result.path -notlike '*accepted-rows.json') {continue}
            if (@($result.result.attempts | Where-Object {!$_.valid}).Count) {throw 'Invalid observation in accepted index'}
            $validCount += $result.result.attempts.Count
        }
        $acceptedTotal += $validCount
        $archive = "$trial.tar.gz"
        & tar.exe -czf $archive -C $trial .
        if ($LASTEXITCODE) {throw "Could not archive repetition $rep"}
        $rawKey = if (Test-Path $receipt) {"$key/recovery-$((Get-FileHash $archive).Hash).tar.gz"} else {"$key/raw.tar.gz"}
        Write-S3Object -BucketName $env:TELEMETRY_RESULTS_BUCKET -Region $env:TELEMETRY_RESULTS_REGION -Key $rawKey -File $archive -ErrorAction Stop | Out-Null
        $report = @{repetition=$rep; partition=$partition; complete=$success; accepted=$validCount; results=$reports;
                    raw_sha256=(Get-FileHash $archive).Hash; raw_key=$rawKey}
        $report | ConvertTo-Json -Depth 20 -Compress | Set-Content -Encoding UTF8 "$receipt.tmp"
        Write-S3Object -BucketName $env:TELEMETRY_RESULTS_BUCKET -Region $env:TELEMETRY_RESULTS_REGION -Key "$key/receipt.json" -File "$receipt.tmp" -ErrorAction Stop | Out-Null
        Move-Item -Force -LiteralPath "$receipt.tmp" -Destination $receipt
        if (!$success) {
            Remove-Item -LiteralPath $archive
            if (!$unresolvedSlots) {throw "Repetition $rep failed; evidence at $key"}
            $incomplete++
            if ($env:TELEMETRY_STUDY_PROFILE) {Remove-Item -LiteralPath $trial -Recurse -Force}
            continue
        }
        Remove-Item -LiteralPath $archive,$trial -Recurse -Force
    }
    $acceptedTotal | Set-Content "$Evidence/accepted-count.txt"
    if ($incomplete) {throw "$incomplete repetitions have unresolved slots; see the individual receipts"}
}

function Invoke-RepeatedRuntime($Harness, $Programs, $Destination, $Detector, $Cases, $DisposableStage) {
    $expected = @{}
    foreach ($case in $Cases) {
        foreach ($mode in 'active','control') { $expected["$case/$mode"] = @{case_id=$case; mode=$mode} }
    }
    Invoke-MeasurementRounds $Destination @($expected.Values) $Runtime {
        param($capture, $plan)
        & "$Harness/run.ps1" -Programs $Programs -Output $capture -Hayabusa $Detector -PlanFile $plan -ReturnBehaviorFailures -DisposableStage:$DisposableStage | Out-Host
        & python "$Harness/analyze.py" $capture | Out-Host
        # The analyzer also exits nonzero for a valid miss or control alert.
        $q = Get-Content -LiteralPath "$capture/qualification.json" -Raw -ErrorAction Stop | ConvertFrom-Json
        return $q
    }
}

# Slots run in a random order so that position effects (what ran just before, how long the host
# has been measuring) are not confounded with the case or the mode. The order is reproducible:
# it is drawn from the campaign's seed for this host and the label of the capture, and every
# plan-N.json records the order that ran. A run started without a seed draws one and records it.
function Get-StudySeed {
    if (!$env:TELEMETRY_STUDY_SEED) {$env:TELEMETRY_STUDY_SEED = "$([Random]::new().Next())"}
    return $env:TELEMETRY_STUDY_SEED
}
function Get-SeededOrder([object[]]$Items, [string]$Label) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try {$digest = $sha.ComputeHash([Text.Encoding]::UTF8.GetBytes("$(Get-StudySeed)/$Label"))}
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

function Invoke-MeasurementRounds($Destination, $Slots, $BuildName, [scriptblock]$Score) {
    $expected = @{}
    foreach ($slot in $Slots) {
        $key = "$($slot.case_id)/$($slot.mode)"
        if ($expected.ContainsKey($key)) {throw "Duplicate planned measurement $key"}
        $expected[$key] = $slot
    }
    [void][IO.Directory]::CreateDirectory($Destination)
    $index = Join-Path $Destination 'accepted-rows.json'
    $accepted = @{}
    if (Test-Path $index) {
        $prior = Get-Content -LiteralPath $index -Raw | ConvertFrom-Json
        foreach ($row in $prior.attempts) {
            $key = "$($row.case_id)/$($row.mode)"
            if (!$expected.ContainsKey($key) -or !$row.valid -or $accepted.ContainsKey($key) -or ($BuildName -and $row.runtime -ne $BuildName)) {
                throw "Invalid saved measurement $key"
            }
            $accepted[$key] = $row
        }
    }
    $pending = @($expected.Values | Where-Object {!$accepted.ContainsKey("$($_.case_id)/$($_.mode)")} |
        Sort-Object { $_.case_id },{ $_.mode })
    # Continue numbering in the same diagnostic archive during an explicit resume.
    $offset = @(Get-ChildItem -LiteralPath $Destination -File -Filter 'plan-*.json').Count
    for ($attempt = 1; $attempt -le 9 -and $pending.Count; $attempt++) {
        if ($attempt -in 4,7) {Start-Sleep -Seconds 60}
        $number = $offset + $attempt
        $captureName = "capture-$($number-1)"
        $capture = Join-Path $Destination $captureName
        $plan = Join-Path $Destination "plan-$($number-1).json"
        $started = [DateTime]::UtcNow.ToString('o')
        # $pending is in case and mode order here, so the draw depends only on the seed and the label.
        $pending = @(Get-SeededOrder $pending "$env:TELEMETRY_STUDY_PROFILE/$BuildName/$rep/$number")
        ConvertTo-Json -InputObject $pending | Set-Content $plan -Encoding UTF8
        @{runtime=$BuildName; repetition=$rep; attempt=$number; started_utc=$started; slots=$pending; capture=$captureName; order_seed=(Get-StudySeed)} |
            ConvertTo-Json -Depth 4 -Compress | Add-Content "$Destination/started.jsonl" -Encoding UTF8
        $rows = @{}
        $failure = $null
        try {
            $q = & $Score $capture $plan
            if (!$q.complete -or !$q.healthy -or $q.attempts.Count -ne $pending.Count) {throw 'Incomplete or unhealthy capture'}
            foreach ($row in $q.attempts) {
                $key = "$($row.case_id)/$($row.mode)"
                if (!$expected.ContainsKey($key) -or $accepted.ContainsKey($key) -or $rows.ContainsKey($key) -or ($BuildName -and $row.runtime -ne $BuildName)) {
                    throw "Unexpected or duplicate measurement $key"
                }
                $rows[$key] = $row
            }
        } catch {
            $failure = $_.Exception.Message
            $rows.Clear()
        }
        $ended = [DateTime]::UtcNow.ToString('o')
        foreach ($slot in $pending) {
            $key = "$($slot.case_id)/$($slot.mode)"
            $row = $rows[$key]
            $valid = $null -ne $row -and $row.valid
            $reason = if ($failure) {$failure} else {$row.outcome}
            @{case_id=$slot.case_id; mode=$slot.mode; runtime=$BuildName; repetition=$rep; attempt=$number;
              started_utc=$started; ended_utc=$ended; valid=$valid; reason=$reason; capture=$captureName} |
                ConvertTo-Json -Compress | Add-Content "$Destination/attempts.jsonl" -Encoding UTF8
            if ($valid) {
                $row | Add-Member NoteProperty capture $captureName
                $accepted[$key] = $row
            }
        }
        $pending = @($pending | Where-Object {!$accepted.ContainsKey("$($_.case_id)/$($_.mode)")} |
            Sort-Object { $_.case_id },{ $_.mode })
        @{expected=$expected.Count; attempts=@($accepted.Values); unresolved=$pending} |
            ConvertTo-Json -Depth 12 | Set-Content "$index.tmp" -Encoding UTF8
        if ([IO.File]::Exists($index)) {[IO.File]::Replace("$index.tmp", $index, "$index.bak"); Remove-Item -LiteralPath "$index.bak"}
        else {[IO.File]::Move("$index.tmp", $index)}
    }
    if ($pending.Count) {
        $errorRecord = [System.InvalidOperationException]::new("$($pending.Count) slots unresolved after nine attempts")
        $errorRecord.Data.Add("unresolvedSlots", $true)
        throw $errorRecord
    }
}
