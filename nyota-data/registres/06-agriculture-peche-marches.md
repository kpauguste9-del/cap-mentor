# Registre de source — Agriculture, pêche & marchés alimentaires nationaux

> **Producteurs** : MAPMDREF (Ministère de l’Agriculture, de la Pêche Maritime…), ONICL, ONSSA, ONP, Département de la Pêche Maritime, système historique ASAAR  
> **Priorité** : **P1 (alimentation, céréales, intrants & marchés de gros)**

## Points d’accès vérifiés

| Nom | Producteur | URL | Domaine | Format | Licence | Couverture | Fréquence | Fraîcheur | Accès | Fiabilité justifiée |
|---|---|---|---|---|---|---|---|---|---|---|
| Portail Agriculture (MAPMDREF) | MAPMDREF | [www.agriculture.gov.ma](https://www.agriculture.gov.ma/) | Agriculture, production, intrants | HTML, PDF | Publique institutionnelle | Maroc | Variable | Active | `HTTP 200` (sous-page `/fr/chiffres-cles` → `404`) | **Élevée (source officielle)** mais **Faible (automatisation)** : pas d’API/catalogue structuré clair. |
| ONP — Office National des Pêches | ONP | [www.onp.ma](https://www.onp.ma/) | Alimentation / produits de la mer (volumes & prix moyens halles) | HTML, PDF | Publique institutionnelle | Ports/halles Maroc | Mensuelle / annuelle | Active | `HTTP 200` | **Élevée** — Statistiques officielles de la pêche côtière et artisanale (volumes et valeurs = prix implicites). |
| Département de la Pêche Maritime | MPM | [www.mpm.gov.ma](https://www.mpm.gov.ma/) | Pêche maritime, exportations halieutiques | HTML, PDF | Publique institutionnelle | Maroc | Annuelle | Active | `HTTP 200` | **Moyenne à élevée** — Complète les 7 jeux `Mer en chiffres 2022` de `data.gov.ma`. |
| ONSSA | ONSSA | [www.onssa.gov.ma](https://www.onssa.gov.ma/) | Sécurité sanitaire, agréments alimentaires/intrants | HTML, PDF, listes | Publique institutionnelle | Maroc | Continue | Active | `HTTP 200` | **Moyenne** — Utile pour référentiels/agréments sanitaires et intrants, pas de séries de prix. |
| **ONICL** (céréales & légumineuses) | ONICL | `https://www.onicl.org.ma/` / `http://www.onicl.org.ma/` | Alimentation / céréales, stocks, subventions, prix cibles | Web / circulaires PDF | Publique institutionnelle | Maroc | Continue / campagnes | Non vérifiable | **Panne / timeout** (HTTP & HTTPS en `ConnectTimeout`) | **Faible (opérationnellement ce jour)** — Institution clé du marché céréalier mais portail injoignable lors du contrôle. |
| **ASAAR** (système historique prix agricoles) | MAPMDREF (ex-service) | `https://asaar.agriculture.gov.ma/` / `https://www.assaaar.ma/` | Prix agricoles & marchés de gros | — | — | — | — | — | **Inaccessible / hors service** (`ERR`) | **Exclue (arrêtée)** — Service historique disparu/inactif sous sa forme initiale (conservé pour traçabilité). |

## Limites critiques et trou de couverture
- **Absence de portail open data national centralisé des prix des marchés de gros** (fruits, légumes, viandes, bétail) au Maroc après l’arrêt du service **ASAAR**.
- **Alternatives à croiser** : **[FAO FPMA](10-fao-fpma-faostat.md)** (prix intérieurs alimentaires suivis au Maroc), **[Banque mondiale Pink Sheet](09-banque-mondiale.md)** (cours internationaux blé/engrais/sucre), et l’**IPC alimentaire mensuel du HCP** (`data_i4166` sur `data.gov.ma`).
