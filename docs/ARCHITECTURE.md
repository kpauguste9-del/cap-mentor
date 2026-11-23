# Architecture — Cap Mentor

> Document de référence. Toute décision structurante doit être cohérente avec ce
> fichier, ou faire l'objet d'une ADR qui le met à jour.
> Stack et conventions : voir `AGENTS.md`. IA : `docs/AI-PLAYBOOK.md`.

---

## 1. Vue d'ensemble

```
                        ┌──────────────────────────────────────────┐
 Navigateur (prof/élève)│  Blade + Livewire 3 + Alpine             │
                        │  île Vue/React : /meet/{room}            │
                        │  île Vue/React : /mentor/voice           │
                        └───────────────┬──────────────────────────┘
                                        │ HTTPS / WSS
                    ┌───────────────────▼───────────────────────┐
                    │              Laravel 13 (monolithe        │
                    │              modulaire, PHP 8.4)          │
                    │  ┌─────────┐ ┌──────────┐ ┌────────────┐  │
                    │  │ Web/API │ │ Livewire │ │ Broadcasting│ │
                    │  └────┬────┘ └────┬─────┘ └─────┬──────┘  │
                    │       └───────────┴─────────────┘         │
                    │              app/Modules/*                │
                    └───┬─────────┬──────────┬──────────┬───────┘
                        │         │          │          │
              ┌─────────▼──┐ ┌────▼─────┐ ┌──▼───────┐ ┌▼─────────────┐
              │ PostgreSQL │ │  Redis   │ │  Reverb  │ │ LiveKit SFU  │
              │ +pgvector  │ │ Horizon  │ │ (WS app) │ │ (A/V rooms)  │
              └────────────┘ │ cache/QS │ └──────────┘ └──────┬───────┘
                             └──────────┘                     │
                                                   ┌──────────▼─────────┐
                                                   │ Egress → S3/R2     │
                                                   │ (enregistrements)  │
                                                   └────────────────────┘

   Services externes IA (derrière AiCore, jamais appelés depuis le front) :
   LLM texte · LLM Realtime voix · STT batch · TTS · embeddings
```

**Trois tuyaux temps réel, ne pas les mélanger :**

| Besoin | Techno | Pourquoi |
|---|---|---|
| Présence, « X est en ligne », nouveau post, notification, progression d'un job | **Reverb** (Pusher protocol) | léger, scale horizontal, un seul protocole WS côté front |
| Audio/vidéo de groupe, partage d'écran, enregistrement | **LiveKit SFU** | routage serveur, qualité adaptative, egress natif, mobile |
| Transcription live d'une room ou d'un entretien | **LiveKit Agents** (ou flux audio serveur → STT streaming) | latence, barge-in, un seul pipeline audio |

Règle : **jamais de WebRTC maison**, jamais de signalisation bricolée via Reverb.
Reverb ne transporte pas de média.

---

## 2. Découpage des modules

| Module | Responsabilité | Points d'entrée |
|---|---|---|
| `Identity` | comptes, rôles (`teacher`, `validator`, `student`, `parent`, `admin`), profil enseignant, consentements, statut de vérification | Livewire, middleware |
| `Learning` | parcours, modules, leçons, quiz, progression, certificats | Livewire |
| `MentorVoice` | scénarios d'entretien, sessions vocales, transcripts, bilans, réglages de difficulté | île JS + API token |
| `Classroom` | classes, élèves, établissements, matières, affectations | Livewire |
| `Library` | ressources (fiches, méthodes, épreuves), tags, favoris, partages | Livewire + recherche |
| `Community` | forum (catégories par région/discipline), threads, posts, réactions, signalements, modération | Livewire + Reverb |
| `Meet` | rooms, participants, créneaux de mentorat, enregistrements, comptes rendus | île JS + LiveKit |
| `ExamBank` | ingestion PDF/scan, OCR, segmentation, taxonomie, items, sources, validation | Horizon jobs |
| `Adaptive` | modèle de maîtrise, diagnostic, génération et séquencement des séries | jobs + API |
| `Billing` | abonnements, entitlements, quotas IA | webhooks |
| `AiCore` | clients LLM/STT/TTS, registre de prompts, guards, traces, coûts, évals | services |

**Règle de dépendance** : `AiCore` ne dépend d'aucun module métier. Les modules
métier dépendent d'`AiCore` via des interfaces. Un module n'importe jamais les
classes internes d'un autre : il passe par un contrat publié
(`app/Modules/{X}/Contracts`).

---

## 3. Le temps réel en détail (meet / forum / appel vidéo)

### 3.1 Rooms LiveKit (Meet)

**Modèle** : `rooms` (id, name, topic, kind[`peer_meet`|`office_hour`|`study_group`|`webinar`],
host_id, scheduled_at, started_at, ended_at, max_participants, recording_policy,
region).

**Cycle de vie**

