<#
.SYNOPSIS
    Découverte automatique reproductible et versionnée de nouvelles sources publiques (Maroc - économie, prix, marchés).
    Aucun candidat découvert n'est validé automatiquement : tous passent en file de validation humaine.
#>
param(
    [string]$ConfigPath = "config/discovery_sources.json",
    [string]$OutputRoot = "decouverte",
    [switch]$SkipHttpProbe
)

$ErrorActionPreference = "Stop"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

$RunTimestampUtc = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ")
$RunId = (Get-Date).ToUniversalTime().ToString("yyyyMMdd-HHmmssZ")

if (-not (Test-Path $ConfigPath)) {
    throw "Fichier de configuration introuvable : $ConfigPath"
}

$Config = Get-Content $ConfigPath -Raw -Encoding UTF8 | ConvertFrom-Json

$RunDir = Join-Path $OutputRoot "runs/$RunId"
New-Item -ItemType Directory -Force -Path $RunDir | Out-Null

# Charger les URLs déjà connues (registre existant + file de validation)
$KnownUrls = @{}
$ExistingCandidatesPath = Join-Path $OutputRoot "candidates.json"
if (Test-Path $ExistingCandidatesPath) {
    try {
        $existing = Get-Content $ExistingCandidatesPath -Raw -Encoding UTF8 | ConvertFrom-Json
        foreach ($item in $existing) {
            if ($item.url) {
                $norm = ($item.url.Trim().TrimEnd('/')).ToLowerInvariant()
                $KnownUrls[$norm] = "Déjà présent dans decouverte/candidates.json"
            }
        }
    } catch {
        Write-Warning "Impossible de lire $ExistingCandidatesPath : $_"
    }
}

$ValidationQueuePath = Join-Path $OutputRoot "validation_queue.json"
$ExistingQueue = @()
if (Test-Path $ValidationQueuePath) {
    try {
        $ExistingQueue = @(Get-Content $ValidationQueuePath -Raw -Encoding UTF8 | ConvertFrom-Json)
        foreach ($q in $ExistingQueue) {
            foreach ($dist in $q.distributions) {
                if ($dist.url) {
                    $norm = ($dist.url.Trim().TrimEnd('/')).ToLowerInvariant()
                    if (-not $KnownUrls.ContainsKey($norm)) {
                        $KnownUrls[$norm] = "Déjà en file de validation ($($q.validation_status))"
                    }
                }
            }
        }
    } catch {
        Write-Warning "Impossible de lire $ValidationQueuePath : $_"
    }
}

function Normalize-Url {
    param([string]$Url)
    if ([string]::IsNullOrWhiteSpace($Url)) { return "" }
    return ($Url.Trim().TrimEnd('/')).ToLowerInvariant()
}

function Test-HttpAccessible {
    param([string]$Url)
    if ($SkipHttpProbe) {
        return @{ accessible = $null; http_status = $null; reason = "Sonde HTTP ignorée (-SkipHttpProbe)" }
    }
    try {
        $req = [System.Net.HttpWebRequest]::Create($Url)
        $req.Method = "HEAD"
        $req.Timeout = 6000
        $req.AllowAutoRedirect = $true
        $req.UserAgent = "Nyota-Data-Discovery/1.0"
        $resp = $req.GetResponse()
        $code = [int]$resp.StatusCode
        $resp.Close()
        return @{ accessible = ($code -ge 200 -and $code -lt 400); http_status = $code; reason = "HTTP $code OK" }
    } catch [System.Net.WebException] {
        $resp = $_.Exception.Response
        if ($resp) {
            $code = [int]$resp.StatusCode
            $resp.Close()
            if ($code -eq 405 -or $code -eq 403) {
                return @{ accessible = $false; http_status = $code; reason = "HTTP $code (HEAD refusé ou accès restreint)" }
            }
            return @{ accessible = $false; http_status = $code; reason = "HTTP $code : $($_.Exception.Message)" }
        }
        return @{ accessible = $false; http_status = $null; reason = "Erreur réseau/timeout : $($_.Exception.Message)" }
    } catch {
        return @{ accessible = $false; http_status = $null; reason = "Erreur sonde : $($_.Exception.Message)" }
    }
}

