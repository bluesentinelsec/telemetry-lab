function Get-QualificationProfile([string[]]$CaseIds) {
    if ('blocked_marker' -in $CaseIds) {
        if (@($CaseIds | Select-Object -Unique).Count -ne 1) {
            throw 'The supplemental blocking case requires its own qualification'
        }
        return @{name='blocking-marker'; sha256='e9844c4ba1991a1ea918a66c4a1ca44c1da3fe9cfcee3270fc7d91581e2aa700'}
    }
    return @{name='frozen'; sha256='e7eac2830897792eb7621ae0fd6b5ccfa6827db532c8e51940dddcf182fedb21'}
}
