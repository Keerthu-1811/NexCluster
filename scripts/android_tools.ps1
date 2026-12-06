$root = Split-Path -Parent $PSScriptRoot
$mobile = Join-Path $root 'visteon_app'
$properties = @{}
foreach ($line in Get-Content -LiteralPath (Join-Path $mobile 'android/local.properties') -ErrorAction Stop) {
    if ($line -match '^([^=]+)=(.+)$') {
        $properties[$Matches[1]] = $Matches[2].Replace('\\','\').Replace('\:',':')
    }
}
function Get-AndroidDevice([string]$Device) {
    $script:adb = Join-Path $properties['sdk.dir'] 'platform-tools/adb.exe'
    if (-not (Test-Path -LiteralPath $adb)) { throw 'ADB was not found under sdk.dir in android/local.properties.' }
    $inventory = & $adb devices
    if ($LASTEXITCODE -ne 0) { throw 'ADB failed to list devices.' }
    $devices = @($inventory | ForEach-Object { if ($_ -match '^(\S+)\s+device\s*$') { $Matches[1] } })
    if ($Device) {
        if ($Device -notin $devices) { throw "Device $Device is offline or unauthorized." }
        return $Device
    }
    if ($devices.Count -ne 1) { throw "Expected one device. Pass -Device SERIAL. Available: $($devices -join ', ')" }
    return $devices[0]
}
