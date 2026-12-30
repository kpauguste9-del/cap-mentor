<#
.SYNOPSIS
    Enregistre la décision de validation humaine (VALIDATED ou REJECTED) pour une fiche candidate.
    Aucune source ne peut être utilisée pour la collecte sans validation humaine préalable.
#>
param(
    [Parameter(Mandatory = $true)][string]$FicheId,
    [Parameter(Mandatory = $true)][ValidateSet("VALIDATED", "REJECTED")][string]$Decision,
    [Parameter(Mandatory = $true)][string]$Reviewer,
    [string]$Reason = "",
    [string]$QueuePath = "decouverte/validation_queue.json",
    [string]$HistoryPath = "decouverte/validation_history.json"
)

$ErrorActionPreference = "Stop"

if ($Decision -eq "REJECTED" -and [string]::IsNullOrWhiteSpace($Reason)) {
    throw "Un motif de rejet (-Reason) est obligatoire lorsque Decision = REJECTED."
}

if (-not (Test-Path $QueuePath)) {
    throw "File de validation introuvable : $QueuePath"
}

$Queue = @(Get-Content $QueuePath -Raw -Encoding UTF8 | ConvertFrom-Json)
$Found = $false
$NowUtc = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")

foreach ($item in $Queue) {
    if ($item.fiche_id -eq $FicheId) {
        $item.validation_status = $Decision
        $item.validated_by = $Reviewer
        $item.validated_at_utc = $NowUtc
        if ($Decision -eq "REJECTED") {
            $item.rejection_reason = $Reason
        } else {
            $item.rejection_reason = $null
        }
        $Found = $true
        break
    }
}

if (-not $Found) {
    throw "Fiche '$FicheId' introuvable dans $QueuePath"
}

$Queue | ConvertTo-Json -Depth 10 | Set-Content $QueuePath -Encoding UTF8

$History = @()
if (Test-Path $HistoryPath) {
    $History = @(Get-Content $HistoryPath -Raw -Encoding UTF8 | ConvertFrom-Json)
}
$History += [PSCustomObject]@{
    fiche_id = $FicheId
    decision = $Decision
    reviewer = $Reviewer
    reason = $Reason
    decided_at_utc = $NowUtc
}
$History | ConvertTo-Json -Depth 10 | Set-Content $HistoryPath -Encoding UTF8

Write-Host "Décision enregistrée pour '$FicheId' : $Decision par $Reviewer ($NowUtc)."
