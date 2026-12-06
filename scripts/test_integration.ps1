$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = @('.venv-visteon', '.venv', 'backend/.venv') | ForEach-Object {
    Join-Path $root "$_/Scripts/python.exe"
} | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $python) { throw 'Create a Python virtual environment and install backend/requirements.txt and backend/requirements-test.txt.' }
Push-Location (Join-Path $root 'backend')
try { & $python -m pytest -q } finally { Pop-Location }
exit $LASTEXITCODE
