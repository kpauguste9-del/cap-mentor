# Contrat commun d’ingestion et catalogue des sources (Nyota)

Ce document définit le contrat technique commun appliqué à toutes les sources (**API**, **CSV**, **XLSX**, **PDF**, **HTML**) avant toute automatisation de collecte.

## 1. Identifiants stables

| Niveau | Format | Exemple | Règle |
|---|---|---|---|
| **Source** | `src_<producteur>` | `src_hcp`, `src_bank_al_maghrib` | Immuable pour un producteur donné. |
| **Dataset** | `ds_<producteur>_<slug>` | `ds_hcp_ipc_base_2017` | Identifie une série ou un jeu logique. |
| **Distribution** | `dist_<dataset>_<format>_<hash8(url)>` | `dist_hcp_ipc_base_2017_xlsx_a1b2c3d4` | Identifie un point d’accès concret (`API`, `CSV`, `XLSX`, `PDF`, `HTML`). |
| **Version** | `ver_<distribution>_<YYYYMMDDTHHMMSSZ>_<sha256[:8]>` | `ver_..._20261230T190000Z_9f8e7d6c` | **Append-only** : une nouvelle version n’écrase jamais la précédente. |

## 2. Métadonnées obligatoires

Chaque entrée du catalogue doit renseigner :
- `producteur`, `url` (HTTPS absolue), `format` (`API` | `CSV` | `XLSX` | `PDF` | `HTML`), `licence`, `couverture`, `fraicheur`, `frequence`, `statut` (`ACTIF` | `INACTIF` | `EN_ATTENTE` | `OBSOLETE`).

## 3. États d’une collecte

`planifiée` → `en_cours` → `réussie` | `partielle` | `échouée` | `obsolète`

- Toute collecte `partielle` ou `échouée` **doit** renseigner `error_reason` (explicable) et `replay_token` (rejouable) sans écraser la `previous_version_id` valide.

## 4. Modèle de provenance

Chaque version produite conserve :
- `url`, `date_utc`, `empreinte_sha256` (64 hex), `parseur`, `transformation`, `preuve`.

## 5. Qualité & compatibilité de schéma

- `min_rows`, `required_columns`, `allow_null_rate` (défaut `5 %`).
- `schema_version` + politique de compatibilité (`BACKWARD`, `FULL`, `BREAKING_MAJOR`).
