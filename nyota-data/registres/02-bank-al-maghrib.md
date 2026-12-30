# Registre de source — Bank Al-Maghrib (BAM)

> **Producteur** : Bank Al-Maghrib (banque centrale du Maroc)  
> **Priorité** : **P0 (critique — référence officielle pour le change et les taux)**  
> **Complémentarité** : 43 jeux BAM (monnaie, crédit, bilans) sont déjà répertoriés dans [registre-sources-datagovma.md](../registre-sources-datagovma.md).

## Points d’accès et services vérifiés

| Nom | Producteur | URL | Domaine | Format | Licence | Couverture | Fréquence | Fraîcheur | Accès | Fiabilité justifiée |
|---|---|---|---|---|---|---|---|---|---|---|
| Portail API des développeurs BAM | Bank Al-Maghrib | [apihelpdesk.centralbankofmorocco.ma](https://apihelpdesk.centralbankofmorocco.ma/) | Change (cours de référence), courbe des taux BDT, adjudications | API REST (JSON) | Conditions développeurs BAM (clé personnelle) | Maroc (devises cotées MAD, BDT) | Quotidienne / selon marché | Active | `HTTP 200` (inscription + **clé API gratuite**) | **Élevée** — API REST officielle la plus propre du Maroc pour le change et les taux. |
| Cours de référence des changes | Bank Al-Maghrib | [bkam.ma/.../Cours-de-change](https://www.bkam.ma/Marches/Principaux-indicateurs/Marche-des-changes/Cours-de-change) | Change | HTML, export web | Publique institutionnelle | Devises contre MAD | Quotidienne (jours ouvrés) | Active | `HTTP 200` (ouvert) | **Élevée** — Référence légale/comptable officielle du taux de change MAD. |
| Stratégie data et statistiques | Bank Al-Maghrib | [bkam.ma/Statistiques](https://www.bkam.ma/Statistiques) | Monnaie, crédit, inflation (taux directeur), marchés | HTML, XLSX, PDF | Publique institutionnelle | Maroc | Mensuelle / trimestrielle / annuelle | Active | `HTTP 200` (ouvert) | **Élevée** — Portail maître des séries monétaires et financières. |
| Portail principal BAM | Bank Al-Maghrib | [www.bkam.ma](https://www.bkam.ma/) | Monnaie, politique monétaire, rapports annuels | HTML, PDF | Publique institutionnelle | Maroc | Continue | Active | `HTTP 200` | **Élevée** — Institution centrale. |
| Racine API (`api.centralbankofmorocco.ma/`) | Bank Al-Maghrib | `https://api.centralbankofmorocco.ma/` | Endpoints API | — | — | — | — | — | **`HTTP 404` à la racine** | **Restriction technique** — Endpoint racine non navigable ; passer par le portail `apihelpdesk` pour la doc et les routes exactes. |
| Ancienne URL SDDS | Bank Al-Maghrib | `https://www.bkam.ma/Statistiques/Norme-speciale-de-diffusion-des-donnees` | SDDS / FMI | — | — | — | — | — | **`HTTP 404`** | **Obsolète** — URL modifiée lors de la refonte du menu Statistiques. |

## Doublons, restrictions, anomalies et limites
- **Complémentarité critique vs `data.gov.ma`** : les 43 jeux BAM sur `data.gov.ma` (maj `2026-11-02`) couvrent monnaie, crédit et comptes de patrimoine, **mais PAS les cours de change quotidiens ni les courbes BDT**.
- **Restriction** : l’API REST exige une **inscription gratuite et une clé d’API**.
- **Anomalie de sous-domaine** : `developers.centralbankofmorocco.ma` est injoignable (erreur connexion) ; seul `apihelpdesk.centralbankofmorocco.ma` a répondu `200 OK`.
