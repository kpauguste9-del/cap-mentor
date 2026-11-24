# Résultat du test STT — 2026-11-24

> **Décision prise : voir `docs/adr/0003-professeur-parle-francais.md`.**
> Le professeur parle français exclusivement. Le darija reste dans la bouche
> des **personas** (TTS), jamais dans celle du professeur. Ce document est
> conservé comme trace du raisonnement et des données qui ont mené à l'ADR 0003.

## Verdict : ÉCHEC d'Azure `ar-MA` sur le mixte français/darija

Test réel, Speech Studio, ressource `cap-util` (France Centre, F0), langue
`ar-MA`, liste d'expressions métier active.

Phrase testée :
> « Voilà, votre fils il a 9 de moyenne ce trimestre, et franchement خصني نهدر
> معاكم على الطريقة اللي كيخدم بها. »

Transcription obtenue :
> « Falla fort. Fish. And of the moyenne »

- Darija : **totalement perdue**.
- Français : perdu, sauf « moyenne » — et uniquement parce qu'il était dans la
  liste d'expressions.
- Verdict : **WER très supérieur à 15 %** → au-delà du seuil de stop.

## La cause technique, et elle est documentée

Les notes de version Azure Speech (avril 2024) indiquent que les locales
arabes — dont `ar-MA` — ont reçu un support **bilingue pour l'ANGLAIS** :

> « Arabic locales (ar-AE, ..., ar-MA, ...) are now equipped with bilingual
> support for **English** »

**`ar-MA` est bilingue arabe + anglais, pas arabe + français.** Un professeur
marocain qui mélange français et darija n'entre dans aucune des deux cases.
Ce n'est pas un défaut de réglage : c'est le périmètre du modèle.

Corollaire : `ar-MA` reste **valable pour le TTS** (Mouna et Jamal sont de vraies
voix marocaines, testées et acceptées), et **invalable pour le STT**.

## Ce qui existe réellement pour le darija

Recherche effectuée le 2026-11-24. Le darija est un domaine où le Maroc a produit
ses propres modèles :

| Piste | Nature | WER annoncé | Licence | Temps réel ? |
|---|---|---|---|---|
| **MDVC** (corpus 1 000 h, Wav2Vec2) | modèle fine-tuné | **9 %** | CC-BY-4.0 | batch |
| **Atlasia `moulsot.v0.3`** (Qwen3-ASR-1.7B, 80 h transcrites) | modèle marocain | non communiqué | open | batch |
| `anaszil/whisper-large-v3-turbo-darija` (LoRA) | modèle fine-tuné | 24,9 % | MIT | batch |
| `speechbrain/asr-wav2vec2-dvoice-darija` (DVoice, CNRST Rabat) | modèle marocain | n. c. | open | batch |
| **ElevenLabs Scribe v2** | API | 13,2 % sur code-switching ar-EN | commercial | oui |
| **Gemini 2.5 Pro** (selon Atlasia) | API | « meilleure précision darija du benchmark » | commercial | batch |

Deux constats importants :

1. **Aucun modèle darija n'est « temps réel + français + darija ».** Les modèles
   darija sont monolingues darija ; les API temps réel sont bilingues avec
   l'anglais.
2. **Le mélange français/darija en temps réel n'est résolu par personne.**
   C'est le problème le plus dur du projet, pas un choix d'API.

## Conséquence pour l'architecture

`SttProvider` (ADR 0002) reste la bonne abstraction : elle permet de changer de
moteur sans toucher au métier. Trois stratégies restent ouvertes, à départager
par test :

- **A. API code-switching** (Scribe v2, Gemini) sur des phrases mixtes.
- **B. Routage par langue** : modèle darija pour les segments darija, modèle
  français pour les segments français. Suppose une détection fiable du
  changement — non démontrée.
- **C. Repli produit : voix en sortie, texte en entrée.** Les personas parlent
  (TTS validé), le professeur **écrit**. Aucun risque STT. Coût : on perd les
  métriques de diction (débit, hésitations) mais on garde tout le pédagogique.

**Option C n'est pas un aveu de faiblesse** : c'est le seul chemin qui permet de
livrer un produit pédagogiquement complet sans dépendre d'un composant non
résolu. La voix du professeur peut être ajoutée en mission 03 quand un moteur
aura passé le test.

## Prochains tests, dans l'ordre

1. **Google AI Studio** (gratuit, sans carte) : les 5 phrases du protocole sur
   Gemini. Gratuit, immédiat, et Atlasia le place en tête sur le darija.
2. **ElevenLabs Scribe v2** : palier gratuit, meilleur du marché sur le
   code-switching mesuré.
3. Seulement si 1 et 2 échouent : évaluer un modèle darija auto-hébergé (MDVC)
   avec routage, ou **contacter Atlasia** (équipe marocaine, corpus MoulSot) —
   un partenariat vaut mieux qu'un contournement.

## Ce qui est acquis

- **TTS : Azure `ar-MA` validé.** Mouna et Jamal sont de vraies voix marocaines.
- **STT : Azure `ar-MA` écarté** pour le mixte français/darija.
- Le reste de la pile (cascade, arbitre, paliers, métriques) n'est pas affecté.
