# BRIEF CODEX — Mission 01

> **Comment l'utiliser** : ouvre Codex à la racine du dépôt `cap-mentor`, puis
> colle tout ce qui suit la ligne de séparation. Ne rajoute rien : le brief est
> volontairement borné. Si tu veux élargir, fais-le en mission 02.

---

# MISSION 01 — Le moteur de simulation conversationnelle, en texte d'abord

Tu es sur le dépôt `cap-mentor`. **Lis d'abord, dans cet ordre :**

1. `AGENTS.md` — le contrat (produit, stack, conventions, interdits, DoD)
2. `docs/ARCHITECTURE.md`
3. `docs/DATA-MODEL.md`
4. `docs/AI-PLAYBOOK.md`
5. Les 5 skills du pack, installées sur la machine par
   `bash codex-skills/install.sh` (elles vivent dans `~/.agents/skills/`, **pas**
   dans le dépôt) : `simulation-tiers`, `turn-arbiter`, `pedagogical-rubric`,
   `voice-stack`, `simulation-engine`. En session Codex : `/skills`.
   Le dépôt contient leur source, dans `codex-skills/`.

Ne commence à écrire du code qu'après les avoir lus. Si un point est
contradictoire, **dis-le avant de coder**.

## 1. Contexte produit (à ne pas déformer)

Cap Mentor est une application **pour les enseignants** — enseignants de métier
et étudiants qui donnent des cours particuliers. Pas une application pour
élèves. Le cœur du produit est un **agent conversationnel d'entraînement**,
inspiré de Yoodli : le professeur s'entraîne à voix haute face à des
interlocuteurs simulés, puis reçoit un bilan chiffré + une grille pédagogique.

Deux invariants qui commandent TOUT le code de cette mission :

**Invariant 1 — la difficulté est une échelle de contexte, pas un curseur.**
On n'augmente pas la difficulté en changeant de sujet, mais en ajoutant des
**interlocuteurs simultanés** :

- Palier 1 : **une** personne (un parent inquiet, OU un élève qui décroche)
- Palier 2 : **deux** personnes qui se répondent (parent + élève)
- Palier 3 : **un petit groupe** (3 à 5 élèves, ou deux parents)
- Palier 4 et au-delà : **plusieurs fronts** (classe + parent qui relance)

Le nombre exact de paliers et leurs contenus seront précisés plus tard par le
fondateur. **Conséquence de conception obligatoire : la structure des paliers
doit être en DONNÉES (tables), pas en code.** Ajouter un palier ne doit jamais
demander une migration ni un déploiement.

**Invariant 2 — le score mesure la pédagogie, pas seulement l'élocution.**
Le ratio parole/écoute et les mots parasites comptent, mais le grille métier
compte davantage : *a-t-il accueilli l'émotion avant de parler de résultats ?
a-t-il posé une question ouverte ? a-t-il évité de surpromettre ? a-t-il fixé un
objectif réaliste ?*

## 2. Ce que tu dois construire dans cette mission

**Une seule chose : le moteur de simulation, en mode TEXTE.**
Pas de voix, pas de WebRTC, pas de LiveKit. Le texto d'abord parce qu'il permet
de valider 100 % de la logique métier (scénarios, paliers, personas, arbitre de
tour de parole, métriques, bilan) sans dépenser un centime de STT/TTS et sans
dépendre d'un fournisseur. La voix viendra en mission 02 et ne touchera que
deux classes (voir §5).

### Phase A — Réduite : les garde-fous qualité

> **Le squelette Laravel EST DÉJÀ INSTALLÉ.** Il a été construit par
> `scripts/bootstrap-laravel.sh` puis `scripts/installer-sail.sh`, et vérifié
> par `scripts/verifier-apres-bootstrap.sh` et `scripts/verifier-sail.sh`.
> **Ne lance JAMAIS `composer create-project` : il écraserait le dépôt.**
> Ne réinstalle ni Sail ni Pest.

État constaté le 2026-11-24, à ne pas redeviner :

