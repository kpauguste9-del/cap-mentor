# AGENTS.md — Cap Mentor

> Contrat d'exploitation pour les agents de code (Codex CLI en premier).
> Ce fichier est lu à chaque session. Il prime sur toute convention par défaut.
> Fichiers complémentaires : `docs/ARCHITECTURE.md`, `docs/AI-PLAYBOOK.md`,
> `docs/MCP.md`, `docs/SKILLS.md`, `docs/DATA-MODEL.md`, `docs/TIERS.md`, les ADR.
> Les skills sont installées **sur la machine** (`~/.agents/skills/`), pas dans ce
> dépôt : voir `codex-skills/README.md` et `docs/GUIDE-INSTALLER-SKILLS.md`.

---

## 1. Le produit (à garder en tête avant d'écrire une ligne)

**Cap Mentor — L'académie des profs.** Plateforme marocaine d'augmentation des
compétences des enseignants (softskills + technique pédagogique).

Trois surfaces, une seule application :

| Surface | Public | Ce qu'on y fait |
|---|---|---|
| **Espace professeur** | Enseignant | Parcours de formation court, agent vocal d'entraînement, bibliothèque de ressources, classes & élèves, communauté |
| **Communauté** | Enseignants | Forum par région/matière, meet vidéo entre profs, mentorat nouveaux ↔ expérimentés, partage d'épreuves |
| **Espace élève** | Élève (+ parent) | Séries d'exercices adaptées au niveau réel, ressources ciblées, suivi de progression |

> **Qui est l'apprenant ? — question piège, à ne jamais se tromper.**
> Dans **l'entraînement**, l'apprenant est le **professeur**. Il n'y a pas
> d'élève apprenant dans la boucle de simulation : les élèves n'y apparaissent
> que comme **personas** (un élève qui décroche, un camarade moqueur, un parent).
> L'élève est apprenant dans **une autre partie du produit** — les séries
> d'exercices — et ses données de progression alimentent la préparation de cours
> du professeur. Voir §« Deux boucles ».

**Deux boucles distinctes, ne jamais les confondre :**

- **Boucle A — entraînement du professeur (le cœur).** Le professeur s'exerce à
  voix haute face à des interlocuteurs simulés, puis reçoit un bilan chiffré et
  une grille pédagogique. L'apprenant, c'est lui. Objectif : l'habituer au
  contexte réel avant qu'il y soit confronté.
- **Boucle B — préparation de l'épreuve.** Les progrès réels des élèves
  alimentent un agent qui propose au professeur **l'épreuve idéale** et l'aide à
  bâtir sa fiche de cours. Ici l'élève est apprenant, et le professeur reste
  décideur.

**Deux moteurs IA distincts, ne jamais les confondre :**

1. **Agents conversationnels** (voix + texte) : `Mentor` (jeu de rôle entretien
   parent/élève), `Coach` (préparation de cours), `Sabi` (assistant bibliothèque),
   `Modérateur` (forum).
2. **Agent de la banque d'épreuves** : ingestion OCR de toute la banque
   d'épreuves marocaine → taxonomie → retrieval hybride → génération de séries
   calibrées sur le niveau de l'élève → **validation humaine obligatoire**.