function Compute-Score {
    param(
        [string]$Title,
        [string]$Notes,
        [string]$Domain,
        [string]$Format,
        [string]$FreshnessDate,
        [object]$Rules
    )
    $pertinence = 0
    $fiabilite = 0
    $reasons = @()

    $text = ("$Title $Notes").ToLowerInvariant()
    $matchedKw = @()
    foreach ($kw in $Rules.relevant_keywords) {
        if ($text -match [regex]::Escape($kw.ToLowerInvariant())) {
            $matchedKw += $kw
        }
    }
    if ($matchedKw.Count -gt 0) {
        $pts = [Math]::Min(50, $matchedKw.Count * 12)
        $pertinence += $pts
        $reasons += "Pertinence (+$pts): mots-clés détectés [$($matchedKw -join ', ')]"
    } else {
        $reasons += "Pertinence (+0): aucun mot-clé économique/prix/marché détecté (risque de faux positif)"
    }

    $isOfficial = $false
    foreach ($od in $Rules.official_domains) {
        if ($Domain -like "*$od*") {
            $isOfficial = $true
            break
        }
    }
    if ($isOfficial) {
        $fiabilite += 40
        $reasons += "Fiabilité (+40): domaine officiel/institutionnel ($Domain)"
    } else {
        $reasons += "Fiabilité (+0): domaine non reconnu comme officiel ($Domain)"
    }

    $fmtUpper = if ($Format) { $Format.ToUpperInvariant() } else { "" }
    if ($Rules.preferred_formats -contains $fmtUpper) {
        $fiabilite += 30
        $reasons += "Fiabilité (+30): format structuré exploitable ($fmtUpper)"
    } elseif ($fmtUpper) {
        $fiabilite += 10
        $reasons += "Fiabilité (+10): format $fmtUpper (structuration limitée)"
    } else {
        $reasons += "Fiabilité (+0): format non spécifié"
    }

    if ($FreshnessDate -match "(\d{4})") {
        $yr = [int]$Matches[1]
        if ($yr -ge $Rules.min_year_fresh) {
            $fiabilite += 30
            $reasons += "Fraîcheur (+30): donnée récente ($yr >= $($Rules.min_year_fresh))"
        } else {
            $fiabilite += 10
            $reasons += "Fraîcheur (+10): donnée ancienne ($yr < $($Rules.min_year_fresh))"
        }
    } else {
        $reasons += "Fraîcheur (+0): date de mise à jour inconnue"
    }

    $total = [Math]::Round(($pertinence + $fiabilite) / 2.0, 1)
    return @{
        score_global = $total
        score_pertinence = $pertinence
        score_fiabilite = $fiabilite
        matched_keywords = $matchedKw
        reasons = $reasons
    }
}

$RawDiscovered = @()
$AuditProofs = @()
$DuplicatesExplained = @()
$InaccessibleExplained = @()
$FalsePositivesExplained = @()
$SeenUrlsInRun = @{}