| Composant | Version |
|---|---|
| Laravel | 13.43.0 |
| PHP | 8.5.13 (cli, NTS) |
| PostgreSQL | 17 + pgvector 0.8.7 (conteneur `pgsql`) |
| Redis | 7 (conteneur `redis`) |
| Sail | 1.71.0 |
| Pest | 5.3.7 |
| PHPUnit | 13.4.7 |

Toutes les commandes passent par **Sail** : `./vendor/bin/sail artisan …`,
`./vendor/bin/sail pest`, `./vendor/bin/sail composer …`. Jamais `php artisan`
directement — PHP n'est pas forcément installé sur l'hôte.

Ce que la Phase A demande donc réellement :

- Configurer **Pint** (preset `laravel`) et **PHPStan niveau 6**.

  `larastan/larastan` **est** compatible Laravel 13 : la branche 3.x courante
  (`v3.15.0`) déclare `illuminate/support ^11.44.2 || ^12.4.1 || ^13`, et le
  projet a `laravel/framework` **13.43.0**. Aucun contournement nécessaire.

  ```bash
  ./vendor/bin/sail composer require larastan/larastan --dev
  ```

  Puis `phpstan.neon` :

  ```neon
  includes:
      - vendor/larastan/larastan/extension.neon

  parameters:
      level: 6
      paths:
          - app
      excludePaths:
          - app/Http/Middleware/*.php
  ```

  Et dans `composer.json`, un script `analyse` pour que la CI et toi lanciez la
  même chose : `./vendor/bin/sail composer analyse`.

  ⚠️ Ne descends pas le niveau 6 pour faire passer la CI. Si un fichier résiste
  légitimement, mets un `ignoreErrors` **commenté** avec la raison.
- Vérifier que `.env.example` est complet (PostgreSQL + Redis, aucune valeur
  secrète) et que `phpunit.xml` est cohérent avec la stack.
  ⚠️ `phpunit.xml` du modèle Laravel 13 pointe sur **SQLite `:memory:`** : les
  tests ne voient pas le PostgreSQL du compose, donc **pas pgvector**. Garde
  SQLite pour la vitesse, mais signale tout test qui aurait besoin de `vector`.
- Si `AGENTS.md` annonce une version différente de la réalité, **signale-le** :
  c'est `AGENTS.md` qu'il faut corriger, pas le code.
- **Environnement** : suivre `docs/ENVIRONNEMENT.md`. Ne jamais improviser un
  conteneur, un binaire ou un téléchargement d'image pour contourner un
  prérequis manquant. Si un prérequis manque, on s'arrête et on le signale.
- PostgreSQL + Redis en variables d'environnement (`.env.example` complet,
  aucune valeur secrète).
- Pint (preset laravel), PHPStan niveau 6, **Pest 5** — `bash scripts/installer-pest.sh`.
  Pest 4 est impossible : `laravel/pao` (livré par Laravel 13) exige Pest ≥ 4.6.3,
  et Pest 4 refuse phpunit > 12.5.33 alors que le projet a 12.5.45.
  Pest 5 exige phpunit ^13.4.7, d'où `--with-all-dependencies`.
- CI GitHub Actions : Pint --test, PHPStan, Pest. Une PR rouge ne passe pas.
- Structure `app/Modules/` en place avec **un seul** module créé : `Simulation`.

### Phase B — Le domaine (migrations réversibles + modèles + enums)

Le modèle de données du moteur. À implémenter dans `app/Modules/Simulation/`.
Ajoute ces tables à `docs/DATA-MODEL.md` (section nouvelle) dans la même PR.

