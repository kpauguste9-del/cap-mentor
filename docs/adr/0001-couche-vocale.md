# ADR 0001 — Couche vocale : pipeline en cascade, pas speech-to-speech

- **Date** : 2026-11-23
- **Statut** : acceptée
- **Décideur** : fondateur Cap Mentor
- **Impacte** : modules `MentorVoice` / `Simulation`, `AiCore`, infrastructure GPU

---

## Contexte

Cap Mentor entraîne des enseignants à tenir une conversation à voix haute face à
des interlocuteurs simulés. La difficulté du produit est une **échelle de
contexte** : un interlocuteur (palier 1) → deux (palier 2) → un petit groupe
(palier 3) → plusieurs fronts. La valeur du produit est dans :

1. l'**arbitrage du tour de parole** entre plusieurs personas distinctes ;
2. des **métriques déterministes** calculées sur un transcript horodaté ;
3. une **grille pédagogique** évaluée séparément.

Le marché propose deux familles d'architectures :

- **Speech-to-speech (S2S)** : un modèle audio-natif écoute et parle dans une
  seule session (Gemini Live, OpenAI Realtime, Moshi).
- **Cascade** : STT streaming → LLM texte → TTS streaming, orchestrés par notre
  code (LiveKit Agents, Pipecat).

## Décision

**Nous adoptons le pipeline en cascade.** Aucune API speech-to-speech ne porte
la logique métier.

### Pourquoi Gemini Live (ou tout S2S) est écarté pour le cœur du produit

1. **Une session S2S = une seule voix.** La voix est fixée dans la configuration
   de la session ; la changer impose de rouvrir une session, ce qui double le
   coût et détruit la continuité. Or le produit exige **plusieurs personas
   audibles distinctes dans la même conversation**. Une session S2S ne peut pas
   cela ; il faudrait N sessions audio mixées — coût ×N, écho, arbitrage
   incohérent. **Éliminatoire.**
2. **L'arbitre devient incontrôlable.** Gemini Live permet bien de désactiver la
   détection d'activité vocale et d'envoyer `ActivityStart` / `ActivityEnd`
   manuellement, mais cela ne contrôle que **quand l'utilisateur parle**, pas
   **quel persona répond**. L'arbitre de tour de parole — composant central et
   différenciant — n'a aucun point d'insertion.
3. **Les métriques reposeraient sur une transcription non garantie.** Les mesures
   (ratio parole/écoute, mots parasites, première question) exigent un transcript
   avec horodatages fiables. En S2S, la transcription est un sous-produit : des
   retours terrain 2026 signalent qu'elle n'est pas exploitable en direct, et les
   horodatages par mot ne sont pas supportés sur l'endpoint live.
4. **Pas de sorties structurées.** L'API Live ne supporte ni *structured
   outputs*, ni cache, ni *file search*. Notre bilan doit être un JSON conforme à
   un schéma versionné et validé serveur.
5. **Verrou fournisseur sur l'étape la plus stratégique.** Le cerveau
   pédagogique doit rester chez nous, testable hors ligne.

### Pourquoi le cascade n'est pas un compromis de retardataire

Avec `kyutai/stt-1b-en_fr` (500 ms, bilingue FR/EN, Apache-2.0) et
`kyutai/tts-1.6b-en_fr` (~220 ms, FR/EN, conditionnement de voix par
embeddings), une cascade bien réglée tient le budget de latence tout en
conservant le contrôle total. La cascade n'est pas un pis-aller : c'est le seul
choix compatible avec plusieurs voix contrôlées.

## Conséquences

### Ce que nous faisons

- **Orchestration** : LiveKit Agents (Apache-2.0), VAD et détection de fin de
  tour locales.
- **STT** : `kyutai/stt-1b-en_fr` pour le français ; ASR Voxtral du ministère
  marocain (open source, code-switching AR/FR/EN) pour l'arabe et la Darija.
  Routage par langue détectée.
- **TTS** : `kyutai/tts-1.6b-en_fr` avec conditionnement sur voix marocaine de
  référence — une couleur de voix **par persona**. **Fournisseur de référence
  modifié par l'ADR 0002** : Azure Speech (`ar-MA`) en production, Kyutai
  conservé comme option auto-hébergée à l'échelle.
- **LLM** : API hébergée, modèle rapide pour le tour, modèle fort pour le bilan
  (job séparé, hors session).
- **Tout l'arbitrage, les paliers, les métriques et la grille** : dans notre
  code, indépendant de tout fournisseur, testable sans réseau.

### Ce que nous payons

- Plus de code d'orchestration à écrire qu'avec une API S2S clé en main.
- Une infrastructure GPU pour STT/TTS auto-hébergés au-delà du pilote.
- Un travail de réglage du VAD et du routage de langue.

### Ce que nous refusons explicitement

- Vapi / Retell en production (locataire de l'orchestration).
- Fine-tuning de Moshi (full-duplex contraire au besoin, anglais-centré, 24 Go
  de VRAM, corpus annoté inexistant).
- WebRTC maison.
- Dépendance directe à un SDK vocal dans le code métier.

### Exception documentée : palier 1 uniquement

Gemini Live **reste autorisé** pour un palier à **interlocuteur unique**, à
titre d'option de confort, **si et seulement si** :

1. `LlmClient` et la source des tours restent derrière les mêmes interfaces ;
2. aucune métrique ni logique de palier n'est déléguée au modèle ;
3. le transcript horodaté est produit par notre STT, jamais par le modèle ;
4. une ADR complémentaire documente le coût mesuré et la latence mesurée
   **depuis le Maroc**, pas depuis les États-Unis.

Sans ces quatre conditions, la réponse est non.

## Faits techniques de référence (vérifiés novembre 2026)

| Fait | Source |
|---|---|
| Gemini 3.8 Live : 97 langues dont l'arabe, bascule automatique en cours de conversation ; 0,005 $/min entrée audio, 0,018 $/min sortie | annonce Google, sept. 2026 |
| VAD désactivable, `ActivityStart`/`ActivityEnd` manuels possibles | doc Google Live API best practices |
| Session audio 15 min, WebSocket ~10 min, jeton de reprise valable 2 h | guides production oct. 2026 |
| Non supporté : structured outputs, cache, code execution, file search, batch | page modèle 3.8 Live |
| Latence réelle rapportée : ~922 ms depuis l'Asie, ~2 s en UE | retours développeurs, avr. 2026 |
| Kyutai STT 1B EN/FR : 500 ms, 64 connexions sur une L40S | kyutai.org/stt |
| Kyutai TTS 1.6B EN/FR : ~220 ms, conditionnement de voix | carte modèle HuggingFace |

## Suivi

> **Complété par l'ADR 0002** (2026-11-23) : le choix des fournisseurs STT/TTS
> est désormais fixé là-bas (Azure Speech d'abord, ElevenLabs Scribe en plan B),
> ainsi que la stratégie de voix, la contrainte de concurrence du palier gratuit
> et le mode d'arbitrage entre l'agent et Laravel. Cet ADR reste la référence
> pour **l'architecture** (cascade), pas pour les fournisseurs.

- **Métrique de décision** : WER et latence mesurés sur 3 enseignants réels
  (protocole de test STT). Si le WER dépasse 15 %, la cascade est reconsidérée
  en profondeur — pas remplacée par du S2S.
- **Date de réexamen** : après la mission 02 (branchement de la voix).
- **À rouvrir si** : un fournisseur S2S propose plusieurs voix distinctes
  contrôlables **et** des horodatages par mot exploitables **et** un point
  d'insertion d'arbitrage.