Un agent qui produit du contenu pédagogique est un **proposeur**, jamais un
**décideur**. Le professeur garde la main (cf. écran « La communauté enrichit
votre banque d'épreuves »).

**Glossaire métier (utiliser ces termes dans le code, en anglais pour les
identifiants, en français pour l'UI)** : `level` (1AC…2BAC), `stream` (SM, SVT,
SES, Lettres), `discipline`, `chapter`, `competency`, `exam_kind` (local,
régional, national, contrôle), `session_year`, `resource`, `attempt`, `mastery`,
`mentor_session`, `room`, `thread`, `post`, `validation_status`.

---

## 2. Stack imposée

- **Backend** : Laravel 13.x (vérifié : 13.43.0), PHP 8.5 (vérifié), PostgreSQL 17 + `pgvector`, Redis 7.
- **Temps réel** : Laravel Reverb (websockets applicatifs : présence, forum,
  notifications) + **LiveKit** (SFU audio/vidéo, rooms, enregistrement, egress).
  Ne jamais implémenter de WebRTC point-à-point maison pour les appels de groupe.
- **Front** : Blade + Livewire 3 + Alpine pour le produit ; **une seule île JS**
  (Vue 3 ou React) pour la salle d'appel et l'agent vocal (WebRTC + waveform +
  transcription live). Pas de SPA globale.
- **Design** : respecter les tokens de la maquette (typo, espacements, palette
  crème/encre/terracotta, cartes arrondies, badges). FR par défaut, EN, AR (RTL).

> **Environnement — règle stricte (voir `docs/ENVIRONNEMENT.md`, et
> `docs/REPARATIONS.md` en cas de panne).**
> Aucun agent ne choisit son environnement. Interdits : conteneur improvisé hors
> de `docker/`, image téléchargée pour contourner un prérequis, écriture d'un
> environnement jetable dans `/tmp`, `sudo`/`chown`/`chmod` sans accord,
> installation de paquet système, modification de `.codex/` ou `docs/` sans que
> la tâche le demande. **Si un prérequis manque : s'arrêter et le signaler.**
>
> **Versions — ne jamais deviner.** `AGENTS.md` annonce Laravel 13.x ; c'est une
> intention, pas une vérification. Toujours rapporter les versions réellement
> installées (`php -v`, `composer show laravel/framework | head -3`). Un écart
> entre ce document et la machine se **signale**, il ne se contourne pas.
- **Queues** : Redis + Horizon. Tout ce qui dépasse 500 ms va en job.
- **Recherche** : PostgreSQL full-text (`tsvector`) + `pgvector` (HNSW) pour le
  retrieval hybride. Ne pas ajouter une base vectorielle externe sans ADR.
- **IA** : Prism (ou SDK éditeur) pour le texte. **La voix suit l'ADR 0001 :
  pipeline en cascade** (STT → LLM → TTS orchestré par LiveKit Agents, modèles
  Kyutai / Voxtral). **Aucune API speech-to-speech pour le cœur du produit** :
  une session S2S ne porte qu'une seule voix, or le produit exige plusieurs
  personas distinctes dans la même conversation. Abstraction obligatoire
  derrière `LlmClient`, `SttClient`, `TtsClient`.
- **Observabilité** : Sentry (erreurs + traces), Laravel Pulse, logs structurés
  JSON, traçage LLM (Langfuse auto-hébergé ou équivalent).
- **Conteneur `laravel.test`** : l'image Sail n'embarque ni Composer v2 ni
  `docker compose` v2. Le warning au démarrage
  (« failed to resolve dockerComposeBinary… Docker Compose is configured to
  build using Bake, but buildx isn't installed ») est **normal et sans effet** :
  le build se fait côté hôte. Ne jamais lancer `sail composer …` sans Composer
  installé dans le conteneur — utiliser `sail bin …`, `sail artisan …`, ou
  installer Composer avec `sail root-shell` si le besoin est confirmé.
- **Tests** : Pest 5 (unit/feature), Playwright (E2E parcours critiques),
  `promptfoo` (évals IA en CI).

> **Avant d'écrire du code, lire `docs/REGLES-DEV.md`.** Les 14 règles
> qu'il contient viennent d'échecs réels de ce dépôt (nom de fichier codé
> en dur, conflit de dépendances non vérifié, script jamais exécuté,
> « vert » conclu depuis un test qui ne touche pas la cible). Chacune a
> coûté du temps une première fois.

Toute déviation doit être justifiée dans une ADR (`docs/adr/NNNN-*.md`) et
approuvée avant implémentation. Une déviation non documentée est un bug.

---

## 3. Architecture : monolithe modulaire, pas de spaghetti

Un seul déploiement Laravel, découpé en **modules métier** sous `app/Modules/`.
Chaque module est autonome : routes, actions, DTOs, policies, events, jobs,
migrations, tests.

```
app/Modules/
  Identity/      profils, rôles, consentements, vérification enseignant
  Learning/      parcours, modules, leçons, progression, quiz
  MentorVoice/   scénarios, sessions vocales, transcriptions, bilans
  Classroom/     classes, élèves, établissements, affectations
  Library/       ressources, tags, favoris, partages
  Community/     forum, threads, posts, réactions, modération
  Meet/          rooms, participants, enregistrements, mentorat
  ExamBank/      ingestion, taxonomie, épreuves, items, retrieval
  Adaptive/      mastery élève, génération de séries, sequencing
  Billing/       abonnements, entitlements, facturation
  AiCore/        clients LLM/STT/TTS, prompts, guards, traces, coûts
```

**Invariants non négociables**

1. **Contrôleur = 5 lignes.** Validation en Form Request, logique dans une
   `Action` invokable, réponse en `Resource` ou vue Livewire.
2. **Pas de logique métier dans les modèles Eloquent** au-delà de scopes,
   casts, relations et accesseurs. Pas de `save()` en cascade implicite.
3. **Une Action = une transaction.** Effets de bord (mail, push, LLM, egress)
   en dehors de la transaction, via events + jobs idempotents.
4. **Chaque écriture qui compte émet un event de domaine.** Les consommateurs
   (notifications, analytics, indexation RAG) sont des listeners.
5. **Idempotence obligatoire** sur tout job IA, tout webhook (LiveKit egress,
   paiement, transcription) : clé d'idempotence persistée en base.
6. **Aucun appel LLM dans le cycle requête/réponse** sauf streaming court.
   Les générations longues passent par une queue + diffusion Reverb.
7. **Aucune donnée de production en local.** Seeds + factories + fixtures
   anonymisées uniquement.
8. **Aucun secret dans le code, les tests, les fixtures, les prompts.** `.env`
   seulement, jamais commité, jamais loggé.

---

## 4. Conventions de code

- `declare(strict_types=1);` partout. Types de retour explicites. Pas de
  `mixed` sans commentaire.
- **Pint** (preset `laravel`) + **Larastan niveau 6 minimum** sur `app/`.
  Une PR qui baisse le niveau d'analyse est refusée.
- Nommage : `CreateThreadAction`, `ThreadCreated`, `ThreadPolicy`,
  `StoreThreadRequest`, `ThreadResource`, `IngestExamPdfJob`.
- **DTOs** en `readonly class` pour tout ce qui traverse une frontière
  (HTTP → Action, Action → Job, Job → LLM). Jamais de `array` non typé.
- **Validation** : Form Requests + règles nommées réutilisables. La validation
  d'entrée LLM passe par un schéma JSON strict (skill `llm-agent-tools`).
- **Enums PHP 8.4** pour les états (`MasteryLevel`, `ValidationStatus`,
  `SessionState`). Pas de magic strings.
- **Dates** : stocker en UTC, afficher en `Africa/Casablanca`. Attention : le
  Maroc change d'heure (RAMADAN/DST). Utiliser `CarbonImmutable` + timezone
  configurée, tester les bascules.
- **i18n** : aucune chaîne UI en dur. `lang/fr`, `lang/en`, `lang/ar`.
  Toute nouvelle clé arrive dans les trois langues ou la PR est incomplète.
- **Accessibilité** : cible WCAG 2.2 AA. Focus visible, labels, contrastes,
  `aria-live` pour la transcription, navigation clavier complète.
- **RTL** : utiliser les propriétés logiques CSS (`margin-inline-start`), jamais
  `left/right`. Tester la vue en `dir="rtl"`.

---

## 5. Règles IA (les plus importantes du projet)

1. **Les prompts sont du code.** Fichiers versionnés sous
   `resources/prompts/{agent}/{version}.md`, jamais des chaînes concaténées
   dans une classe, jamais éditées directement en base.
2. **Prompt = rôle + contraintes + schéma de sortie + critères de refus.**
   Un prompt sans schéma de sortie strict est un refus de PR.
3. **Sortie structurée obligatoire** (JSON Schema / tool call) pour tout ce qui
   est persisté. Le texte libre ne va qu'à l'écran.
4. **Garde-fous côté serveur, pas dans le prompt.** Coût max par session, nombre
   max de tours, liste blanche d'outils, filtrage PII en entrée et en sortie.
5. **Évaluer avant de merger.** Tout changement de prompt, de modèle, de
   température ou de schéma exige un passage du jeu d'éval doré
   (`evals/{agent}.yaml`) avec seuils non régressifs. Un changement de modèle
   sans éval est un incident en attente.
6. **Traçabilité** : chaque appel LLM enregistre modèle, version de prompt,
   tokens, coût, latence, `trace_id`, décision de garde-fou. Sans ça, pas de
   debug possible en production.
7. **Contenu pédagogique = validation humaine.** Les items d'exercice générés
   arrivent en `validation_status = pending`. Aucune exposition élève sans
   passage en `approved` par un enseignant (rôle `validator`).
8. **Jamais d'invention de référentiel.** Si le retrieval ne trouve pas la
   source, l'agent doit refuser ou demander une précision. Interdiction de
   générer un exercice attribué à une session d'examen réelle sans source
   vérifiée (risque de fraude documentaire).
9. **Voix** : barge-in, VAD, budget de latence < 900 ms p50 entre fin de parole
   et première syllabe de réponse. Toute régression de latence est un bug P1.
10. **Coût** : chaque agent a un budget par session et par utilisateur/jour,
    vérifié côté serveur avant appel.

Détail complet dans `docs/AI-PLAYBOOK.md`. Charger la skill correspondante
(`voice-stack`, `turn-arbiter`, `simulation-tiers`, `pedagogical-rubric`,
`simulation-engine`) avant de toucher au domaine. Ces skills sont installées
dans `~/.agents/skills/`, pas dans le dépôt.

---

## 6. Sécurité & conformité (Maroc)

- **Loi 09-08 / CNDP** : toute collecte de données personnelles (élèves, parents,
  enseignants) exige finalité documentée, base légale, durée de conservation,
  et déclaration CNDP. Toute nouvelle table contenant de la PII doit être
  listée dans `docs/DATA-MODEL.md` section « Registre PII ».
- **Mineurs** : les données élèves sont sensibles. Pseudonymisation par défaut
  vers les fournisseurs LLM (ID opaque, jamais nom + établissement). Pas
  d'entraînement sur données élèves. Rétention configurable, purge automatique.
- **Enregistrements vidéo (meet)** : consentement explicite de chaque
  participant, bandeau visible, durée de conservation limitée, accès par URL
  signée expirante. Un participant qui refuse bloque l'enregistrement.
- **AuthZ** : une Policy par modèle exposé. Aucune vérification de rôle dans un
  contrôleur. `Gate::authorize()` avant toute action sensible. Tester le
  négatif (403) systématiquement.
- **Rate limiting** par IP + par utilisateur + par room. Les endpoints IA et
  auth sont les plus stricts.
- **Uploads** : validation MIME réelle (magic bytes), taille, antivirus,
  stockage privé, URLs signées. Jamais de fichier servi directement.
- **Webhooks** : signature vérifiée, rejeu borné, idempotence.
- **Dépendances** : `composer audit` + `npm audit` en CI, pas de merge avec
  vulnérabilité critique.

---

## 7. Budgets de performance (testés, pas espérés)

| Chemin | Budget |
|---|---|
| API JSON p95 | < 300 ms |
| Rendu Livewire p95 | < 200 ms (+ pas de N+1) |
| Chargement forum (50 posts) | < 8 requêtes SQL |
| Upload ingestion PDF → job créé | < 1 s |
| Agent vocal : fin de parole → 1re syllabe | < 900 ms p50, < 1,5 s p95 |
| Premier token texte (streaming) | < 700 ms p50 |
| Room join (token + connexion) | < 1,5 s |

Instrumenter avec Pulse/Telescope. Toute PR qui ajoute une requête dans une
boucle est refusée.

---

## 8. Tests & Definition of Done

**Pyramide** : unit (Actions, DTO, calculateurs mastery) → feature (HTTP,
policies, events) → E2E Playwright (login, rejoindre un meet, session vocale
courte, génération de série) → évals IA (promptfoo).

Une tâche est **terminée** quand :

- [ ] Tests écrits **avant** l'implémentation (au moins le cas nominal + 2 cas
      limites + le cas d'autorisation refusée).
- [ ] `php artisan test` vert, `./vendor/bin/pint --test`,
      `./vendor/bin/phpstan analyse` sans erreur.
- [ ] Migrations réversibles, index ajoutés pour toute colonne filtrée/triée.
- [ ] Policies + tests 403/401 pour chaque nouvelle route.
- [ ] Jobs idempotents, `retry_after` > durée max, `failed()` géré.
- [ ] Clés de traduction FR/EN/AR présentes.
- [ ] Éval IA passée si le changement touche un prompt, un schéma ou un modèle.
- [ ] Doc mise à jour (`docs/DATA-MODEL.md` si schéma, `docs/AI-PLAYBOOK.md`
      si comportement d'agent).
- [ ] Aucun secret, aucun `dd()`, `var_dump()`, `console.log()` résiduel.
- [ ] Résumé de PR : quoi, pourquoi, risque, rollback, coût IA estimé.

---

## 9. Méthode de travail attendue de l'agent

1. **Lire avant d'écrire.** Ne jamais inventer une API Laravel 13 : vérifier
   avec `laravel-boost` (`search-docs`) ou Context7. Une API inventée est la
   faute la plus grave.
2. **Plan court d'abord.** Pour toute tâche > 1 fichier : lister les fichiers
   touchés, les migrations, les tests, avant d'écrire.
3. **Petit, vertical, testé.** Une slice fonctionnelle complète (route →
   action → policy → test → UI) plutôt que dix couches à moitié faites.
4. **Ne pas élargir le périmètre.** Pas de refactor opportuniste non demandé,
   pas de dépendance ajoutée sans justification dans la PR.
5. **Signaler les incertitudes.** Si une contrainte produit est ambiguë,
   poser la question au lieu de supposer. Si une API/package est incertain,
   le dire et proposer une vérification.
6. **Vérifier soi-même** : lancer les tests et les commandes de qualité avant
   d'annoncer que c'est fait. Ne jamais rapporter un succès non exécuté.

---

## 10. Interdits (fail the task, pas « à corriger plus tard »)

- Committer un `.env`, une clé API, un token, un dump de base.
- `php artisan migrate:fresh` sur une base non locale.
- Modifier une migration déjà déployée (en créer une nouvelle).
- `force push` sur `main`, merge sans CI verte.
- Appeler un fournisseur payant (LLM, TTS, SMS) dans la suite de tests.
- Désactiver un test, un garde-fou ou un rate limit pour faire passer la CI.
- Mettre un `if (app()->isProduction())` pour contourner une règle métier.
- Exposer une donnée élève à un fournisseur LLM sans pseudonymisation.
- Générer du contenu d'examen attribué à une session réelle sans source vérifiée.

---

## 11. Commandes de référence

```bash
php artisan test                       # suite complète
php artisan test --filter=Thread       # ciblé
./vendor/bin/pint --test               # style
./vendor/bin/phpstan analyse           # typage statique
php artisan horizon                    # workers
php artisan reverb:start               # websockets
php artisan boost:mcp                  # serveur MCP Laravel
npx promptfoo eval -c evals/mentor.yaml
npx playwright test
```

En cas de doute sur une API ou une version : demander la doc (Boost/Context7)
plutôt que deviner.