foreach ($cat in $Config.authorized_catalogs) {
    if (-not $cat.enabled) {
        $AuditProofs += @{
            catalog_id = $cat.id
            status = "SKIPPED"
            reason = "Catalogue désactivé dans la configuration"
            checked_at_utc = $RunTimestampUtc
        }
        continue
    }

    if ($cat.type -eq "ckan_api") {
        foreach ($q in $cat.queries) {
            $apiUrl = "$($cat.base_url)?q=$([uri]::EscapeDataString($q))&rows=$($cat.rows_per_query)"
            try {
                $resp = Invoke-RestMethod -Uri $apiUrl -Method Get -TimeoutSec 15 -UserAgent "Nyota-Data-Discovery/1.0"
                $count = if ($resp.result -and $resp.result.results) { $resp.result.results.Count } else { 0 }
                $AuditProofs += @{
                    catalog_id = $cat.id
                    query = $q
                    endpoint = $apiUrl
                    status = "OK"
                    results_count = $count
                    checked_at_utc = $RunTimestampUtc
                }
                if ($resp.result -and $resp.result.results) {
                    foreach ($pkg in $resp.result.results) {
                        $ficheId = $pkg.id
                        $producteur = if ($pkg.organization -and $pkg.organization.title) { $pkg.organization.title } else { "Non spécifié" }
                        $domaine = if ($pkg.groups -and $pkg.groups.Count -gt 0) { ($pkg.groups | ForEach-Object { $_.title }) -join ", " } else { "Économie / Public" }
                        $licence = if ($pkg.license_title) { $pkg.license_title } elseif ($pkg.license_id) { $pkg.license_id } else { "Non spécifiée" }
                        $fraicheur = if ($pkg.metadata_modified) { $pkg.metadata_modified.Substring(0, [Math]::Min(10, $pkg.metadata_modified.Length)) } else { "Inconnue" }

                        foreach ($res in $pkg.resources) {
                            $resUrl = $res.url
                            if ([string]::IsNullOrWhiteSpace($resUrl)) { continue }
                            $normUrl = Normalize-Url $resUrl

                            if ($SeenUrlsInRun.ContainsKey($normUrl)) {
                                $DuplicatesExplained += @{
                                    url = $resUrl
                                    reason = "Doublon intra-run : déjà découvert via $($SeenUrlsInRun[$normUrl])"
                                    fiche_id = $ficheId
                                }
                                continue
                            }
                            if ($KnownUrls.ContainsKey($normUrl)) {
                                $DuplicatesExplained += @{
                                    url = $resUrl
                                    reason = $KnownUrls[$normUrl]
                                    fiche_id = $ficheId
                                }
                                continue
                            }
                            $SeenUrlsInRun[$normUrl] = "$($cat.id):$q"

                            $uriObj = $null
                            $hostDomain = "data.gov.ma"
                            if ([System.Uri]::TryCreate($resUrl, [System.UriKind]::Absolute, [ref]$uriObj)) {
                                $hostDomain = $uriObj.Host
                            }

                            $fmt = if ($res.format) { $res.format } else { [System.IO.Path]::GetExtension($resUrl).TrimStart('.').ToUpperInvariant() }
                            $probe = Test-HttpAccessible -Url $resUrl
                            if ($probe.accessible -eq $false) {
                                $InaccessibleExplained += @{
                                    url = $resUrl
                                    fiche_title = $pkg.title
                                    http_status = $probe.http_status
                                    reason = $probe.reason
                                }
                            }

                            $scoreInfo = Compute-Score -Title "$($pkg.title) $($res.name)" -Notes $pkg.notes -Domain $hostDomain -Format $fmt -FreshnessDate $fraicheur -Rules $Config.scoring_rules
                            if ($scoreInfo.matched_keywords.Count -eq 0) {
                                $FalsePositivesExplained += @{
                                    url = $resUrl
                                    fiche_title = $pkg.title
                                    reason = "Aucun mot-clé pertinent (économie/prix/marché) trouvé dans le titre ou la description"
                                }
                            }

                            $RawDiscovered += [PSCustomObject]@{
                                fiche_id = $ficheId
                                fiche_title = $pkg.title
                                producteur = $producteur
                                domaine = $domaine
                                couverture = "Maroc (National)"
                                licence = $licence
                                fraicheur = $fraicheur
                                source_catalog = $cat.id
                                query_matched = $q
                                distribution_id = $res.id
                                distribution_name = $res.name
                                url = $resUrl
                                domain = $hostDomain
                                format = $fmt
                                version = if ($res.revision_id) { $res.revision_id } else { $fraicheur }
                                accessible = $probe.accessible
                                http_status = $probe.http_status
                                accessibility_reason = $probe.reason
                                score_global = $scoreInfo.score_global
                                score_pertinence = $scoreInfo.score_pertinence
                                score_fiabilite = $scoreInfo.score_fiabilite
                                score_reasons = $scoreInfo.reasons
                                discovered_at_utc = $RunTimestampUtc
                            }
                        }
                    }
                }
            } catch {
                $AuditProofs += @{
                    catalog_id = $cat.id
                    query = $q
                    endpoint = $apiUrl
                    status = "ERROR"
                    error = $_.Exception.Message
                    checked_at_utc = $RunTimestampUtc
                }
            }
        }
    } elseif ($cat.type -eq "worldbank_api") {
        foreach ($ind in $cat.queries) {
            $apiUrl = "$($cat.base_url)/$ind?format=json&per_page=5"
            try {
                $resp = Invoke-RestMethod -Uri $apiUrl -Method Get -TimeoutSec 15 -UserAgent "Nyota-Data-Discovery/1.0"
                $AuditProofs += @{
                    catalog_id = $cat.id
                    query = $ind
                    endpoint = $apiUrl
                    status = "OK"
                    checked_at_utc = $RunTimestampUtc
                }
                $normUrl = Normalize-Url $apiUrl
                if ($KnownUrls.ContainsKey($normUrl)) {
                    $DuplicatesExplained += @{ url = $apiUrl; reason = $KnownUrls[$normUrl]; fiche_id = "wb_$ind" }
                    continue
                }
                $indName = if ($resp.Count -ge 2 -and $resp[1].Count -gt 0) { $resp[1][0].indicator.value } else { $ind }
                $latestDate = if ($resp.Count -ge 2 -and $resp[1].Count -gt 0) { $resp[1][0].date } else { "Inconnue" }
                $scoreInfo = Compute-Score -Title "$indName Maroc" -Notes "Indicateur économique Banque mondiale" -Domain "api.worldbank.org" -Format "API" -FreshnessDate "$latestDate" -Rules $Config.scoring_rules

                $RawDiscovered += [PSCustomObject]@{
                    fiche_id = "wb_$ind"
                    fiche_title = "Banque mondiale - $indName (Maroc)"
                    producteur = "Banque mondiale"
                    domaine = "Macroéconomie & Prix"
                    couverture = "Maroc (National)"
                    licence = "CC BY 4.0"
                    fraicheur = "$latestDate"
                    source_catalog = $cat.id
                    query_matched = $ind
                    distribution_id = $ind
                    distribution_name = "API JSON v2 - $ind"
                    url = $apiUrl
                    domain = "api.worldbank.org"
                    format = "API"
                    version = "v2"
                    accessible = $true
                    http_status = 200
                    accessibility_reason = "HTTP 200 OK"
                    score_global = $scoreInfo.score_global
                    score_pertinence = $scoreInfo.score_pertinence
                    score_fiabilite = $scoreInfo.score_fiabilite
                    score_reasons = $scoreInfo.reasons
                    discovered_at_utc = $RunTimestampUtc
                }
            } catch {
                $AuditProofs += @{
                    catalog_id = $cat.id
                    query = $ind
                    endpoint = $apiUrl
                    status = "ERROR"
                    error = $_.Exception.Message
                    checked_at_utc = $RunTimestampUtc
                }
            }
        }
    }
}

