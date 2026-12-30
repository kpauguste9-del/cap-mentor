# Cartographie et synthèse commune — Autres plateformes et institutions (Maroc)

> **Complément de l’issue #1** : [registre-sources-datagovma.md](registre-sources-datagovma.md) (exclusivement `data.gov.ma`).  
> **Objet** : cartographie exhaustive des autres institutions marocaines, plateformes internationales et portails sectoriels couvrant l’économie, les prix et les marchés du Maroc, **sans téléchargement massif ni extraction de données**.  
> **Méthode** : inventaire institutionnel + vérification HTTP en direct sur **92 points d’accès** (74 initiaux + 18 complémentaires, lecture d’en-tête/titre HTML ou court extrait JSON d’API uniquement — **aucun fichier de dataset téléchargé**) + croisement avec les **424 liens officiels** déjà repérés sur `data.gov.ma`, `oc.gov.ma` et `finances.gov.ma`.

---

## 1. Phase 1 — Cartographie par famille et par domaine

### 1.1 Matrice des domaines couverts

Légende : **●** source primaire de référence · **◐** source secondaire / contexte · **✗** non couverte ou indisponible lors du contrôle

| Source / plateforme | Alimentation | Agriculture / intrants | Carburants | Change | Commerce | Inflation | Marchés (prix/actifs/immo) | Priorité |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| [HCP](registres/01-hcp.md) | ◐ | ◐ | — | — | ◐ | **●** | **●** | **P0** |
| [Bank Al-Maghrib](registres/02-bank-al-maghrib.md) | — | — | — | **●** | — | ◐ | **●** | **P0** |
| [Office des Changes](registres/03-office-des-changes.md) | — | — | ◐ | **●** | **●** | — | ◐ | **P0** |
| [MEF / DEPF & TGR](registres/05-mef-tgr.md) | — | ◐ | ◐ | — | ◐ | ◐ | **●** | **P0** |
| [Banque mondiale](registres/09-banque-mondiale.md) | ◐ | ◐ | **●** (Pink Sheet) | ◐ | ◐ | **●** | **●** (mat. premières) | **P0** |
| [UN Comtrade / ONU](registres/11-un-comtrade-onu.md) | ◐ | ◐ | ◐ | — | **●** | — | ◐ | **P0** |
| [FAO (FPMA / FAOSTAT)](registres/10-fao-fpma-faostat.md) | **●** | **●** | — | — | ◐ | ◐ | **●** (alimentaires) | **P1** |
| [Énergie / Carburants / Concurrence](registres/07-energie-carburants-concurrence.md) | — | — | **●** | — | — | ◐ | **●** (marges/prix) | **P1** |
| [Agriculture, pêche & marchés de gros](registres/06-agriculture-peche-marches.md) | **●** | **●** | — | — | ◐ | — | **●** (halles/céréales) | **P1** |
| [ADII (Douanes) & PortNet](registres/04-douanes-adii.md) | — | — | — | — | **●** | — | ◐ (tarifs/droits) | **P1** |
| [FMI, BAD, OCDE & autres intl.](registres/12-fmi-bad-ocde-autres-intl.md) | ◐ | ◐ | ◐ | ◐ | **●** | **●** | ◐ | **P1–P2** |
| [Bourse, AMMC, ANRT & sectoriels](registres/08-marches-financiers-sectoriels.md) | — | — | — | — | ◐ | — | **●** (actions/OPCVM/immo/télécoms) | **P2** |

### 1.2 Familles de sources et justifications

