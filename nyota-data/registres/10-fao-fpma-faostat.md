# Registre de source — FAO (FPMA & FAOSTAT)

> **Producteur** : Organisation des Nations Unies pour l’alimentation et l’agriculture (FAO)  
> **Priorité** : **P1 (alimentation, prix intérieurs denrées de base, agriculture & intrants)**

## Points d’accès vérifiés

| Nom | Producteur | URL | Domaine | Format | Licence | Couverture | Fréquence | Fraîcheur | Accès | Fiabilité justifiée |
|---|---|---|---|---|---|---|---|---|---|---|
| **FPMA Tool** (*Food Price Monitoring and Analysis*) | FAO / GIEWS | [fpma.fao.org/giews/fpmat4/](https://fpma.fao.org/giews/fpmat4/) | **Alimentation / prix de gros et de détail intérieurs** | Application web interactive + export CSV/XLSX | Open data FAO (attribution) | Maroc inclus (denrées de base sélectionnées) | Mensuelle | Active | `HTTP 200` (ouvert, SPA web) | **Élevée** — **Source internationale la plus précieuse pour combler le vide de prix alimentaires intérieurs post-ASAAR au Maroc.** |
| **FAOSTAT** (portail principal) | FAO | [fao.org/faostat/en/#data](https://www.fao.org/faostat/en/#data) | Agriculture, production, commerce agro, **prix producteur**, **intrants / engrais**, bilans alimentaires | Portail web + CSV/bulk ZIP | CC BY-NC-SA 3.0 IGO (vérifier usage commercial !) | Maroc & mondial (1961+) | Annuelle / mensuelle | Active | `HTTP 200` (ouvert) | **Élevée** — Référence mondiale sur les volumes et prix agricoles. |
| **FAOSTAT API** (`fenixservices.fao.org`) | FAO | `https://fenixservices.fao.org/faostat/api/v1/en/definitions/domain` | Métadonnées & séries FAOSTAT | API REST JSON | Conditions FAO | Mondial | — | — | **Timeout réseau constaté (`ReadTimeout 12s`)** | **À re-tester avec timeout long / depuis un autre réseau** — API connue pour être parfois lente ou instable. |

## Restrictions et vigilance
- **Licence FAOSTAT** : vérifier la clause `CC BY-NC-SA` pour tout usage commercial de Nyota.
- **FPMA** : interface JavaScript (SPA) — une future collecte automatisée nécessitera soit l’inspection de l’API JSON publique sous-jacente du frontend, soit un navigateur headless (Playwright).
