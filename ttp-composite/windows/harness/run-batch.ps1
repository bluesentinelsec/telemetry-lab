[CmdletBinding()]
param([Parameter(Mandatory)][string]$Programs, [Parameter(Mandatory)][string]$Output,
      [Parameter(Mandatory)][string]$PlanFile, [string]$Fixtures)
& "$PSScriptRoot/run.ps1" -Programs $Programs -Output $Output -PlanFile $PlanFile -ReturnBehaviorFailures