# Regrouper par fiche (dataset) -> distributions & versions
$GroupedFiches = @()
$ByFiche = $RawDiscovered | Group-Object -Property fiche_id
foreach ($grp in $ByFiche) {
    $first = $grp.Group[0]
    $dists = @()
    foreach ($d in $grp.Group) {
        $dists += @{
            distribution_id = $d.distribution_id
            name = $d.distribution_name
            url = $d.url
            format = $d.format
            version = $d.version
            accessible = $d.accessible
            http_status = $d.http_status
            accessibility_reason = $d.accessibility_reason
        }
    }
    $maxScore = ($grp.Group | Measure-Object -Property score_global -Maximum).Maximum
    $GroupedFiches += [PSCustomObject]@{
        fiche_id = $first.fiche_id
        title = $first.fiche_title
        producteur = $first.producteur
        domaine = $first.domaine
        couverture = $first.couverture
        licence = $first.licence
        fraicheur = $first.fraicheur
        source_catalog = $first.source_catalog
        score_global = $maxScore
        score_pertinence = $first.score_pertinence
        score_fiabilite = $first.score_fiabilite
        score_reasons = $first.score_reasons
        distributions = $dists
        validation_status = "PENDING_HUMAN_VALIDATION"
        validated_by = $null
        validated_at_utc = $null
        rejection_reason = $null
        discovered_at_utc = $RunTimestampUtc
        run_id = $RunId
    }
}