1. `ScheduleRoomAction` crée la room logique + le créneau (pas encore LiveKit).
2. Au premier join : `EnsureLiveKitRoomJob` crée la room côté LiveKit
   (`roomCreate` idempotent, `emptyTimeout`, `maxParticipants`).
3. `IssueRoomTokenAction` génère un JWT LiveKit **côté serveur uniquement**
   (identité = `user:{id}:{pseudo}`, grants : `roomJoin`, `canPublish`,
   `canSubscribe`, `canPublishData`, `roomAdmin` pour le host).
   **Le token ne sort jamais du serveur autrement que par une réponse
   authentifiée de 60 s de validité.**
4. `ParticipantJoined` / `ParticipantLeft` → webhook LiveKit → `Meet` met à jour
   la présence et publie sur Reverb (`room.{id}.presence`).
5. Fin : `room_finished` webhook → calcul de durée, facturation, cleanup.

**Enregistrement** — `EgressService` : `RoomCompositeEgress` (grille) ou
`TrackCompositeEgress` (audio seul, moins cher, souvent suffisant pour un
compte rendu). Sortie vers S3/R2, jamais sur le disque applicatif.
Consentement obligatoire avant `StartEgress` (cf. AGENTS.md §6).

**Qualité** — modes LiveKit (`audio`, `video`, `screen_share`) ; `dynacast`
activé pour ne publier que les pistes regardées dans une grille de 6+ ;
simulcast + `adaptiveStream` sur le client. Un meet de 8 profs sur réseau
marocain 4G doit rester à 1 flux audio + 1 flux vidéo actif.

**Reconnexion** — `Room.reconnect()` avec backoff exponentiel, `RoomReconnecting`
affiche un état explicite, jamais un écran figé. Test sur réseau dégradé
(DevTools throttling = Regular 3G) obligatoire avant merge.

**Compte rendu automatique** — option produit forte : à la fin d'un meet,
`SummarizeMeetingJob` prend la transcription (LiveKit Agents → texte) et produit
un résumé structuré (décisions, conseils donnés, actions) **validé par un
participant** avant publication dans le thread de la communauté. C'est le pont
entre « meet » et « forum » : un appel devient une ressource durable.

### 3.2 Forum (Community)

- Catégories : `discipline × level × region` + une catégorie « Nouveaux profs ».
- Threads et posts en PostgreSQL (`tsvector` généré + index GIN). Pas
  d'Elasticsearch au démarrage.
- Diffusion Reverb sur `community.category.{id}` : nouveau thread, nouveau post,
  réaction. Payload minimal (id + auteur + extrait), le client refetch s'il le
  faut — ne pas diffuser de contenu riche.
- **Modération** : `ModerationAgent` propose un score de risque + une raison sur
  chaque post. Au-delà du seuil → file de relecture humaine. Jamais de
  suppression automatique silencieuse : soit `visible`, soit
  `pending_review`, avec notification à l'auteur.
- Réputation : badges (premier conseil, mentor du mois, ressource validée).
  Calculée par job nocturne, pas à chaque requête.

### 3.3 Agent vocal (MentorVoice)

Pipeline recommandé (le plus fiable pour FR/EN/AR-Darija) :

```
Micro navigateur → WebRTC → LiveKit Room (agent participant)
   → Agent Python (LiveKit Agents) : VAD → STT streaming → LLM → TTS streaming
   → pistes audio retour + events de transcription (data channel)
   → navigateur : affichage du transcript, barge-in, bouton pause/fin
   → Laravel : persistance du transcript + génération du bilan (job)
```

**Cette architecture est décidée, pas préférée : voir `docs/adr/0001-couche-vocale.md`.**
Une API speech-to-speech (Realtime, Gemini Live, Moshi) ne peut pas porter le
cœur du produit : une session S2S = une seule voix, alors que les paliers
exigent plusieurs personas audibles distinctes dans la même conversation, plus
un arbitrage applicatif du tour de parole. Exception bornée : palier à
interlocuteur unique, sous conditions strictes (cf. ADR).

**Ce que Laravel possède, pas le front** : le scénario, la difficulté, le budget
de tours, le system prompt, la décision de fin, la persistance, le bilan.

**Latence** : voir budget AGENTS.md §7. Instruments : temps de fin de VAD,
premier token LLM, premier paquet TTS, émis en trace à chaque session.

---

## 4. L'agent de la banque d'épreuves + séries adaptatives

C'est le cœur différenciant. Il se décompose en **quatre étages séparés**, à
implémenter dans cet ordre. Ne jamais fusionner l'ingestion et la génération.

### Étage A — Ingestion (`ExamBank`)

```
PDF/scan uploadé (privé)
 → ValidateUploadJob (magic bytes, taille, doublons par hash)
 → ExtractTextJob (pdftotext / OCR si image ; PDF natif d'abord)
 → SegmentExamJob (détection des exercices, points, barème, durée)
 → NormalizeMathJob (LaTeX canonique ; stocker le LaTeX, rendre en KaTeX)
 → TagTaxonomyJob (level, stream, discipline, chapter, competency, exam_kind, session_year)
 → CreateItemsJob (items atomiques : énoncé, questions, corrigé si présent, source)
 → status = pending  →  file de validation humaine
```