```
scenarios           id, public_id(ulid), owner_id(nullable), slug(uk), title,
                    audience(student_teacher|career_teacher), locale(fr|en|ar),
                    context_md, learning_goal_md, visibility(private|community),
                    is_published, created_at, updated_at

scenario_personas   id, scenario_id, key(uk par scénario), display_name,
                    role_kind(parent|student|principal|colleague),
                    temperament(calm|anxious|demanding|hostile|withdrawn),
                    objective_md, hidden_constraints(jsonb), voice_hint,
                    locale, created_at

scenario_tiers      id, scenario_id, tier(unsigned int), label,
                    persona_keys(jsonb),            -- quelles personas parlent
                    resistance(1..5), interruptions(bool), time_budget_s,
                    success_criteria(jsonb),        -- critères du palier
                    sort_order(unsigned int),       -- ordre de progression conseillé
                    recommended_after(jsonb),       -- ex. {tier: 2, min_score: 70}
                                                    -- CONSEIL, jamais un verrou
                    is_baseline(bool), created_at
                    -- UNIQUE(scenario_id, tier)

-- TOUS les paliers d'un scénario sont accessibles au professeur dès le départ.
-- Il n'y a AUCUN déblocage, AUCUNE Policy de blocage, AUCUN 403.
-- `recommended_after` ne sert qu'à ordonner l'affichage et à afficher un
-- conseil (« le palier 3 se joue plus sereinement après le 2 »). Un professeur
-- est un professionnel : il choisit sa difficulté, il ne la mérite pas.
-- L'ordre conseillé est semé depuis les retours réels des professeurs du vivier
-- (voir docs/TIERS.md).

sim_sessions        id, public_id, user_id, scenario_id, tier, mode(text|voice),
                    state(briefing|running|debriefing|done|abandoned),
                    prompt_ref, prompt_version, model, provider,
                    started_at, ended_at, duration_s, turn_count,
                    cost_eur, guard_flags(jsonb), created_at

sim_turns           id, session_id, turn_index, speaker_kind(user|persona|system),
                    persona_key(nullable), text, started_at_ms, ended_at_ms,
                    latency_ms(nullable), interrupted(bool), created_at
                    -- UNIQUE(session_id, turn_index)

sim_metrics         id, session_id, metric_code, value numeric(10,4),
                    computed_at, computer_version
                    -- UNIQUE(session_id, metric_code)

sim_debriefs        id, session_id, score_confidence(unsigned 0..100),
                    strengths(jsonb), axes_progres(jsonb), phrase_modele,
                    prochaine_etape, rubric_version, raw(jsonb),
                    generated_at, edited_by_user_at, created_at
```

Règles : `public_id` exposé, jamais l'id interne. Index sur
`(scenario_id, tier)`, `(user_id, started_at desc)`,
`(session_id, turn_index)`. `down()` testé.

### Phase C — L'arbitre de tour de parole (le cœur technique)

C'est le composant qui n'existe dans aucun outil open source grand public et
qui porte la valeur du produit : **qui parle, quand, et comment l'un coupe
l'autre.**

`App\Modules\Simulation\Engine\TurnArbiter`

- **Machine à états pure PHP, déterministe, sans appel LLM.** Le LLM ne décide
  jamais qui parle ; il ne fait que *produire la réplique* du persona désigné.
  Raison : testabilité, coût, reproductibilité.
- Entrées : état de la session, dernier tour, personas du palier, règles du
  palier (résistance, interruptions), adressage explicite (« et vous, qu'en
  pensez-vous ? »).
- Règles à implémenter explicitement :
  1. Si le professeur adresse une question à un persona nommé → ce persona répond.
  2. Sinon rotation, pondérée par `temperament` (un `hostile` reprend plus vite,
     un `withdrawn` attend).
  3. `interruptions = true` au palier : un persona peut couper si le professeur
     dépasse un seuil de longueur de tour (configurable par palier).
  4. Cooldown : un persona ne parle pas deux fois de suite si un autre a quelque
     chose à dire (sauf adressage explicite).
  5. Silence : si le professeur se tait au-delà du seuil, un persona relance.
- Sortie : `NextSpeaker` (persona_key ou `system_end`), plus une raison
  (`reason_code`) journalisée. Une raison traçable = un bug explicable.
- **Tests unitaires exigeant** : un test par règle, dont les cas de conflit
  (deux personas adressés, interruption pendant un adressage).

### Phase D — Le moteur de métriques déterministes

`App\Modules\Simulation\Metrics\MetricComputer` — **calculé sur les horodatages
du transcript, JAMAIS par le LLM.** Reproductible, gratuit, comparable entre
sessions.