| Famille | Périmètre | Mode d’accès dominant | Priorité | Registre |
|---|---|---|---|---|
| **Statistique nationale officielle** | Inflation (IPC/IPP), comptes nationaux, commerce extérieur (ICE), marché du travail | Portails web + BDS interactive + fichiers `.xlsx` (et miroir `data.gov.ma`) | **P0** | [01-hcp.md](registres/01-hcp.md) |
| **Banque centrale & change** | Cours de change de référence, courbe des taux BDT, adjudications, monnaie & crédit | **API REST (clé gratuite)** + `.xlsx` web | **P0** | [02-bank-al-maghrib.md](registres/02-bank-al-maghrib.md) |
| **Balance des paiements & commerce extérieur** | Échanges extérieurs biens/services, balance des paiements (MBP5/MBP6), MRE, Voyages, IDE | `.xlsx` directs (ouverts) + base interactive (login requis) | **P0** | [03-office-des-changes.md](registres/03-office-des-changes.md) |
| **Douanes & facilitation du commerce** | Nomenclature tarifaire, droits/taxes (ADIL), statistiques/flux portuaires | Web (WAF actif sur ADIL) / guichet métier | **P1** | [04-douanes-adii.md](registres/04-douanes-adii.md) |
| **Finances publiques & conjoncture** | Dette publique/Trésor, finances publiques, notes conjoncturelles DEPF, bulletins TGR | `.xls` directs + PDF mensuels | **P0** | [05-mef-tgr.md](registres/05-mef-tgr.md) |
| **Agriculture, pêche & prix alimentaires nationaux** | Production végétale/cheptel, céréales (ONICL), pêche/halieutique (ONP), sécurité sanitaire | Portails web + PDF/XLSX (ASAAR **hors service**) | **P1** | [06-agriculture-peche-marches.md](registres/06-agriculture-peche-marches.md) |
| **Énergie, carburants & régulation concurrence** | Bilans énergétiques, marges/prix gasoil & essence, cotations mondiales | Rapports PDF + portails web (EIA/OPEC bloqués 403) | **P1** | [07-energie-carburants-concurrence.md](registres/07-energie-carburants-concurrence.md) |
| **Marchés financiers & observatoires sectoriels** | Actions/indices (Bourse), OPCVM (AMMC), télécoms (ANRT), immobilier, tourisme, registres légaux | HTML/XLSX/PDF (TLS cassé sur Bourse Casa lors du contrôle) | **P2** | [08-marches-financiers-sectoriels.md](registres/08-marches-financiers-sectoriels.md) |
| **Banque mondiale (API ouverte + matières premières)** | 71 sources macro/prix, **Pink Sheet** (carburants, engrais, céréales), microdata | **API REST JSON ouverte sans clé** + XLSX | **P0** | [09-banque-mondiale.md](registres/09-banque-mondiale.md) |
| **FAO (prix alimentaires & agriculture)** | Prix intérieurs denrées de base (**FPMA**), production/intrants/prix producteur (**FAOSTAT**) | Interface web interactive + CSV/API (timeout constaté sur API) | **P1** | [10-fao-fpma-faostat.md](registres/10-fao-fpma-faostat.md) |
| **Système ONU commerce** | Commerce bilatéral détaillé HS (**UN Comtrade** `reporterCode=504`), UNdata, UNCTADstat, WTO | **API preview JSON ouverte** + portails web | **P0** | [11-un-comtrade-onu.md](registres/11-un-comtrade-onu.md) |
| **Autres plateformes internationales** | FMI (WEO/DataMapper), BAD (Morocco Data Portal), OCDE (SDMX), OIT, ITC, Eurostat, FRED | SDMX REST / portails web (Cloudflare `403` fréquent) | **P1–P2** | [12-fmi-bad-ocde-autres-intl.md](registres/12-fmi-bad-ocde-autres-intl.md) |

---

## 2. Synthèse opérationnelle des contrôles d’accès en direct

Sur **74 endpoints initiaux** : **47 accessibles (`2xx/3xx`)** et **27 en erreur / restriction / redirection**.

### 2.1 Meilleures API ouvertes immédiatement exploitables (à privilégier dans l’issue d’ingestion)

| Plateforme | Endpoint vérifié | Statut live | Authentification |
|---|---|---|---|
| **Banque mondiale API v2** | `https://api.worldbank.org/v2/country/MAR/indicator/FP.CPI.TOTL.ZG?format=json` | `200 OK` (`latest=2025:0.7019...`, 71 sources) | **Aucune** |
| **UN Comtrade Preview API** | `https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=504&period=2023&cmdCode=TOTAL` | `200 OK` (JSON) | **Aucune** (preview limité) |
| **OCDE SDMX REST API** | `https://sdmx.oecd.org/public/rest/dataflow/OECD.SDD.STES/` | `200 OK` | **Aucune** |
| **Bank Al-Maghrib Open API** | `https://apihelpdesk.centralbankofmorocco.ma/` | `200 OK` (portail développeur) | **Clé API gratuite** |

### 2.2 Sources en panne, restreintes, déplacées ou protégées par WAF/Cloudflare