Points durs, à traiter explicitement :

- **OCR arabe/français** : les scans marocains mélangent les deux, souvent en
  incliné/photocopiés. Prévoir une passe de détection de langue par bloc et un
  score de confiance par page. En dessous du seuil → relecture humaine
  obligatoire, jamais d'ingestion silencieuse.
- **Mathématiques** : ne jamais stocker une formule comme une image seule. LaTeX
  canonique en base, rendu KaTeX côté client, `alt` accessible.
- **Source de vérité** : chaque item porte `source_document_id`, `page`,
  `session_year`, `region`, `exam_kind`. Un item sans source est un item refusé.
- **Copyright** : la banque est consultée et citée pour l'entraînement interne,
  pas republiée en clair. Voir politique dans `docs/AI-PLAYBOOK.md §8`.

### Étage B — Index (`AiCore` + `pgvector`)

Deux représentations par item, dans la même table :

1. `tsvector` (full-text, FR + AR avec configuration dédiée) → recherche lexicale.
2. `embedding vector(1024|1536)` + index HNSW → recherche sémantique.

Retrieval = **hybride** (RRF ou pondération) + filtres durs
(`level`, `discipline`, `chapter`, `difficulty`) appliqués **avant** le calcul
de similarité. Un retrieval sans filtre dur renvoie des exercices de 2BAC à un
élève de 1AC : c'est le bug n°1 de ce genre de système.

### Étage C — Modèle de maîtrise (`Adaptive`)

Par élève × compétence : `mastery ∈ [0,1]`, `confidence`, `last_seen`,
`attempts`, `streak`. Mise à jour **uniquement** lors d'une correction (pas
d'un simple affichage). Algorithme simple et explicable au démarrage (type
Elo/BKT simplifié), pas de réseau de neurones. Une recommandation doit pouvoir
être expliquée par une phrase : « on retravaille *équations* parce que 2 échecs
sur 3 essais cette semaine ».

### Étage D — Génération de série (`Adaptive` + `AiCore`)

```
Input  : élève (pseudo), objectif du prof, contraintes (durée, nb d'items, chapitres)
Step 1 : diagnostics = compétences cibles (plus faibles + prérequis manquants)
Step 2 : retrieval hybride filtré par niveau → 12–20 items candidats
Step 3 : LLM génère UNIQUEMENT des variantes/adaptations à partir des items
         retrieved (few-shot ancré), jamais ex nihilo
Step 4 : validation de schéma + vérification mathématique (sympy ou re-calcul)
Step 5 : status = pending → validation enseignant → assignation à l'élève
Step 6 : feedback loop : les attempts alimentent le mastery (Étage C)
```

**Anti-hallucination** : chaque item généré conserve `derived_from_item_id`.
Si le LLM n'a pas de source, il doit produire un refus explicite, pas un
exercice inventé. Le prompt impose le schéma, le serveur vérifie que
`derived_from_item_id` existe et appartient au bon chapitre.

---

## 5. Front-end : ce qui doit être soigné

- **Composants Blade/Livewire** nommés d'après le métier
  (`<x-course-progress>`, `<x-forum.thread-card>`, `<x-room.lobby>`), pas
  d'atomes génériques vides.
- **Design tokens** extraits de la maquette dans `resources/css/tokens.css`
  (couleurs, rayons, ombres, échelles typographiques). Aucune valeur en dur
  dans un composant.
- **États explicites** pour tout ce qui est asynchrone : `loading`, `empty`,
  `error`, `offline`, `reconnecting`. La maquette montre des états « pleins » ;
  les états vides et d'erreur sont la moitié du travail d'UX.
- **Optimistic UI** sur les réactions et les réponses de forum, avec rollback
  visible en cas d'échec.
- **Accessibilité** : transcription en `aria-live="polite"`, sous-titres,
  alternative clavier à chaque action de la salle d'appel, contraste AA sur le
  crème/terracotta (le terracotta sur crème passe rarement AA en petit corps :
  tester, assombrir si besoin).
- **RTL** : un seul jeu de composants, propriétés logiques.

---

## 6. Chemins critiques à instrumenter dès le premier jour

1. `POST /meet/{room}/token` → latence, taux d'échec.
2. `room_join` → temps jusqu'à première frame audio reçue.
3. `voice.session.*` → tours, latence par tour, coût par session.
4. `exam.ingest.*` → temps par page, taux d'items rejetés, confiance OCR.
5. `adaptive.series.generate` → items générés / validés / rejetés, coût.
6. `forum.post.create` → p95, taux de modération automatique.

Tout ce qui n'est pas mesuré ne peut pas être amélioré.
