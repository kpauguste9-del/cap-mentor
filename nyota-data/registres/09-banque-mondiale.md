# Registre de source — Banque mondiale (World Bank)

> **Producteur** : Groupe de la Banque mondiale (World Bank Open Data / Development Prospects Group)  
> **Priorité** : **P0 (critique — API REST JSON 100 % ouverte + Pink Sheet matières premières/carburants/engrais)**

## Points d’accès et API vérifiés

| Nom | Producteur | URL | Domaine | Format | Licence | Couverture | Fréquence | Fraîcheur | Accès | Fiabilité justifiée |
|---|---|---|---|---|---|---|---|---|---|---|
| **API World Bank v2** (catalogue **71 sources**) | World Bank | [api.worldbank.org/v2/sources](https://api.worldbank.org/v2/sources?format=json&per_page=100) | Macro, inflation, commerce, agriculture, dette, développement | **API REST JSON / XML** | CC-BY 4.0 (World Bank Open Data) | Maroc (`MAR`) & mondial (1960+) | Annuelle / trimestrielle / mensuelle (selon base) | **2025 vérifié en direct** (`FP.CPI.TOTL.ZG` Maroc : `latest=2025:0.7019...`) | **`HTTP 200` (sans clé, sans Cloudflare)** | **Élevée** — API ouverte la plus fiable et simple à automatiser pour le Maroc. |
| **Commodity Markets (« Pink Sheet »)** | World Bank | [worldbank.org/.../commodity-markets](https://www.worldbank.org/en/research/commodity-markets) | **Carburants** (Brent, gazole/charbon), **alimentation** (blé, maïs, sucre, huiles), **intrants** (engrais phosphate/urée/potasse) | **XLSX / PDF** | CC-BY 4.0 | Mondial (prix de référence mensuels & annuels depuis 1960) | Mensuelle | Active | **`HTTP 200`** (ouvert) | **Élevée** — Référence mondiale ouverte indispensable pour comparer les prix importés du Maroc (blé, engrais, énergie). |
| **Microdata Library (Maroc)** | World Bank | [microdata.worldbank.org](https://microdata.worldbank.org/index.php/catalog/?country[]=142) | Enquêtes ménages, sécurité alimentaire, marchés | Catalogue web (JSON/HTML) | Variable selon enquête | Maroc (`country[]=142`) | Ponctuelle / enquêtes | Active | `HTTP 200` (certains micro-jeux exigent demande d’accès) | **Élevée (contexte/recherche)**. |
| Portail web `data.worldbank.org/country/morocco` | World Bank | `https://data.worldbank.org/country/morocco` | Vitrine web Maroc | HTML | CC-BY 4.0 | Maroc | — | Active | **Bloqué Cloudflare (`HTTP 403 Just a moment...`)** | **Contourner inutilement : utiliser l’API `api.worldbank.org/v2/` directement (`200 OK`).** |

## Indicateurs prioritaires à mapper lors de l’ingestion (hors scope ici)
- `FP.CPI.TOTL.ZG` (Inflation IPC annuelle, vérifié live : `2025`), `FP.CPI.TOTL` (Indice IPC)
- `NY.GDP.MKTP.CD` / `NY.GDP.MKTP.KD.ZG` (PIB courant / croissance)
- `NE.EXP.GNFS.ZS` / `NE.IMP.GNFS.ZS` (Exportations / importations % PIB)
- `PA.NUS.FCRF` (Taux de change officiel LCU/USD)
- **Pink Sheet** : Brent, urée, DAP, phosphate marocain (Rock Phosphate !), blé US/HRW, maïs, sucre, huile de soja/tournesol.
