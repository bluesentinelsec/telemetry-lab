$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/../../ttp-composite/windows/harness/qualification-trials.ps1"
$root = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
$slots = @('active','control' | ForEach-Object {@{case_id='probe'; mode=$_}})
$script:delays = @()
function Start-Sleep([int]$Seconds) {$script:delays += $Seconds}
try {
    foreach ($exhaust in $false,$true) {
        $dest = "$root/$exhaust"
        $script:calls = 0
        $script:acceptOn = if ($exhaust) {10} else {9}
        $score = {
            param($capture, $plan)
            $script:calls++
            $planned = Get-Content $plan -Raw | ConvertFrom-Json
            if ($script:calls -gt 1 -and 'control' -in $planned.mode) {throw 'Accepted control was repeated'}
            if ($script:calls -eq 2) {throw 'Injected collector outage'}
            $rows = @(foreach ($slot in $planned) {
                [pscustomobject]@{runtime='runtime'; case_id='probe'; mode=$slot.mode; valid=($slot.mode -eq 'control' -or $script:calls -ge $script:acceptOn);
                    outcome=$(if ($slot.mode -eq 'control') {'control-pass'} else {'valid-miss'})}
            })
            @{healthy=$true; complete=$true; attempts=$rows}
        }
        $rejected = $false
        try {Invoke-MeasurementRounds $dest $slots 'runtime' $score}
        catch {if (!$_.Exception.Data.Contains('unresolvedSlots')) {throw}; $rejected = $true}
        if ($rejected -ne $exhaust -or $script:calls -ne 9) {
            Get-Content "$dest/attempts.jsonl" | Write-Output
            throw "Expected exhaustion=$exhaust, got exhaustion=$rejected after $script:calls calls"
        }
        $index = Get-Content "$dest/accepted-rows.json" -Raw | ConvertFrom-Json
        if ($index.attempts.Count -ne (2 - [int]$exhaust)) {throw 'Invalid accepted count'}
        $log = @(Get-Content "$dest/attempts.jsonl" | ForEach-Object {$_ | ConvertFrom-Json})
        if ($log.Count -ne 10 -or 'Injected collector outage' -notin $log.reason) {throw 'Missing audit history'}
        Invoke-MeasurementRounds $dest $slots 'runtime' $score
        $index = Get-Content "$dest/accepted-rows.json" -Raw | ConvertFrom-Json
        if ($index.attempts.Count -ne 2 -or $index.unresolved.Count -ne 0 -or
            $script:calls -ne (9 + [int]$exhaust)) {throw 'Resume repeated or lost a measurement'}
    }
    if (($script:delays -join ',') -ne '60,60,60,60') {throw 'Expected one minute between rounds'}
} finally {
    if (Test-Path $root) {Remove-Item -LiteralPath $root -Recurse -Force}
}
