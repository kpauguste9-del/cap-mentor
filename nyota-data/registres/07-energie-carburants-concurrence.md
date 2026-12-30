# Registre de source — Énergie, carburants & régulation de la concurrence

> **Producteurs** : MTEDD (ex-MEM), Conseil de la Concurrence, ONHYM, Groupement des Pétroliers du Maroc (GPM), EIA, OPEP  
> **Priorité** : **P1 (carburants, hydrocarbures, marges de distribution et repères mondiaux)**

## Points d’accès vérifiés

| Nom | Producteur | URL | Domaine | Format | Licence | Couverture | Fréquence | Fraîcheur | Accès | Fiabilité justifiée |
|---|---|---|---|---|---|---|---|---|---|---|
| **Conseil de la Concurrence** | Conseil de la Concurrence | [conseil-concurrence.ma](https://conseil-concurrence.ma/) | Carburants (gasoil/essence : prix, marges brutes/nettes, importations, taux de transmission) | Rapports PDF, infographies, communiqués | Publique institutionnelle | Maroc (9 principaux distributeurs + marché global) | Trimestrielle & annuelle | Active | `HTTP 200` (ouvert) | **Élevée (métier) / Moyenne (technique)** — Source officielle la plus précise sur les prix/marges carburants au Maroc, mais publiée principalement en PDF. |
| **MTEDD** (ex-MEM) | Ministère de la Transition Énergétique | [mtedd.gov.ma](https://mtedd.gov.ma/) | Énergie, bilans énergétiques, hydrocarbures | HTML, PDF | Publique institutionnelle | Maroc | Annuelle / conjoncture | Active | `HTTP 200` (l’ancienne URL `mem.gov.ma` affiche *« Page has moved »*) | **Élevée** — Référence officielle des bilans énergétiques nationaux. |
| **ONHYM** | ONHYM | `https://www.onhym.com/` | Hydrocarbures & mines | Web / rapports | Publique institutionnelle | Maroc | Annuelle | Non vérifiable | **Erreur TLS (`SSLError`)** — ne pas contourner | **Faible (opérationnellement ce jour)** — Certificat SSL/TLS invalide ou bloqué lors du contrôle. |
| **Groupement des Pétroliers du Maroc (GPM)** | GPM (professionnel) | `https://www.petroliersdumaroc.ma/` | Carburants / distribution | — | — | — | — | — | **Inaccessible (`ERR` connexion)** | **À re-vérifier / exclure** — Portail professionnel injoignable lors du contrôle. |
| **EIA** (Brent / WTI spot) | U.S. Energy Information Administration | `https://www.eia.gov/dnav/pet/pet_pri_spt_s1_d.htm` | Carburants (benchmarks mondiaux) | Web / API | Domaine public US | Mondial (Brent, WTI, gasoil) | Quotidienne | Active | **Bloqué (`HTTP 403 Access Denied`)** en requête directe | **Élevée (métier)** — Utiliser l’API officielle EIA (clé gratuite) ou **[Banque mondiale Pink Sheet](09-banque-mondiale.md)** en alternative ouverte. |
| **OPEP** (OPEC Basket Price) | OPEP | `https://www.opec.org/opec_web/en/data_graphs/40.htm` | Carburants (benchmark mondial) | Web / XML | Publique OPEP | Mondial | Quotidienne | Active | **Bloqué (`HTTP 403 Just a moment...` Cloudflare)** | **Moyenne (accès automatisé restreint)**. |

## Constat structurant sur les carburants au Maroc
- Depuis la libéralisation fin 2015, il **n’existe pas d’API publique officielle des prix quotidiens à la pompe** au Maroc.
- La meilleure combinaison officielle ouverte reste : **rapports trimestriels du Conseil de la Concurrence** (marges & transmission réelle) + **cours internationaux du pétrole / gazole** ([Banque mondiale Pink Sheet](09-banque-mondiale.md), ou API EIA avec clé gratuite) + **change USD/MAD** ([Bank Al-Maghrib API](02-bank-al-maghrib.md)) + **statistiques TIC/fiscalité** ([TGR](05-mef-tgr.md)).
