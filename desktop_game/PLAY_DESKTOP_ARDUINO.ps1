$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
if (!(Test-Path ".venv\Scripts\python.exe")) {
    py -3 -m venv .venv
}
& ".venv\Scripts\python.exe" -m pip install -r requirements.txt
if ($env:VOID_BREAKER_PORT) {
    Write-Host "Using Arduino port $env:VOID_BREAKER_PORT"
} else {
    Write-Host "Arduino auto-detection enabled. Set VOID_BREAKER_PORT if needed, e.g. COM5."
}
& ".venv\Scripts\python.exe" main.py