Métriques minimales (codes stables, versionnés via `computer_version`) :

| code | calcul |
|---|---|
| `talk_ratio_user` | durée de parole prof / durée totale de parole |
| `talk_ratio_personas` | complément |
| `turn_count_user` | nombre de tours du prof |
| `avg_turn_duration_user_ms` | moyenne |
| `questions_asked_user` | phrases interrogatives |
| `open_questions_user` | questions ouvertes (heuristique FR + lexique configurable) |
| `first_turn_is_question` | 0/1 — a-t-il écouté avant de parler de résultats |
| `filler_count_user` | lexique versionné (`config/simulation/fillers.php`) |
| `wpm_user` | mots/minute sur les tours du prof |
| `interruptions_suffered_user` | combien de fois il a été coupé |
| `longest_silence_ms` | silence maximal |
| `time_to_first_question_ms` | latence avant la 1re question |

Le lexique de mots parasites (FR : « euh », « en fait », « du coup », « voilà »…
+ entrées Darija/arabe configurables) vit dans un **fichier de config versionné**,
pas en dur dans le code. Chaque ajout de métrique = un test.

### Phase E — Le contrat de session et le bilan

- `StartSimulationAction`, `SubmitUserTurnAction`, `EndSimulationAction`
  (invokables, DTO readonly, transaction unique, events de domaine).
- Client LLM derrière l'interface `LlmClient` existante dans `AiCore`
  (crée-la si elle manque ; **un seul** fournisseur implémenté, les autres en
  `NullLlmClient`).
- Bilan : job séparé, sortie JSON conforme à un schéma versionné
  `resources/prompts/simulation/schema/debrief.json`. Champs :
  `score_confidence` (0-100), `strengths` (1-3), `axes_progres` (1-3),
  `phrase_modele`, `prochaine_etape`.
- Grille pédagogique versionnée (`rubric_version`) avec 4 axes notés
  explicitement : accueil de l'émotion, question ouverte, absence de
  surpromesse, objectif réaliste.
- Le professeur doit pouvoir **modifier `phrase_modele`** (c'est ce qu'il
  utilisera en classe).

### Phase F — Le harnais d'éval et les seeds

- `FakeLlmClient` : réponses scriptées, **aucun appel réseau en test**.
- Commande artisan `simulation:replay {scenario} {tier} {path.json}` : rejoue un
  transcript scripté et calcule métriques + bilan. C'est la base du harnais
  d'éval et du futur CI.
- Seeds : 3 scénarios réels, chacun avec **4 paliers** et les personas
  correspondantes. **La source de vérité du contenu est `docs/TIERS.md`** §6 :
  lis-la avant d'écrire une seule seed, et n'invente aucun palier.
  1. *Première rencontre avec un parent inquiet* (1 parent → 2 parents → parents
     + grand frère → parents + classe qui attend)
  2. *Un élève qui n'ose plus participer* (élève replié → élève + camarade
     moqueur → petit groupe → groupe + professeur principal)
  3. *Annoncer un mauvais résultat* (père déçu → père + élève → parents +
     direction → direction + parent qui conteste publiquement)
  Textes en français, réalistes, ton juste. **Pas de contenu inventé sur des
  personnes réelles.**

  ⚠️ **L'apprenant est le professeur.** Les élèves des scénarios 2 et 3 sont des
  **personas**, pas des apprenants. Aucune seed ne doit contenir de progression
  d'élève, de note d'élève ou de parcours d'élève : ce sont des données de la
  boucle B (`docs/TIERS.md` §5), hors périmètre de cette mission.

## 3. Interface minimale

Une page Blade + Livewire suffit — **pas de design final**, l'objectif est de
manipuler le moteur :

- choisir un scénario et un palier ;
- voir le contexte et les personas du palier ;
- écrire une réplique, recevoir la réponse du persona désigné ;
- terminer → afficher métriques + bilan ;
- éditer `phrase_modele`.

