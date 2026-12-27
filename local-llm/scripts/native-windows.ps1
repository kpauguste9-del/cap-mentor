# ============================================================
#  native-windows.ps1 — installer Ollama + LiteLLM sans Docker
#  A lancer dans PowerShell (pas besoin d'admin pour LiteLLM,
#  winget peut demander une confirmation pour Ollama).
#
#  Usage :
#    cd local-llm
#    powershell -ExecutionPolicy Bypass -File .\scripts\native-windows.ps1
#  ou, profil "light" (PC modeste) :
#    powershell -ExecutionPolicy Bypass -File .\scripts\native-windows.ps1 -Profil light
# ============================================================
param([string]$Profil = "standard")

$ErrorActionPreference = "Stop"
$Racine = Split-Path -Parent $PSScriptRoot
Set-Location $Racine

function Info($m) { Write-Host "`n== $m" -ForegroundColor Cyan }
function Ok($m)   { Write-Host "   $m" -ForegroundColor Green }

# ---------- 1. Ollama ----------
Info "1/4 Installation d'Ollama"
if (Get-Command ollama -ErrorAction SilentlyContinue) {
    Ok "deja installe : $((ollama --version) 2>$null | Select-Object -First 1)"
} else {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        Write-Host "winget absent : telecharge Ollama sur https://ollama.com/download puis relance." -ForegroundColor Red
        exit 1
    }
    winget install --id Ollama.Ollama -e --accept-source-agreements --accept-package-agreements
    $env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" +
                [System.Environment]::GetEnvironmentVariable("Path","User")
    if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
        Write-Host "Ollama installe mais pas dans le PATH : ferme et rouvre PowerShell, puis relance ce script." -ForegroundColor Yellow
        exit 1
    }
}

# ---------- 2. serveur Ollama ----------
Info "2/4 Verification du serveur Ollama (port 11434)"
$upi = $false
for ($i = 0; $i -lt 30; $i++) {
    try { Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 2 | Out-Null; $upi = $true; break } catch { Start-Sleep 1 }
}
if (-not $upi) {
    Info "Demarrage de ollama serve en arriere-plan"
    Start-Process -FilePath "ollama" -ArgumentList "serve" -WindowStyle Hidden
    for ($i = 0; $i -lt 30; $i++) {
        try { Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 2 | Out-Null; $upi = $true; break } catch { Start-Sleep 1 }
    }
}
if (-not $upi) { Write-Host "Ollama ne repond pas sur 11434." -ForegroundColor Red; exit 1 }
Ok "serveur actif"

# ---------- 3. modeles ----------
Info "3/4 Telechargement des modeles (profil: $Profil)"
$listes = @{
    light    = @("mistral:7b")
    standard = @("mistral-small:24b", "deepseek-r1:8b", "nomic-embed-text")
    heavy    = @("mistral-small:24b", "deepseek-r1:32b", "nomic-embed-text")
}
$modeles = if ($listes.ContainsKey($Profil)) { $listes[$Profil] } else { $Profil -split "\s+" }
foreach ($m in $modeles) { Write-Host "   -> $m"; ollama pull $m }

# ---------- 4. LiteLLM ----------
Info "4/4 Installation de LiteLLM (passerelle OpenAI + cle API)"
if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "Python 3.10+ requis : winget install Python.Python.3.12" -ForegroundColor Red
    exit 1
}
if (-not (Test-Path ".venv")) { python -m venv .venv }
& ".\.venv\Scripts\python.exe" -m pip install -q --upgrade pip setuptools wheel
& ".\.venv\Scripts\python.exe" -m pip install -q "litellm[proxy]" uvicorn

$envFichier = Join-Path $Racine ".env.natif"
if (Test-Path $envFichier) {
    $ligne = Get-Content $envFichier | Where-Object { $_ -match "^LITELLM_MASTER_KEY=" }
    $cle = ($ligne -split "=", 2)[1]
} else {
    $hex = -join ((1..48) | ForEach-Object { "0123456789abcdef"[(Get-Random -Max 16)] })
    $cle = "sk-master-$hex"
    "LITELLM_MASTER_KEY=$cle" | Out-File -FilePath $envFichier -Encoding ascii -NoNewline
}
$cle | Out-File -FilePath ".last-key" -Encoding ascii -NoNewline

Write-Host "`n================= TOUT EST PRET =================" -ForegroundColor Green
Write-Host "  Flowise / n8n : Base URL = http://localhost:4000/v1"
Write-Host "                  API Key  = $cle"
Write-Host ""
Write-Host "  Demarrer la passerelle (garde cette fenetre ouverte) :" -ForegroundColor Yellow
Write-Host "    .\scripts\start-litellm.ps1"
Write-Host "================================================="
