$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = @('.venv-visteon', '.venv', 'backend/.venv') | ForEach-Object {
    Join-Path $root "$_/Scripts/python.exe"
} | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $python) { throw 'Create the Visteon Python virtual environment first.' }
& $python -c 'import PyQt5'
if ($LASTEXITCODE -ne 0) { throw 'Install PyQt5 into the Visteon virtual environment.' }
& "$PSScriptRoot/start_backend.ps1"
& $python (Join-Path $root 'NexCluster/main.py') --ws
exit $LASTEXITCODE
