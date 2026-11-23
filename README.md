# cap-mentor

Plateforme d'augmentation des compétences des enseignants — **Cap Mentor,
l'académie des profs** (Maroc).

> Statut : fondations. Aucun code applicatif pour l'instant — le socle
> d'ingénierie assistée par IA est en place (voir ci-dessous).

---

## Ce que contient le dépôt aujourd'hui

Rien de fonctionnel : uniquement le **kit d'exploitation Codex** qui conditionne
la qualité de tout le code à venir.

| Fichier | Rôle |
|---|---|
| `AGENTS.md` | contrat d'agent : produit, stack, modules, conventions, règles IA, sécurité, DoD |
| `.codex/config.toml` | configuration Codex CLI prête à l'emploi (modèle, sandbox, 9 serveurs MCP) |
| `docs/ARCHITECTURE.md` | vue d'ensemble, temps réel (meet/forum/voix), pipeline banque d'épreuves |
| `docs/MCP.md` | quels MCP, pourquoi, hygiène, choix écartés, MCP métier maison |
| `docs/SKILLS.md` | catalogue des skills, distinction guidelines/skills, anatomie |
| `docs/AI-PLAYBOOK.md` | les 5 agents, prompts-as-code, garde-fous, évals, latence, coût |
| `docs/DATA-MODEL.md` | esquisse de schéma + **registre PII** (CNDP loi 09-08) |
| `docs/UI-REFERENCE.md` | la maquette traduite en écrans et composants |
| `docs/ROADMAP.md` | M0 → M6, avec démo attendue par jalon |
| `docs/adr/0000-template.md` | gabarit de décision d'architecture |
| `.agents/skills/*/SKILL.md` | 10 skills : Boost, modularité Laravel, Livewire, pgvector, agents, voix, LiveKit, forum, banque d'épreuves, maîtrise, évals, données de mineurs |

**Les 10 skills disponibles** : `laravel-boost-usage`, `laravel-modular`,
`livewire-ui`, `db-pgvector`, `llm-agent-tools`, `voice-agent`,
`realtime-livekit`, `forum-moderation`, `exam-bank-rag`, `adaptive-mastery`,
`ai-eval-gate`, `privacy-minors`.

> Correction : il y en a **12**.

---

## Démarrage (à faire une fois le projet Laravel créé)

```bash
# 1. Laravel + MCP Laravel Boost
composer require laravel/boost --dev
php artisan boost:install          # choisir Codex + skills, PUIS fusionner AGENTS.md
codex mcp add laravel-boost -- php "artisan" "boost:mcp"

# 2. Marquer le dépôt comme fiable pour Codex
#    dans ~/.codex/config.toml :
#    [projects."/chemin/absolu/vers/cap-mentor"]
#    trust_level = "trusted"

# 3. Variables d'environnement attendues par .codex/config.toml
export CONTEXT7_API_KEY=...       # context7.com (gratuit)
export DATABASE_URI=...           # base de DEV, rôle SELECT only
export SENTRY_AUTH_TOKEN=...      # optionnel
export FIGMA_API_KEY=...          # optionnel

# 4. Vérifier
codex            # puis /mcp dans la session
```

---

## Règles de sécurité (non négociables)

- **Aucun secret dans le dépôt.** `.env` uniquement, jamais commité.
- Les fichiers générés par `boost:install` (`.mcp.json`, `boost.json`,
  `AGENTS.md` fusionné) sont versionnés **après fusion** ; ne pas écraser les
  règles produit.
- `.codex/config.toml` ne contient que des **noms** de variables, jamais de
  valeurs.
- Base Postgres exposée à l'agent : **rôle en lecture seule, base de dev
  uniquement**.
- Données d'élèves : voir `.agents/skills/privacy-minors/SKILL.md` avant toute
  écriture.

---

## Prochaine étape

`docs/ROADMAP.md` → **M0 (Fondations)** : auth, rôles, tokens de design, `AiCore`,
CI. Le premier commit de code doit arriver avec ses tests et son premier passage
d'éval.
