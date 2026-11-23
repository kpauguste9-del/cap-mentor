# MCP — la trousse d'outils de Codex sur Cap Mentor

> Config prête à l'emploi : `.codex/config.toml`.
> Principe : **un MCP ne se justifie que s'il apporte une capacité que le modèle
> n'a pas** (données réelles, action système, feedback de vérité). Un MCP qui
> duplique la doc ou la mémoire coûte des tokens et dégrade la concentration.

---

## 1. Les trois niveaux de MCP

| Niveau | Rôle | Exemples | À activer |
|---|---|---|---|
| **P0 — Vérité du dépôt** | empêche d'inventer l'API, le schéma, les versions | `laravel-boost`, `context7` | toujours |
| **P1 — Vérité du système** | voir la base, le navigateur, les erreurs, le design | `postgres-dev`, `playwright`, `chrome-devtools`, `sentry`, `figma`, `github` | selon la tâche |
| **P2 — Métier** | donner à Codex les capacités spécifiques du produit | serveur MCP maison `cap-mentor` | quand le domaine est stable |

Ne pas empiler les P2 avant que les P0/P1 soient propres : c'est la première
cause d'agents « confus ».

---

## 2. Pourquoi Laravel Boost est le MCP n°1

Il comble exactement le trou où les agents échouent sur Laravel : ils inventent
des méthodes, ignorent la version installée, ne voient pas le schéma réel.

Ce qu'il expose (à exploiter systématiquement, pas occasionnellement) :

| Outil | Usage concret sur Cap Mentor |
|---|---|
| `application-info` | versions PHP/Laravel, packages du `composer.json`, modèles Eloquent → l'agent sait qu'il est sur Laravel 13 + Livewire 3 avant de coder |
| `database-schema` | schéma réel avant toute migration : évite les colonnes fantômes et les doublons d'index |
| `database-query` | vérifier une requête, un plan, un index pgvector manquant |
| `search-docs` | documentation Laravel indexée (17k entrées, recherche sémantique) → **fin des hallucinations d'API** |
| `read-log-entries` / `last-error` | l'agent lit l'erreur réelle au lieu de deviner |
| `browser-logs` | erreurs console du navigateur (utile sur l'île JS de la salle d'appel) |
| `get-absolute-url` | génère des URLs valides pour les tests |
| `record-rule` | inscrit une règle durable dans `.ai/rules` → l'agent apprend le projet entre deux sessions |

Installation :

```bash
composer require laravel/boost --dev
php artisan boost:install     # choisir Codex + skills
codex mcp add laravel-boost -- php "artisan" "boost:mcp"
```

> ⚠️ `boost:install` génère son propre `AGENTS.md`. **Fusionner** ses sections
> (guidelines Laravel) avec le nôtre, puisqu'il est régénéré à chaque
> `boost:update`. Le nôtre porte les règles produit ; le sien porte les règles
> framework. Les deux sont nécessaires.
> Les fichiers générés (`.mcp.json`, `boost.json`) peuvent rester hors Git.

---

## 3. Règles d'hygiène MCP (à appliquer, pas à espérer)

1. **Lecture seule par défaut.** Le MCP Postgres se connecte avec un rôle
   `SELECT` only, sur une base de dev. Toute requête d'écriture doit être
   interdite au niveau PostgreSQL, pas au niveau du prompt.
2. **Pas de secret dans `config.toml`.** Uniquement `env_vars` (noms). Les
   valeurs vivent dans l'environnement du shell ou dans un gestionnaire de
   secrets.
3. **Allowlist d'outils.** Un serveur avec 40 outils dilue le contexte. Utiliser
   `enabled_tools` / `disabled_tools` pour n'exposer que ce qui sert au projet.
4. **Approbation sur les actions destructrices.** `approval_mode = "prompt"`
   sur toute requête SQL, tout déploiement, tout envoi de message.
5. **Un serveur = une responsabilité.** Ne pas chercher un « MCP qui fait tout ».
6. **Vérifier `/mcp` en début de session.** Un serveur silencieusement absent est
   pire que pas de serveur : l'agent croit avoir l'outil et invente.
