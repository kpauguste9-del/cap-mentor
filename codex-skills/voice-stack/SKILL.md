---
name: voice-stack
description: Utiliser pour le choix STT/TTS, la latence vocale, le routage de langue et le protocole de test vocal.
---

# La pile vocale

## Quand m'utiliser

Choix d'un fournisseur STT/TTS, réglage de latence, routage de langue
(FR / arabe / Darija), test de reconnaissance vocale, branchement de l'audio sur
le moteur de simulation.

## La décision est prise — lire l'ADR d'abord

`docs/adr/0001-couche-vocale.md` : **pipeline en cascade**, jamais
speech-to-speech pour le cœur du produit.

La raison est structurelle, pas technique : une session S2S porte **une seule
voix**, alors que le produit exige plusieurs personas audibles distinctes dans la
même conversation, plus un arbitrage applicatif du tour de parole.

**Si quelqu'un propose Gemini Live, OpenAI Realtime ou Moshi** : la question de
contrôle est « où ce composant décide-t-il que c'est le **second parent** qui
répond, et non le premier ? ». En l'absence de réponse concrète, la décision
tient. Exception bornée : palier à interlocuteur unique, sous conditions de
l'ADR.

## L'architecture

```
Micro → WebRTC → LiveKit room
      → STT streaming → texte horodaté
      → TurnArbiter (notre code, PHP/Python) → persona désigné
      → LLM (texte) → réplique
      → TTS streaming (voix du persona) → audio retour
```

Notre code possède : qui parle, le texte de la réplique, les métriques, le
bilan. Le fournisseur possède : transcrire et prononcer. **Rien d'autre.**

## Candidats, à départager par le test (§Protocole)

### STT

| Candidat | Pour | Contre |
|---|---|---|
| `kyutai/stt-1b-en_fr` | FR natif, 500 ms, 64 flux sur une L40S, Apache-2.0, auto-hébergé | pas de Darija, pas de code-switching |
| ASR Voxtral du ministère marocain | **code-switching AR/FR/EN**, open source, souverain | qualité à mesurer, écosystème jeune |
| Deepgram Nova-3 | défaut production, rapide | optimisation anglophone, arabe par dialecte non documenté |

### TTS

| Candidat | Pour | Contre |
|---|---|---|
| `kyutai/tts-1.6b-en_fr` | ~220 ms, FR/EN, **conditionnement de voix par embeddings** (accent sans réentraînement) | à évaluer sur voix marocaine |
| ElevenLabs Flash v2.5 | qualité, voix marocaine disponible | coût, données envoyées à un tiers |

**Le conditionnement de voix est le point clé** : il permet une couleur de voix
**par persona** (le père, la mère, l'élève) sans entraîner de modèle. C'est ce
qui rend le multi-voix réaliste.

## Routage de langue

```
1. Détecter la langue du tour (FR / AR / mixte).
2. FR standard            → STT Kyutai
3. AR, Darija, ou mixte   → STT Voxtral
4. Toujours conserver le texte brut + la langue détectée dans le transcript.
```

Ne jamais supposer une langue par utilisateur : un prof peut commencer en
français et finir en darija dans la même phrase. Le routage se fait **par tour**.

## Budget de latence

| Segment | Cible |
|---|---|
| VAD fin de parole | < 150 ms |
| STT → texte final | < 300 ms |
| Arbitre + LLM premier token | < 350 ms |
| TTS premier paquet | < 250 ms |
| **Total p50** | **< 900 ms** |

Mesurer **depuis le Maroc**, pas depuis un datacenter américain. Les chiffres
vendeurs n'incluent pas le réseau ; des écarts de 2 à 4× sont documentés.

## Protocole de test — la seule inconnue qui compte

Objectif : décider entre deux STT **sur des voix réelles**, pas sur des fiches
techniques. Une journée de travail.

1. **Corpus** — 3 enseignants différents, 6 enregistrements de 3 minutes :
   - français standard, débit normal
   - français avec accent marocain marqué
   - français avec hésitations et reprises
   - darija seule
   - mixte FR/darija dans la même phrase (le cas décisif)
   - enregistrement en conditions réelles (salle, bruit de fond)
2. **Mesures** par enregistrement :
   - taux d'erreur mot (WER) global et **par catégorie**
   - faux départs du VAD et coupures de parole intempestives
   - latence perçue fin de parole → texte final
   - comportement sur les noms propres et le vocabulaire scolaire
3. **Seuils de décision** :
   - WER < 10 % sur le mixte FR/darija → la pile tient
   - 10-15 % → viable, mais prévoir une correction manuelle du transcript
   - \> 15 % → **stop**. Les métriques et le bilan seraient faux ; aucun choix
     d'architecture ne compense.
4. **Consigner** les résultats dans `docs/adr/0001-couche-vocale.md` §Suivi.

Le cas **mixte FR/darija** est celui qui décide. Un système qui n'y arrive pas
produira un transcript inutilisable pour un professeur marocain, quelle que soit
sa qualité sur le français standard.

## Pièges connus

1. **Choisir sur un benchmark en anglais.** Tous les classements sont anglophones.
2. **Tester avec sa propre voix.** Un seul locuteur, jeune, au casque, ne
   représente pas 3 enseignants en salle.
3. **Ignorer le VAD.** Le STT peut être excellent et l'expérience gâchée par un
   détecteur qui coupe les hésitations.
4. **TTS crédible mais voix unique.** Le réalisme du multi-personas vient du
   contraste entre voix, pas de la perfection d'une seule.
5. **Oublier les coûts cachés.** Par minute, l'API semble modeste ; sur 40
   sessions/jour, l'auto-hébergement change l'équation — et supprime l'envoi de
   voix vers un tiers.
6. **Croire les chiffres de latence vendeurs.** Ils excluent le réseau.

## Checklist

- [ ] ADR 0001 lue ; aucun S2S pour un palier multi-personas.
- [ ] `SttClient` et `TtsClient` derrière des interfaces, aucun SDK dans le métier.
- [ ] Routage de langue par tour, langue du tour persistée.
- [ ] Une voix TTS distincte par persona.
- [ ] Budget de latence mesuré depuis le Maroc, tracé par segment.
- [ ] Protocole de test exécuté ; WER par catégorie consigné ; décision écrite.
- [ ] Repli documenté si le STT échoue (correction manuelle du transcript).
