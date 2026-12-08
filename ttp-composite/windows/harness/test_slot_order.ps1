# Checks the seeded slot order used by Invoke-MeasurementRounds. Run with Windows PowerShell.
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/qualification-trials.ps1"
function Assert([bool]$Condition, [string]$Message) {if (!$Condition) {throw $Message}}
function Keys($Slots) {@($Slots | ForEach-Object {"$($_.case_id)/$($_.mode)"}) -join ','}
$slots = @(foreach ($case in 'a','b','c','d','e','f','g','h','i','j','k','l') {foreach ($mode in 'active','control') {@{case_id=$case; mode=$mode}}})

$env:TELEMETRY_STUDY_SEED = '12345'
$first = @(Get-SeededOrder $slots 'standard/ucrt/1/1')
$sorted = Keys $slots
Assert ($first.Count -eq $slots.Count) 'The order must keep every slot'
Assert ((Keys $slots) -eq $sorted) 'The input must not be reordered'
Assert ((Keys ($first | Sort-Object { $_.case_id },{ $_.mode })) -eq $sorted) 'The order must be a permutation of the slots'
Assert ((Keys $first) -ne $sorted) 'The order must not be the sorted order'
Assert ((Keys $first) -eq (Keys @(Get-SeededOrder $slots 'standard/ucrt/1/1'))) 'The same seed and label must give the same order'
Assert ((Keys $first) -ne (Keys @(Get-SeededOrder $slots 'standard/ucrt/2/1'))) 'Another repetition must give another order'
Assert ((Keys $first) -ne (Keys @(Get-SeededOrder $slots 'standard/msvcrt/1/1'))) 'Another build must give another order'
$env:TELEMETRY_STUDY_SEED = '54321'
Assert ((Keys $first) -ne (Keys @(Get-SeededOrder $slots 'standard/ucrt/1/1'))) 'Another host seed must give another order'

# Every slot should lead about equally often over many draws.
$lead = @{}
foreach ($n in 1..2400) {$k = Keys @((Get-SeededOrder $slots "standard/ucrt/$n/1")[0]); $lead[$k] = 1 + [int]$lead[$k]}
Assert ($lead.Count -eq $slots.Count) 'Every slot must be able to run first'
Assert ((($lead.Values | Measure-Object -Minimum).Minimum -ge 60) -and (($lead.Values | Measure-Object -Maximum).Maximum -le 150)) 'First position must be close to uniform'

# One slot and no slots are returned unchanged; a run without a seed draws and records one.
Assert (@(Get-SeededOrder @($slots[0]) 'x').Count -eq 1) 'A single slot must survive'
Assert (@(Get-SeededOrder @() 'x').Count -eq 0) 'No slots must give no slots'
Remove-Item Env:TELEMETRY_STUDY_SEED
Assert ((Get-StudySeed) -match '^[0-9]+$' -and $env:TELEMETRY_STUDY_SEED -eq (Get-StudySeed)) 'A missing seed must be drawn once and kept'
'slot order checks passed'
