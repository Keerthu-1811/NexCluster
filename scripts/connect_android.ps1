param([string]$Device)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/android_tools.ps1"
$serial = Get-AndroidDevice $Device
& $adb -s $serial reverse tcp:8000 tcp:8000
if ($LASTEXITCODE -ne 0) { throw 'ADB reverse failed.' }
Write-Host "Port 8000 forwarded for $serial"
