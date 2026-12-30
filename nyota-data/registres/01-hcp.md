# Registre de source — Haut-Commissariat au Plan (HCP)

> **Producteur** : Haut-Commissariat au Plan (HCP), institution statistique nationale officielle du Maroc  
> **Priorité** : **P0 (critique)**  
> **Complémentarité** : 82 jeux HCP sont déjà répertoriés dans [registre-sources-datagovma.md](../registre-sources-datagovma.md).

## Points d’accès vérifiés

| Nom | Producteur | URL | Domaine | Format | Licence | Couverture | Fréquence | Fraîcheur | Accès | Fiabilité justifiée |
|---|---|---|---|---|---|---|---|---|---|---|
| Portail institutionnel HCP | HCP | [www.hcp.ma](https://www.hcp.ma/) | Macroéconomie, inflation, emploi, commerce | HTML, PDF, XLSX | Publique institutionnelle (non formalisée ODbL hors `data.gov.ma`) | National & régional | Continue | Active | `HTTP 200` (ouvert, sans auth) | **Élevée** — Producteur statistique officiel de référence du Royaume. |
| Base de Données Statistiques (BDS) | HCP | [bds.hcp.ma](https://bds.hcp.ma/) | Macroéconomie, inflation, marché du travail, social | Portail interactif + export XLSX | Publique institutionnelle (conditions à vérifier) | National & BDS régionales (~1 000 indicateurs annoncés) | Mensuelle / trimestrielle / annuelle | Active | `HTTP 200` (ouvert, interface web) | **Élevée** — Source amont alimentant aussi `data.gov.ma` via API interne. |
| Rubrique Téléchargements | HCP | [www.hcp.ma/downloads/](https://www.hcp.ma/downloads/) | Comptes nationaux, indices, enquêtes | XLSX, PDF | Publique institutionnelle | Multi-périodes | Variable selon série | Active | `HTTP 200` (ouvert) | **Élevée** — Liens de téléchargement directs, structure HTML variable. |
| Direction régionale Casablanca-Settat | HCP | [www.hcp.ma/reg-casablanca/](https://www.hcp.ma/reg-casablanca/) | Conjoncture régionale, IPC régional | HTML, PDF, XLSX | Publique institutionnelle | Régional (Casablanca-Settat) | Mensuelle / trimestrielle | Active | `HTTP 200` | **Élevée** — Déclinaison régionale officielle (12 directions). |
| Ancien lien BDM (`_a1969.html`) | HCP | `https://www.hcp.ma/Base-de-donnees-statistiques_a1969.html` | Base statistique | — | — | — | — | — | **`HTTP 404`** (lien obsolète) | **Inaccessible** — Remplacé par [bds.hcp.ma](https://bds.hcp.ma/). |
| Ancien lien IPC (`_r26.html`) | HCP | `https://www.hcp.ma/Indice-des-prix-a-la-consommation_r26.html` | Inflation / IPC | — | — | — | — | — | **`HTTP 404`** (lien obsolète) | **Inaccessible** — À retrouver via navigation `hcp.ma` ou séries `data_i3981` / `data_i4166` sur `data.gov.ma`. |

## Doublons, restrictions, anomalies et limites
- **Doublon direct avec `data.gov.ma`** : les 82 jeux HCP (`IPC Base 2017`, `IPP Base 2018/2010`, comptes nationaux `Base 2007/2014`, chômage/emploi) sont publiés et actualisés sur `data.gov.ma` (dernière maj : `2026-10-30`). Éviter la double ingestion.
- **Valeur ajoutée spécifique de `hcp.ma` / `bds.hcp.ma`** : séries **Indices du Commerce Extérieur (ICE)**, notes d’information mensuelles IPC avant réplication, et désagrégations régionales fines.
- **Métadonnées absentes / limites** : pas d’endpoint API public documenté librement sur `bds.hcp.ma` (la passerelle API alimente directement `data.gov.ma`) ; licences non explicitement taguées ODbL hors `data.gov.ma`.