Utilise les tokens de `docs/UI-REFERENCE.md` si tu les as, sinon reste sobre.
États `loading` / `empty` / `error` obligatoires.

## 4. Ce que tu ne fais PAS dans cette mission

- ❌ Audio, STT, TTS, WebRTC, LiveKit, Reverb. **Aucun**.
- ❌ Forum, Meet, bibliothèque, banque d'épreuves, espace élève, paiement.
- ❌ Vidéo, webcam, analyse du regard.
- ❌ Application mobile.
- ❌ Refactor des docs existants au-delà de la section que je t'ai demandé
  d'ajouter dans `docs/DATA-MODEL.md`.
- ❌ Une nouvelle dépendance sans justification écrite dans la PR.

Si tu penses qu'une de ces choses est indispensable à la mission, **arrête-toi et
demande** au lieu de l'ajouter.

## 5. Critères d'acceptation (vérifiables, dans cet ordre)

1. `./vendor/bin/sail pest` vert, `./vendor/bin/sail pint --test` vert,
   `phpstan` niveau 6 sans erreur. **Aucun appel réseau** dans la suite.
2. Les migrations montent et descendent proprement (`migrate:fresh` puis
   `migrate:rollback` sur une base de test).
3. Un test par règle de l'arbitre, y compris les conflits. Aucun appel réseau
   dans la suite de tests (vérifiable : la CI passe hors ligne).
4. Ajouter un 4e palier à un scénario se fait **via les seeds uniquement**,
   sans toucher au code PHP. Démontre-le dans un test.
5. Toutes les métriques sont calculées depuis les horodatages et ont un test.
6. `simulation:replay` produit un bilan conforme au schéma JSON sur les 3
   scénarios seedés.
7. Aucun secret, aucun `dd()`, aucune chaîne UI en dur (FR + EN au minimum,
   l'AR peut arriver en todo explicite).
8. Un `README` de module (10 lignes) expliquant où brancher la voix en
   mission 02 : **quelles classes exactement** changeront (le client STT/TTS et
   la source des tours, rien d'autre).

## 6. Comment tu travailles

1. **Commence par un plan.** Liste les fichiers que tu vas créer, l'ordre, et
   les points où tu as un doute. Attends mon accord avant la Phase A → B si le
   plan dépasse 3 fichiers structurants.
2. **Une PR par phase.** Message de commit en français, impératif :
   `feat(simulation): ajoute l'arbitre de tour de parole`.
3. **Tests d'abord** sur la Phase C (l'arbitre) et la Phase D (métriques) :
   ce sont les deux endroits où une erreur silencieuse coûte le plus cher.
4. **Vérifie toi-même** avant d'annoncer que c'est fait. Lancer les tests, pas
   les supposer verts.
5. **Si une API Laravel est incertaine : `search-docs` via Laravel Boost**, ou
   la documentation officielle. N'invente jamais une signature.
   Laravel Boost n'est pas encore installé (MCP désactivé dans `.codex/config.toml`
   tant qu'il n'est pas configuré) : si l'outil n'est pas disponible, **dis-le**
   et consulte `docs/` plutôt que d'inventer.
6. **Signale les incertitudes** au lieu de choisir en silence. Les 3 doutes
   attendus sont : la forme exacte des paliers (le fondateur la précisera), la
   liste des mots parasites, et le modèle LLM à utiliser.

## 7. Sécurité — rappel non négociable

- Aucune clé, aucun token, aucun `.env` dans le dépôt. `.env.example` seulement.
- La suite de tests ne doit joindre **aucun** fournisseur payant.
- Aucune donnée personnelle réelle dans les seeds : uniquement des prénoms
  fictifs marocains courants, aucun établissement réel identifiable.
- Le contenu des prompts (`resources/prompts/**`) est versionné et porte en
  en-tête : version, auteur, modèle cible, raison du changement.

## 8. Commence

Réponds d'abord par : (a) ta lecture en 5 lignes de ce qui est demandé,
(b) le plan de fichiers, (c) les questions bloquantes s'il y en a.
Ensuite seulement, implémente la Phase A.