7. **Traçabilité des sorties.** Les sorties MCP (schéma, logs, réponses Sentry)
   qui contiennent de la PII ne doivent jamais être recopiées dans un prompt LLM
   produit ni dans un commit.

---

## 4. Choix explicitement écartés (et pourquoi)

| Écarté | Raison |
|---|---|
| `server-memory` (graphe) | redondant avec les règles Boost (`.ai/rules`), les ADR et `AGENTS.md`. Bruit de contexte. À rouvrir seulement si des décisions se perdent vraiment entre sessions. |
| `server-sequential-thinking` | utile pour un exercice d'architecture ponctuel, coûteux en tokens en permanence. À activer à la demande, jamais par défaut. |
| `filesystem` | Codex lit déjà le dépôt ; un accès FS large augmente la surface d'erreur et le bruit. Le sandbox `workspace-write` suffit. |
| Un MCP vectoriel externe dédié | `pgvector` + retrieval dans le code applicatif suffit et reste testable. Un MCP de recherche sémantique ne doit pas devenir le cerveau du RAG produit. |
| MCP « tout-en-un » d'agent builder | boîte noire non testable, impossible à versionner, contraire à la règle « prompts = code ». |

---

## 5. MCP par phase du projet

| Phase | MCP à garder actifs |
|---|---|
| Fondations (auth, modèle de données, livewire) | `laravel-boost`, `context7`, `postgres-dev`, `figma` |
| Forum + notifications | + `playwright`, `chrome-devtools` |
| Meet / room vidéo | + `chrome-devtools` (WebRTC, jitter), `playwright` (E2E room), `sentry` |
| Agent vocal | + `sentry` (latence), serveur MCP maison (`recent_llm_traces`, `room_diagnostics`) |
| Banque d'épreuves | + serveur MCP maison (`search_exam_bank`, `run_agent_eval`) |
| Mise en production | `sentry`, `github`, désactiver `postgres-dev` (ou le pointer sur une réplique de lecture) |

---

## 6. Le serveur MCP maison `cap-mentor` (P2)

Objectif : donner à Codex des **yeux sur les données du produit** que ni Laravel
Boost ni Postgres ne donnent proprement.

```
php artisan mcp:serve --stdio
```

Outils à implémenter, dans cet ordre, tous **en lecture seule** au départ :

| Outil | Signature | Pourquoi |
|---|---|---|
| `search_exam_bank` | `(query, level?, discipline?, chapter?, k=10)` | tester le retrieval réel avant de toucher au prompt de génération : c'est là que 80 % des bugs de qualité se cachent |
| `get_item_provenance` | `(item_id)` | vérifier qu'un item généré a bien une source vérifiée |
| `get_student_mastery` | `(pseudo_id, discipline)` | construire une série de test réaliste sans données nominatives |
| `recent_llm_traces` | `(agent, hours=24, limit=50)` | debug des agents sans ouvrir Langfuse à la main |
| `run_agent_eval` | `(agent, dataset, subset?)` | lancer les évals depuis le fil de discussion |
| `room_diagnostics` | `(room_id)` | taux de join, jitter, egress, erreurs LiveKit |
| `purge_test_data` | `(scope)` | **écriture**, réservé au sandbox, `approval_mode="prompt"` |

Contraintes de conception :

- **stdio uniquement**, jamais exposé sur un port public.
- Aucune donnée nominative : uniquement des identifiants pseudonymisés, jamais
  de nom, d'email ni d'établissement.
- Chaque outil **journalise son appel** (qui, quoi, quand) : un outil MCP est un
  accès aux données, il doit être auditable.
- Tests dédiés : chaque outil MCP a un test feature qui vérifie les scopes et le
  refus d'accès hors rôle.

---

## 7. Commandes utiles

```bash
codex mcp list                       # serveurs configurés
codex mcp add <nom> -- <cmd> <args>  # ajout manuel
codex mcp login sentry               # OAuth
# en session
/mcp                                 # état + outils disponibles
/apps                                # connecteurs disponibles
```
