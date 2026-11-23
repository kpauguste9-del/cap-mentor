# ADR NNNN — Titre de la décision

- **Date** :
- **Statut** : proposée | acceptée | remplacée par ADR-NNNN
- **Décideur(s)** :
- **Impacte** : modules, agents, données, coût

## Contexte

Quel problème, quelles contraintes réelles (techniques, produit, légales,
budget, compétences de l'équipe). Où l'on en est aujourd'hui.

## Options envisagées

| Option | Avantages | Inconvénients | Coût |
|---|---|---|---|
| A | | | |
| B | | | |

## Décision

L'option retenue, en une phrase claire, puis les raisons décisives.

## Conséquences

- **Positives** :
- **Négatives / dettes assumées** :
- **À revisiter si** : (seuil de volume, changement de fournisseur, coût…)

## Suivi

- Tâches issues de cette décision
- Métrique qui indiquera si la décision était bonne
- Date de réexamen

---

> Rappel : une déviation non documentée par rapport à `docs/ARCHITECTURE.md` est
> un bug. Décisions déjà actées à formaliser en premier :
> - monolithe modulaire Laravel plutôt que microservices ;
> - Reverb pour l'applicatif, LiveKit pour le média (pas de WebRTC maison) ;
> - PostgreSQL + pgvector plutôt qu'une base vectorielle externe ;
> - pipeline LiveKit Agents pour la voix plutôt que le Realtime API en direct ;
> - génération d'exercices ancrée sur des items validés (pas de génération libre).