| Type de blocage | Sources concernées | Détail observé |
|---|---|---|
| **Hors service / disparu** | **ASAAR** (`asaar.agriculture.gov.ma`, `www.assaaar.ma`) | Échec réseau complet (service historique arrêté, non actif sous sa forme initiale) |
| **Timeout réseau** | **ONICL** (`onicl.org.ma` HTTP & HTTPS), **CGEM** (`cgem.ma`), **GPM** (`petroliersdumaroc.ma`), **FAOSTAT API** (`fenixservices.fao.org`) | Délai d’attente dépassé / connexion impossible lors de la sonde |
| **Erreur TLS / certificat** | **Bourse de Casablanca** (`www.casablanca-bourse.com`), **ONHYM** (`www.onhym.com`) | `SSLError` — **ne pas contourner**, signaler et re-tester depuis un autre réseau / navigateur |
| **WAF / anti-bot (`403` / `Request Rejected`)** | **ADIL Douanes** (`douane.gov.ma/adil/`), **FMI** (`imf.org`), **EIA** (`eia.gov`), **OPEP** (`opec.org`), **OIT** (`ilostat.ilo.org`), **ITC Trade Map** (`trademap.org`), **OCDE Web** (`oecd.org`), **Banque mondiale Web** (`data.worldbank.org`) | Défi Cloudflare (`Just a moment...`) ou `Access Denied` / `Request Rejected` en requête HTTP directe |
| **Authentification requise** | **Office des Changes — Base interactive** (`services.oc.gov.ma/DataBase/CommerceExterieur/`) | Redirection vers `/login` |
| **URL déplacées / 404** | `www.mem.gov.ma` → désormais **[mtedd.gov.ma](https://mtedd.gov.ma/)** ; anciennes sous-pages 404 sur `hcp.ma`, `bkam.ma`, `oc.gov.ma`, `ammc.ma`, `anrt.ma`, `agriculture.gov.ma`, `finances.gov.ma` | Voir chaque registre individuel |

---

## 3. Doublons et complémentarités majeures avec `data.gov.ma` (#1)

- **Récupération des liens morts `datagovma.webhi.net` de l’issue #1** : `finances.gov.ma/Chiffres_stats/FR/` publie en **HTTPS `200 OK`** des équivalents `.xls` directs (`comptes-exterieures.xls`, `indicateurs-sectoriels.xls`, `indicateurs-sociaux.xls`, `dette-exterieure-publique-annuel.xls`, etc.).
- **HCP ↔ `data.gov.ma`** : les 82 jeux HCP présents sur `data.gov.ma` sont alimentés via connecteur depuis `bds.hcp.ma`. Ne pas ingérer les deux aveuglément : utiliser `data.gov.ma` pour la collecte tabulaire automatisée et `hcp.ma` / `bds.hcp.ma` pour les séries non publiées sur `data.gov.ma` (ex. ICE, conjoncture).
- **Bank Al-Maghrib ↔ `data.gov.ma`** : `data.gov.ma` couvre les bilans/crédits/agrégats mensuels (43 jeux), **mais pas les cours de change quotidiens ni la courbe des taux BDT** — ceux-ci exigent le **Portail API Bank Al-Maghrib**.
- **AMMC ↔ `data.gov.ma`** : les séries hebdomadaires OPCVM 2016–2026 sont déjà propres et fraîches sur `data.gov.ma` (mieux structurées que la navigation web `ammc.ma`).
- **Trous structurels confirmés (aucune API ouverte officielle unique)** : **prix de gros fruits/légumes/bétail** et **prix quotidiens des carburants à la pompe** au Maroc. À couvrir via combinaison **FAO FPMA**, **Banque mondiale Pink Sheet**, **rapports trimestriels Conseil de la Concurrence**, et veille ciblée (à cadrer dans l’issue d’ingestion).

---

## 4. Sources explicitement écartées à ce stade

| Source | Motif d’exclusion |
|---|---|
| `asaar.agriculture.gov.ma` / `www.assaaar.ma` | Service historique arrêté et injoignable (conservé dans [06-agriculture-peche-marches.md](registres/06-agriculture-peche-marches.md) pour traçabilité) |
| Blogs / agrégateurs non officiels sans licence ni méthodologie (ex. presse, scrapers tiers) | Fiabilité non auditable ; hors périmètre des institutions et plateformes publiques |
| `cgem.ma` | Injoignable lors du contrôle et faible volume de séries tabulaires ouvertes |
| `marocmeteo.ma` / `equipement.gov.ma` (données météo/barrages brutes) | Hors périmètre prix/marchés directs (à réévaluer uniquement si modélisation agricole avancée) |
| `marchespublics.gov.ma` | Commande publique (appels d’offres), pas prix/marchés de consommation (même vigilance lexicale que IMANOR dans l’issue #1) |
