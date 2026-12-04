function Get-QualificationProfile([string[]]$CaseIds) {
    if ('blocked_executable' -in $CaseIds) {
        if (@($CaseIds | Select-Object -Unique).Count -ne 1) {
            throw 'The supplemental executable case requires its own qualification'
        }
        return @{name='blocking-executable'; sha256='6da28ccd405285277eea35f2e45a724a3440fe322a7c624e19ade3b07b4805a6'}
    }
    if ('blocked_marker' -in $CaseIds) {
        if (@($CaseIds | Select-Object -Unique).Count -ne 1) {
            throw 'The supplemental blocking case requires its own qualification'
        }
        return @{name='blocking-marker'; sha256='e9844c4ba1991a1ea918a66c4a1ca44c1da3fe9cfcee3270fc7d91581e2aa700'}
    }
    return @{name='workspace-event29'; sha256='d2248276a6b7f2259ed4ff0273eb9fc77bd76d4051a88a0103745139e612cf96'}
}
