---
name: laravel-boost-usage
description: Utiliser au début de chaque session et dès qu'une API Laravel, une version de package, le schéma de base, une erreur applicative ou une erreur navigateur est en jeu. Explique quand et comment interroger Laravel Boost au lieu de deviner.
---

# Utiliser Laravel Boost (et arrêter d'inventer des API)

## Quand m'utiliser

Avant d'écrire du code Laravel non trivial, avant toute migration, face à une
erreur, ou quand une méthode de framework « semble exister ».

## La règle

**Ne jamais écrire une API Laravel de mémoire.** Boost expose la doc indexée du
projet et le schéma réel. Un agent qui devine produit du code plausible et faux :
c'est l'erreur la plus coûteuse sur ce projet.

## Les outils et leur usage exact

| Outil | Question à poser | Fréquence |
|---|---|---|
| `application-info` | quelle version de Laravel/Livewire/PHP, quels packages ? | début de session |
| `search-docs` | « comment fonctionne `cursorPaginate` avec une relation ? », « signature de `Broadcast::on` » | dès qu'une API est incertaine |
| `database-schema` | quelles colonnes/index existent sur `threads` ? | avant toute migration |
| `database-query` | cette requête renvoie-t-elle ce que je crois ? quel plan ? | avant d'optimiser |
| `last-error` / `read-log-entries` | quelle est l'erreur réelle ? | à chaque échec |
| `browser-logs` | quelles erreurs console sur la salle d'appel ? | UI temps réel |
| `get-absolute-url` | quelle URL absolue pour ce test ? | tests, mails |
| `record-rule` | quelle règle durable enregistrer ? | fin de tâche |

## Procédure de session

### 1. Au démarrage

```bash
php artisan boost:mcp     # vérifier que le serveur répond
```

Puis, en session Codex : `/mcp` → confirmer que `laravel-boost` est présent et
que les outils sont listés. Si absent, **le signaler** : ne pas continuer en
inventant.

### 2. Avant une fonctionnalité

1. `application-info` → versions réelles.
2. `database-schema` sur les tables concernées.
3. `search-docs` sur chaque API non triviale (Livewire 3, Reverb, Horizon).

### 3. Pendant

- Erreur de test → `last-error` ou `read-log-entries` avant toute hypothèse.
- Requête suspecte → `database-query` avec `EXPLAIN`.
- Comportement de navigation bizarre → `browser-logs`.

### 4. Après

Une règle durable découverte (une contrainte du projet, un piège récurrent) se
consigne avec `record-rule`, **et** se répercute dans `AGENTS.md` ou dans une
skill si elle est structurante. Une règle qui ne vit que dans une conversation
est perdue.

## Exemples de bonnes et mauvaises questions

- ❌ « Comment faire du Livewire ? » → trop large, réponse générique.
- ✅ « Dans Livewire 3, comment paginer une liste avec `cursorPaginate` en
  conservant l'état du filtre `search` entre les pages ? »

- ❌ « Montre-moi le schéma. » → énorme, dilue le contexte.
- ✅ « Quelles sont les colonnes et index de `items` liés à `exam_id`, et y a-t-il
  un index sur `validation_status` ? »

## Pièges connus

1. **Utiliser Boost comme un moteur de réponse unique.** Il donne la vérité
   framework ; l'architecture reste une décision humaine documentée en ADR.
2. **Recopier la sortie brute dans un commit ou un prompt produit.** Elle contient
   des détails internes ; n'extraire que ce qui est nécessaire.
3. **Ignorer `application-info`.** Coder pour Laravel 11 dans un projet 13 est la
   source classique de méthodes inexistantes.
4. **Oublier que `boost:install` régénère `AGENTS.md`.** Fusionner, ne pas
   écraser les règles produit.
5. **Laisser `database-query` en écriture.** Rôle PostgreSQL en lecture seule :
   la sécurité est dans la base, pas dans le prompt.

## Checklist

- [ ] Versions confirmées via `application-info` avant de coder.
- [ ] Schéma confirmé via `database-schema` avant toute migration.
- [ ] Toute API non triviale vérifiée via `search-docs`.
- [ ] Erreur réelle lue avant toute hypothèse.
- [ ] Règle durable enregistrée (`record-rule`) + reportée dans la doc.
- [ ] Aucune API écrite « de mémoire » dans le code livré.
