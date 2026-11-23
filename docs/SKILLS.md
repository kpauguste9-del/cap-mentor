# Skills Codex — le catalogue de Cap Mentor

> Une **skill** est un module de savoir-faire chargé **à la demande**, quand la
> tâche touche son domaine. C'est ce qui distingue un agent « qui sait coder »
> d'un agent « qui sait faire ce produit ».
> Emplacement : `.agents/skills/<nom>/SKILL.md`.
> Quatre skills sont déjà écrites dans le dépôt (marquées ✅) ; les autres sont
> à produire aux jalons indiqués dans `docs/ROADMAP.md`.

---

## 1. Guidelines vs Skills — la distinction qui change tout

| | **Guideline** (AGENTS.md, règles Boost) | **Skill** (`.agents/skills/*`) |
|---|---|---|
| Chargement | toujours, à chaque session | seulement si la tâche y touche |
| Contenu | invariants, conventions, interdits | procédure, patterns, pièges, checklist |
| Taille | doit rester digeste | peut être détaillée |
| Sert à | ne pas casser les règles | bien faire un domaine précis |

Erreur classique : tout mettre dans `AGENTS.md`. Résultat — un contexte saturé
et un agent qui perd la moitié des consignes. Règle : **dans `AGENTS.md`, un
paragraphe ; dans une skill, le mode d'emploi.**

---

## 2. Catalogue

### P0 — socle (à avoir avant la première feature)

| # | Skill | Déclencheurs | Ce qu'elle contient | État |
|---|---|---|---|---|
| 1 | `laravel-boost-usage` | toute session | quand et comment interroger Boost, quelles questions poser, comment enregistrer une règle | ✅ |
| 2 | `laravel-modular` | nouveau module, nouvelle action | squelette module, Action invokable, DTO readonly, Policy, event, job idempotent, test Pest | ✅ |
| 3 | `livewire-ui` | composant, page, formulaire | composants Livewire 3, wire:model, loading/empty/error, tokens de design, i18n, RTL, a11y | ✅ |
| 4 | `db-pgvector` | migration, recherche | schéma, index (HNSW, GIN), requêtes hybrides, EXPLAIN, migrations réversibles | ✅ |

### P1 — les moteurs différenciants

| # | Skill | Déclencheurs | Ce qu'elle contient | État |
|---|---|---|---|---|
| 5 | `llm-agent-tools` | créer/modifier un agent texte | prompt-as-code, schéma de sortie, tool calling, garde-fous serveur, budget, traces | ✅ |
| 6 | `voice-agent` | agent vocal, entretien | pipeline VAD/STT/LLM/TTS, barge-in, latence, tokens LiveKit, transcript, bilan | ✅ |
| 7 | `realtime-livekit` | meet, appel vidéo, présence | rooms, tokens, webhooks, egress, reconnexion, dynacast, test réseau dégradé | ✅ |
| 8 | `forum-moderation` | forum, posts, signalements | threads, recherche full-text, diffusion Reverb, file de modération, réputation, anti-spam | ✅ |
| 9 | `exam-bank-rag` | ingestion d'épreuves, retrieval | OCR FR/AR, segmentation, taxonomie, LaTeX, retrieval hybride filtré, provenance | ✅ |
| 10 | `adaptive-mastery` | séries, progression élève | modèle de maîtrise, diagnostic, séquencement, explicabilité, feedback loop | ⬜ M2 |
| 11 | `ai-eval-gate` | tout changement de prompt/modèle | jeux d'éval dorés, seuils, CI, régression, red teaming | ✅ |
| 12 | `privacy-minors` | toute donnée élève | pseudonymisation, registre PII, rétention, consentement, CNDP 09-08 | ⬜ M0 (obligatoire avant l'espace élève) |
| 13 | `realtime-observability` | latence, incident | traces LLM, métriques LiveKit, budgets, alerting, dashboards | ⬜ M3 |
| 14 | `payment-entitlements` | abonnement, quota IA | plans, entitlements, webhooks signés, idempotence, dunning | ⬜ M4 |

---

## 3. Anatomie d'une skill qui marche

```markdown
---
name: voice-agent
description: Utiliser quand la tâche touche l'agent vocal (sessions,
  transcription, latence, barge-in, bilan d'entretien).
---

# Voice agent

## Quand m'utiliser / quand ne pas m'utiliser
## Le modèle mental (pipeline, qui possède quoi)
## Procédure en étapes numérotées
## Patterns de code (courts, réels, copiables)
## Pièges connus (ce qui casse en vrai)
## Checklist avant de rendre la tâche
## Où lire la suite (fichiers du dépôt)
```

Règles d'écriture :

1. **Impératif, pas descriptif.** « Fais X », pas « il serait bon de ».
2. **Un exemple de code court vaut trois paragraphes.**
3. **La section « Pièges » est la plus précieuse** : c'est l'expérience accumulée.
4. **Une skill = un domaine.** Si elle dépasse ~250 lignes, la découper.
5. **Elle cite les fichiers du dépôt** qu'elle concerne, pour que l'agent ouvre
   le bon endroit.
6. **Elle se met à jour après chaque incident.** Un bug de production qui n'a pas
   produit une ligne de skill est une occasion perdue.

---

## 4. Comment Codex choisit la bonne skill

Le champ `description` du frontmatter est le seul signal de déclenchement. Il
doit contenir **les mots que le développeur emploiera réellement** :

- ✅ « Utiliser quand la tâche touche l'agent vocal, un entretien, la
  transcription, la latence ou le barge-in. »
- ❌ « Documentation du module audio. »

Écrire la description comme un critère de recherche, pas comme un titre.

---

## 5. Hygiène

- Une skill périmée est **plus dangereuse** qu'une skill absente : elle fait
  confiance à une API qui a changé. Relire les skills à chaque montée de version
  majeure (Laravel, Livewire, LiveKit).
- Toute règle durable découverte pendant une tâche doit finir soit dans
  `AGENTS.md` (invariant), soit dans une skill (procédure), soit dans une ADR
  (décision). Sinon elle est perdue à la fin de la session.
- Les skills sont versionnées : elles font partie du produit, pas de la
  configuration locale.
