# ============================================================
#  start-litellm.ps1 — demarre la passerelle (mode natif Windows)
#  A laisser tourner dans sa fenetre PowerShell.
# ============================================================
$ErrorActionPreference = "Stop"
$Racine = Split-Path -Parent $PSScriptRoot
Set-Location $Racine

if (-not (Test-Path ".env.natif")) {
    Write-Host ".env.natif absent : lance d'abord .\scripts\native-windows.ps1" -ForegroundColor Red
    exit 1
}
$ligne = Get-Content ".env.natif" | Where-Object { $_ -match "^LITELLM_MASTER_KEY=" }
$env:LITELLM_MASTER_KEY = ($ligne -split "=", 2)[1]

try {
    if (-not (Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 3)) { throw "ollama down" }
} catch {
    Write-Host "Ollama ne repond pas : demarrage..." -ForegroundColor Yellow
    Start-Process -FilePath "ollama" -ArgumentList "serve" -WindowStyle Hidden
    Start-Sleep 5
}

Write-Host "LiteLLM sur http://localhost:4000/v1  (Ctrl+C pour arreter)" -ForegroundColor Green
Write-Host "Cle maitresse : $env:LITELLM_MASTER_KEY" -ForegroundColor DarkGray

& ".\.venv\Scripts\litellm.exe" --config ".\litellm\config.natif.yaml" --port 4000
