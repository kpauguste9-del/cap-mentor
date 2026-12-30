# Registre de source — ONU, UN Comtrade, CNUCED & OMC

> **Producteurs** : UNSD (UN Comtrade, UNdata), CNUCED (UNCTADstat), OMC (WTO Stats)  
> **Priorité** : **P0 (UN Comtrade — référence ouverte pour le commerce bilatéral détaillé HS du Maroc `reporterCode=504`)**

## Points d’accès vérifiés

| Nom | Producteur | URL | Domaine | Format | Licence | Couverture | Fréquence | Fraîcheur | Accès | Fiabilité justifiée |
|---|---|---|---|---|---|---|---|---|---|---|
| **UN Comtrade Public Preview API v1** | UNSD / ONU | [comtradeapi.un.org/public/v1/preview/...](https://comtradeapi.un.org/public/v1/preview/C/A/HS?reporterCode=504&period=2023&cmdCode=TOTAL) | **Commerce extérieur détaillé** (valeurs, quantités = valeurs unitaires / prix implicites à l’import/export) | **API REST JSON** | Open data ONU (limites rate/records en preview) | Maroc (`reporterCode=504`) & partenaires mondiaux, HS2/4/6 | Annuelle & mensuelle | **2023+ vérifié live** | **`HTTP 200` (sans clé pour preview limité)** ; clé gratuite/abonnement pour gros volumes | **Élevée** — **Alternative ouverte indispensable à la base interactive privée (login) de l’Office des Changes.** |
| **UN Comtrade+ (portail web)** | UNSD / ONU | [comtradeplus.un.org](https://comtradeplus.un.org/) | Commerce extérieur HS | Web + CSV/JSON | Conditions UN Comtrade | Maroc & mondial | Annuelle & mensuelle | Active | `HTTP 200` | **Élevée** — Interface officielle de requête et documentation API. |
| **UNdata / UN System Data Commons** | ONU | [data.un.org](https://data.un.org/) | Macro, commerce, énergie, population | Web + SDMX / CSV | Open data ONU | Maroc & mondial | Variable | Active | `HTTP 200` | **Moyenne à élevée** — Agrégateur pratique multi-agences onusiennes. |
| **UNCTADstat Data Hub** | CNUCED | [unctadstat.unctad.org](https://unctadstat.unctad.org/) | Commerce, transport maritime, prix matières premières, IDE | Web + CSV/API | Open data CNUCED | Maroc & mondial | Mensuelle / annuelle | Active | `HTTP 200` | **Élevée** — Très utile pour indices de fret maritime et matières premières. |
| **WTO Stats** | OMC | [stats.wto.org](https://stats.wto.org/) | Commerce marchandises/services, tarifs douaniers | Web + XLSX/CSV | Open data OMC | Maroc & mondial | Annuelle / trimestrielle | Active | `HTTP 200` | **Élevée** — Référence complémentaire sur droits de douane consolidés/appliqués. |

## Limites & vigilance
- **Preview vs Full API UN Comtrade** : l’endpoint public `/preview/` plafonne le nombre d’enregistrements par requête (sans clé) ; demander une clé d’abonnement gratuite pour un suivi régulier par code SH6.
- **Doublon partiel avec Office des Changes** : les données douanières marocaines dans Comtrade sont déclarées par le Maroc (avec un léger décalage temporel) ; utiliser l’Office des Changes pour la conjoncture mensuelle récente et Comtrade pour la granularité produit/pays (SH6).
