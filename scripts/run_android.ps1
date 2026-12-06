param([string]$Device)
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/android_tools.ps1"
$serial = Get-AndroidDevice $Device
$flutter = Join-Path $properties['flutter.sdk'] 'bin/flutter.bat'
if (-not (Test-Path -LiteralPath $flutter)) { throw 'Flutter was not found under flutter.sdk in android/local.properties.' }
& "$PSScriptRoot/start_backend.ps1"
& "$PSScriptRoot/connect_android.ps1" -Device $serial
Push-Location $mobile
try { & $flutter run -d $serial --dart-define=TRANSPORT=http } finally { Pop-Location }
exit $LASTEXITCODE