# Sauvegarder les résultats versionnés du run
$GroupedFiches | ConvertTo-Json -Depth 10 | Set-Content (Join-Path $RunDir "candidates_grouped.json") -Encoding UTF8
$AuditProofs | ConvertTo-Json -Depth 10 | Set-Content (Join-Path $RunDir "audit_proofs.json") -Encoding UTF8

$RunReport = @{
    run_id = $RunId
    run_at_utc = $RunTimestampUtc
    config_version = $Config.version
    auto_validate = $Config.validation_policy.auto_validate
    stats = @{
        new_fiches_discovered = $GroupedFiches.Count
        new_distributions_discovered = $RawDiscovered.Count
        duplicates_skipped = $DuplicatesExplained.Count
        inaccessible_count = $InaccessibleExplained.Count
        potential_false_positives = $FalsePositivesExplained.Count
    }
    duplicates_explained = $DuplicatesExplained
    inaccessible_explained = $InaccessibleExplained
    false_positives_explained = $FalsePositivesExplained
}
$RunReport | ConvertTo-Json -Depth 10 | Set-Content (Join-Path $RunDir "discovery_run_report.json") -Encoding UTF8

# Mettre à jour la file de validation humaine (sans écraser les décisions humaines existantes)
$ExistingIds = @{}
foreach ($eq in $ExistingQueue) { $ExistingIds[$eq.fiche_id] = $true }
$UpdatedQueue = @($ExistingQueue)
foreach ($gf in $GroupedFiches) {
    if (-not $ExistingIds.ContainsKey($gf.fiche_id)) {
        $UpdatedQueue += $gf
    }
}
$UpdatedQueue | ConvertTo-Json -Depth 10 | Set-Content $ValidationQueuePath -Encoding UTF8

# Générer un rapport Markdown lisible pour la validation humaine
$MdLines = @(
    "# File de validation humaine — Découverte de sources",
    "",
    "- **Dernier run** : ``$RunId`` ($RunTimestampUtc)",
    "- **Politique** : Aucun candidat n'est validé automatiquement (``PENDING_HUMAN_VALIDATION`` requis avant inscription au registre et collecte).",
    "- **Nouvelles fiches découvertes (ce run)** : $($GroupedFiches.Count)",
    "- **Doublons expliqués** : $($DuplicatesExplained.Count)",
    "- **Sources inaccessibles expliquées** : $($InaccessibleExplained.Count)",
    "- **Faux positifs potentiels expliqués** : $($FalsePositivesExplained.Count)",
    "",
    "## Top candidats en attente de validation",
    ""
)

$Pending = $UpdatedQueue | Where-Object { $_.validation_status -eq "PENDING_HUMAN_VALIDATION" } | Sort-Object -Property score_global -Descending | Select-Object -First 20
foreach ($p in $Pending) {
    $MdLines += "### $($p.title) (Score: $($p.score_global)/100)"
    $MdLines += "- **ID Fiche** : ``$($p.fiche_id)`` | **Producteur** : $($p.producteur) | **Domaine** : $($p.domaine)"
    $MdLines += "- **Couverture** : $($p.couverture) | **Licence** : $($p.licence) | **Fraîcheur** : $($p.fraicheur)"
    $MdLines += "- **Statut** : ``$($p.validation_status)``"
    $MdLines += "- **Raisons du score** : $($p.score_reasons -join ' ; ')"
    $MdLines += "- **Distributions ($($p.distributions.Count))** :"
    foreach ($d in $p.distributions) {
        $MdLines += "  - [$($d.format)] $($d.name) — $($d.url) (``$($d.accessibility_reason)``)"
    }
    $MdLines += ""
}

$MdLines | Set-Content (Join-Path $OutputRoot "validation_report.md") -Encoding UTF8

Write-Host "Run $RunId terminé : $($GroupedFiches.Count) nouvelles fiches, $($DuplicatesExplained.Count) doublons expliqués, $($InaccessibleExplained.Count) inaccessibles."
