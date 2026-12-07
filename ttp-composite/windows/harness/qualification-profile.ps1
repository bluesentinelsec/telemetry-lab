function Get-QualificationProfile([string[]]$CaseIds) {
    if ('blocked_executable' -in $CaseIds) {
        if (@($CaseIds | Select-Object -Unique).Count -ne 1) {
            throw 'The supplemental executable case requires its own qualification'
        }
        return @{name='blocking-executable'; sha256='543656d5fd21ac1ab7cf695f48e255cd26cfa437845415a82301705284ea359e'}
    }
    return @{name='workspace-event29'; sha256='d2248276a6b7f2259ed4ff0273eb9fc77bd76d4051a88a0103745139e612cf96'}
}
