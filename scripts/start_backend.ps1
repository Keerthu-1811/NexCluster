param([switch]$Foreground)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$python = @('.venv-visteon', '.venv', 'backend/.venv') | ForEach-Object {
    Join-Path $root "$_/Scripts/python.exe"
} | Where-Object { Test-Path -LiteralPath $_ } | Select-Object -First 1
if (-not $python) { throw 'Create a Python virtual environment and install backend/requirements.txt.' }
if ($Foreground) {
    $env:VEHICLE_SOURCE = 'simulation'
    Push-Location (Join-Path $root 'backend')
    try { & $python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 } finally { Pop-Location }
    exit $LASTEXITCODE
}
function Test-Simulation {
    try {
        $spec = Invoke-RestMethod 'http://127.0.0.1:8000/openapi.json' -TimeoutSec 1
        if (-not $spec.paths.'/api/v1/dev/vehicle/state') {
            throw 'Port 8000 is already serving an API without Visteon simulation enabled.'
        }
        return $true
    } catch {
        if ($_.Exception.Message -like 'Port 8000*') { throw }
        return $false
    }
}
if (-not (Test-Simulation)) {
    $oldSource = $env:VEHICLE_SOURCE
    $env:VEHICLE_SOURCE = 'simulation'
    $logDirectory = Split-Path -Parent (Split-Path -Parent $python)
    try {
        $process = Start-Process -FilePath $python -ArgumentList '-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000' -WorkingDirectory (Join-Path $root 'backend') -WindowStyle Hidden -PassThru -RedirectStandardOutput (Join-Path $logDirectory 'visteon-out.log') -RedirectStandardError (Join-Path $logDirectory 'visteon-error.log')
    } finally { $env:VEHICLE_SOURCE = $oldSource }
    $ready = $false
    for ($attempt = 0; $attempt -lt 12 -and -not $process.HasExited; $attempt++) {
        if (Test-Simulation) { $ready = $true; break }
        Start-Sleep -Milliseconds 300
    }
    if (-not $ready) { throw "Backend startup failed. Read $logDirectory\visteon-error.log." }
}
if ((Invoke-RestMethod 'http://127.0.0.1:8000/health' -TimeoutSec 2).status -ne 'ok') {
    throw 'Backend did not pass its health check.'
}
Write-Host 'Simulation backend ready. Open http://127.0.0.1:8000/docs'
