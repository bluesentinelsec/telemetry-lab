param([string]$Payload, [string]$Output, [switch]$DisposableStage)
$ErrorActionPreference = 'Stop'
$log = 'Microsoft-Windows-Sysmon/Operational'
$lab = 'C:\lab\blocking-probe'
$evidence = (New-Item -Type Directory "$Output/evidence" -Force).FullName
$tool = "$Payload/sdelete64.exe"
Start-Transcript "$evidence/pilot.txt"
try {
    New-Item -Type Directory $lab | Out-Null
    Expand-Archive "$Payload/sysmon.zip" "$Output/sysmon"
    Expand-Archive "$Payload/detector.zip" "$Output/detector"
    $sensor = "$Output/sysmon/Sysmon64.exe"
    if ((Get-FileHash $sensor).Hash -ne '83d31f2478dc6716cfdbf69e5c384bf043072b5f0d8d7b2eea365f709fda4352') { throw 'Wrong sensor' }
    if ((Get-FileHash $tool).Hash -ne 'a371980f5893f4ecf3b06b6cde388dc9c6ac2d311b7b5708d61eafa84c5c0b41') { throw 'Wrong vendor' }
    $sig = Get-AuthenticodeSignature $tool
    if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'CN=Microsoft Corporation') { throw 'Vendor signature' }
    & $sensor -accepteula -i "$Payload/marker.xml"
    if ($LASTEXITCODE) { throw 'Sensor install' }
    Start-Sleep 4
    $low = (Get-WinEvent -LogName $log -MaxEvents 1).RecordId
    fltmc instances | Out-File "$evidence/filters.txt"
    Get-Volume -DriveLetter C | Select-Object FileSystemType,AllocationUnitSize,HealthStatus | ConvertTo-Json | Set-Content "$evidence/volume.json"
    $bytes = New-Object byte[] 8192
    [Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
    $marker = Join-Path $lab 'marker.txt'
    foreach ($trial in 'A1-marker','B-reference','A2-marker') {
        $policy = "$Payload/$(($trial -split '-')[1]).xml"
        & $sensor -c $policy
        if ($LASTEXITCODE) { throw 'Sensor reload' }
        Start-Sleep 4
        & $sensor -c | Out-File "$evidence/$trial-config.txt"
        if ($LASTEXITCODE) { throw 'Live sensor inspection failed' }
        $live = (Get-Content -Raw "$evidence/$trial-config.txt") -replace "`0",''
        $digest = (Get-FileHash $policy).Hash
        if ($live -notmatch $digest) { throw 'Live XML hash mismatch' }
        Copy-Item $policy "$evidence/$trial.xml"
        $slot = (New-Item -Type Directory "$lab/$trial").FullName
        $pe = Join-Path $slot 'KnownRansomware.exe'
        $ordinary = Join-Path $slot 'ordinary.txt'
        [IO.File]::WriteAllBytes($ordinary,$bytes)
        [IO.File]::Delete($ordinary)
        $copyError = $null
        try { [IO.File]::Copy("$env:SystemRoot/System32/hostname.exe",$pe) } catch { $copyError = $_.Exception.GetBaseException().Message }
        if (Test-Path -LiteralPath $marker) { throw 'Marker occupied' }
        [IO.File]::WriteAllBytes($marker,$bytes)
        $before = (Get-FileHash $marker).Hash
        $attributes = (Get-Item -LiteralPath $marker).Attributes.ToString()
        $trace = "MarkerIO-$trial"
        $traceFile = "$Output/$trial-fileio.etl"
        & logman start $trace -p Microsoft-Windows-Kernel-File 0xffffffffffffffff 5 -o $traceFile -f bincirc -max 32 -ets
        $traceStarted = $LASTEXITCODE -eq 0
        try {
            $vendor = Start-Process -FilePath $tool -ArgumentList @('-accepteula','-nobanner',$marker) -Wait -PassThru
        } finally {
            if ($traceStarted) {
                & logman stop $trace -ets
                if (!$LASTEXITCODE -and (Test-Path $traceFile)) { Copy-Item $traceFile "$evidence/$trial-fileio.etl" }
            }
        }
        $after = if (Test-Path -LiteralPath $marker) { (Get-FileHash $marker).Hash } else { $null }
        [ordered]@{trial=$trial; policy_sha256=$digest; vendor_pid=$vendor.Id; vendor_exit=$vendor.ExitCode;
          marker=$marker; before=$before; after=$after; attributes=$attributes; ordinary_removed=!(Test-Path $ordinary);
          pe=$pe; pe_exists=(Test-Path $pe); pe_copy_error=$copyError} |
          ConvertTo-Json | Set-Content "$evidence/$trial.json"
        if ($after) { [IO.File]::Delete($marker) }
        Start-Sleep 4
    }
} finally {
    if ($null -ne $low) {
        Start-Sleep 12
        & wevtutil epl $log "$evidence/sysmon.evtx" "/q:*[System[EventRecordID > $low]]"
        if ($LASTEXITCODE) { throw 'Raw export failed' }
    }
    if (Test-Path "$evidence/sysmon.evtx") {
        Push-Location "$Output/detector"
        try {
            foreach ($sample in 'lab','published') {
                $scan = if ($sample -eq 'lab') { @('-f',"$evidence/sysmon.evtx") } else { @('-J','-f',"$Payload/published.jsonl") }
                & '.\hayabusa-4.1.0-win-x64.exe' dfir-timeline @scan -m low -p all-field-info --no-wizard -o "$evidence/$sample-alerts.csv" > "$evidence/$sample-detector.log"
                if ($LASTEXITCODE) { throw "Detector failed on $sample" }
            }
        } finally { Pop-Location }
    }
    Stop-Transcript
}
