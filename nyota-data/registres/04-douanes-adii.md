# Registre de source — ADII (Douanes) & PortNet

> **Producteurs** : Administration des Douanes et Impôts Indirects (ADII) ; PortNet S.A.  
> **Priorité** : **P1 (importante pour les droits de douane, taxes d’importation et coûts à l’entrée)**

## Points d’accès vérifiés

| Nom | Producteur | URL | Domaine | Format | Licence | Couverture | Fréquence | Fraîcheur | Accès | Fiabilité justifiée |
|---|---|---|---|---|---|---|---|---|---|---|
| Portail ADII (Douanes) | ADII | [www.douane.gov.ma](https://www.douane.gov.ma/) | Commerce, fiscalité douanière, TIC | HTML, PDF | Publique institutionnelle | Maroc | Continue | Active | `HTTP 200` (ouvert) | **Élevée** — Autorité douanière officielle. |
| **Tarif ADIL** (nomenclature, droits & taxes) | ADII | [www.douane.gov.ma/adil/](https://www.douane.gov.ma/adil/) | Commerce / prix à l’import (droits, TVA, TIC) | Application web | Publique institutionnelle | Nomenclature SH complète | Réglementaire (à chaque Loi de Finances) | Active | **Bloqué WAF** (`HTTP 200`, corps : **`Request Rejected`** en requête automatisée) | **Élevée (métier) / Faible (automatisation)** — Référence légale des droits d’importation, mais protégée par WAF anti-bot. |
| PortNet (guichet unique commerce extérieur) | PortNet | [www.portnet.ma](https://www.portnet.ma/) | Commerce extérieur / logistique portuaire | Portail B2B / web | Conditions PortNet | Maroc (opérateurs inscrits) | Temps réel (opérationnel) | Active | `HTTP 200` (vitrine ouverte ; données opérationnelles privées) | **Moyenne (open data)** — Plateforme transactionnelle plutôt qu’open data publique. |

## Anomalies, restrictions et limites
- **WAF strict sur ADIL** : l’application renvoie un code `HTTP 200` trompeur contenant `"Request Rejected"`. Toute future vérification automatique doit inspecter le contenu et ne pas se fier au seul code HTTP.
- **Absence d’API open data publique** sur ADII pour le tarif douanier complet ou les statistiques mensuelles par position tarifaire.
- **Recommandation** : utiliser **[UN Comtrade](11-un-comtrade-onu.md)** pour les flux/valeurs unitaires d’importation et réserver ADIL à la consultation ponctuelle de droits/TIC.
