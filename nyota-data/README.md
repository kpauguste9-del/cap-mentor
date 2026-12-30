# Données & registres de sources — Nyota (Maroc)

Ce dossier centralise tous les livrables produits pour la découverte et la qualification des sources économiques, de prix et de marchés du Maroc pour **Nyota**.

## Structure

- **[registre-sources-datagovma.md](registre-sources-datagovma.md)** — Issue #1 : registre exhaustif du catalogue `data.gov.ma` (`760 / 760` jeux analysés : `371` inclus, `80` ambigus, `309` exclus).
- **[registre-sources-autres-synthese.md](registre-sources-autres-synthese.md)** — Issue #2 : cartographie par domaine et synthèse commune des autres institutions marocaines et plateformes internationales (`92` points d’accès vérifiés).
- **[registres/](registres/)** — Issue #2 : **12 registres Markdown distincts** :
  1. [01-hcp.md](registres/01-hcp.md) — HCP
  2. [02-bank-al-maghrib.md](registres/02-bank-al-maghrib.md) — Bank Al-Maghrib (portail API développeurs inclus)
  3. [03-office-des-changes.md](registres/03-office-des-changes.md) — Office des Changes
  4. [04-douanes-adii.md](registres/04-douanes-adii.md) — ADII (Douanes) & PortNet
  5. [05-mef-tgr.md](registres/05-mef-tgr.md) — MEF / DEPF & TGR
  6. [06-agriculture-peche-marches.md](registres/06-agriculture-peche-marches.md) — MAPMDREF, ONP, MPM, ONSSA, ONICL, ASAAR
  7. [07-energie-carburants-concurrence.md](registres/07-energie-carburants-concurrence.md) — Conseil de la Concurrence, MTEDD, ONHYM, GPM, EIA, OPEP
  8. [08-marches-financiers-sectoriels.md](registres/08-marches-financiers-sectoriels.md) — Bourse de Casablanca, AMMC, ANRT, MATNUHPV, Tourisme, OMPIC, ANP
  9. [09-banque-mondiale.md](registres/09-banque-mondiale.md) — Banque mondiale (API v2 + Pink Sheet)
  10. [10-fao-fpma-faostat.md](registres/10-fao-fpma-faostat.md) — FAO (FPMA & FAOSTAT)
  11. [11-un-comtrade-onu.md](registres/11-un-comtrade-onu.md) — ONU / UN Comtrade, UNdata, CNUCED, OMC
  12. [12-fmi-bad-ocde-autres-intl.md](registres/12-fmi-bad-ocde-autres-intl.md) — FMI, BAD, OCDE (SDMX), OIT, ITC, Eurostat, FRED
- **[decouverte/](decouverte/)** — Exports issus de `maroc-discover` (`candidates.csv`, `candidates.json`, `discovery_report.json` — `424` fichiers officiels uniques), ainsi que les runs versionnés (`decouverte/runs/`), la file de validation humaine (`decouverte/validation_queue.json`) et le rapport (`decouverte/validation_report.md`).
- **[config/discovery_sources.json](config/discovery_sources.json)** & **[scripts/discover_sources.ps1](scripts/discover_sources.ps1)** — Pipeline reproductible de découverte automatique (catalogues autorisés, déduplication, regroupement fiches/distributions/versions, scoring explicite, sonde d'accessibilité, soumission à validation humaine via `scripts/review_candidate.ps1`).
- **[audit-brut/](audit-brut/)** — Métadonnées brutes CKAN et résultats de sondes HTTP `HEAD` / API permettant de prouver la couverture et reproduire l’audit (sans aucun dataset téléchargé).
