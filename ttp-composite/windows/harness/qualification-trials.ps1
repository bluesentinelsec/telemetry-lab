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
    $partition = if ($Runtime) {$Runtime} else {'all'}
    $scratch = New-Item -Type Directory -Path (Join-Path (Split-Path $Evidence) 'trials')
    $incomplete = 0
    for ($rep = $first; $rep -lt $first + $trials.count; $rep++) {
        $trial = (New-Item -Type Directory -Path (Join-Path $scratch.FullName ("rep-{0:D4}" -f $rep))).FullName
        $key = "measurements/$partition/rep-$rep"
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
            $_.Name -in 'accepted-rows.json','results.json','verdict.json'
        } | ForEach-Object {
            @{path=$_.FullName.Substring($trial.Length+1); result=(Get-Content -LiteralPath $_.FullName -Raw | ConvertFrom-Json)}
        })
        $archive = "$trial.tar.gz"
        & tar.exe -czf $archive -C $trial .
        if ($LASTEXITCODE) {throw "Could not archive repetition $rep"}
        Write-S3Object -BucketName $env:TELEMETRY_RESULTS_BUCKET -Region $env:TELEMETRY_RESULTS_REGION -Key "$key/raw.tar.gz" -File $archive -ErrorAction Stop | Out-Null
        $report = @{repetition=$rep; partition=$partition; complete=$success; results=$reports;
                    raw_sha256=(Get-FileHash $archive).Hash; raw_key="$key/raw.tar.gz"}
        $receipt = "$trial.receipt.json"
        $report | ConvertTo-Json -Depth 20 -Compress | Set-Content -Encoding UTF8 $receipt
        Write-S3Object -BucketName $env:TELEMETRY_RESULTS_BUCKET -Region $env:TELEMETRY_RESULTS_REGION -Key "$key/receipt.json" -File $receipt -ErrorAction Stop | Out-Null
        if (!$success) {
            if (!$unresolvedSlots) {throw "Repetition $rep failed; evidence at $key"}
            $incomplete++
        }
        Remove-Item -LiteralPath $archive,$trial -Recurse -Force
    }
    if ($incomplete) {throw "$incomplete repetitions have unresolved slots; see the individual receipts"}
}

function Invoke-RepeatedRuntime($Harness, $Programs, $Destination, $Detector, $Cases, $DisposableStage) {
    $expected = @{}
    foreach ($case in $Cases) {
        foreach ($mode in 'active','control') { $expected["$case/$mode"] = @{case_id=$case; mode=$mode} }
    }
    $accepted = @{}
    $pending = @($expected.Values | Sort-Object { $_.case_id },{ $_.mode })
    $null = New-Item -ItemType Directory -Path $Destination
    for ($attempt = 0; $attempt -le 3 -and $pending.Count; $attempt++) {
        $capture = Join-Path $Destination "capture-$attempt"
        $plan = Join-Path $Destination "plan-$attempt.json"
        ConvertTo-Json -InputObject $pending | Set-Content $plan -Encoding UTF8
        & "$Harness/run.ps1" -Programs $Programs -Output $capture -Hayabusa $Detector -PlanFile $plan -ReturnBehaviorFailures -DisposableStage:$DisposableStage
        & python "$Harness/analyze.py" $capture
        if (!(Test-Path "$capture/qualification.json")) {throw "No scored capture at $capture"}
        $q = Get-Content -Raw "$capture/qualification.json" | ConvertFrom-Json
        if (!$q.complete -or $q.attempts.Count -ne $pending.Count) {throw 'Incomplete capture plan'}
        foreach ($r in $q.attempts) {
            $key = "$($r.case_id)/$($r.mode)"
            if (!$expected.ContainsKey($key) -or $accepted.ContainsKey($key)) {throw "Unexpected or repeated accepted slot $key"}
            if ($q.healthy -and $r.valid) {
                $r | Add-Member NoteProperty capture "capture-$attempt"
                $accepted[$key] = $r
            }
        }
        $pending = @($pending | Where-Object {!$accepted.ContainsKey("$($_.case_id)/$($_.mode)")})
    }
    @{expected=$expected.Count; attempts=@($accepted.Values); unresolved=$pending} |
        ConvertTo-Json -Depth 12 | Set-Content "$Destination/accepted-rows.json" -Encoding UTF8
    if ($pending.Count) {
        $errorRecord = [System.InvalidOperationException]::new("$($pending.Count) slots unresolved after bounded replacement")
        $errorRecord.Data.Add("unresolvedSlots", $true)
        throw $errorRecord
    }
}
