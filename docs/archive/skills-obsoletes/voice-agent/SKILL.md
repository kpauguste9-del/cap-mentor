---
name: voice-agent
description: Utiliser quand la tâche touche l'agent vocal Mentor, une session d'entretien, la transcription en direct, le barge-in, la latence audio, le STT/TTS, ou le bilan d'entretien.
---

# Agent vocal d'entraînement (Mentor)

> **Révisé le 2026-11-23.** Deux corrections de fond :
> 1. La **difficulté n'est pas un paramètre de cette skill** : elle vit dans
>    `simulation-tiers` (nombre d'interlocuteurs simultanés, en données).
> 2. L'**apprenant est le professeur**, jamais l'élève. Les élèves n'existent ici
>    que comme personas. Voir `AGENTS.md`, §« Deux boucles ».

## Quand m'utiliser

Session vocale, pipeline audio, transcription live, barge-in, latence, bilan.
Pour une room entre humains → `realtime-livekit`. Pour l'arbitrage du tour de
parole entre plusieurs personas → `turn-arbiter`. Pour les paliers →
`simulation-tiers`. Pour la persistance et le replay → `simulation-engine`.

## Le modèle mental

```
Micro → WebRTC → LiveKit room → Agent (VAD → STT → LLM → TTS) → audio retour
                                         ↓
                             events de transcription (data)
                                         ↓
                          Laravel : persistance + bilan (job)
```

**Laravel possède la session ; l'agent possède le tour de parole.**
Ce que Laravel décide : scénario, palier, budget de tours, system prompt,
critères de fin, persistance, bilan. Ce que l'agent fait : écouter, répondre,
se taire au bon moment. **Qui parle** est décidé par l'arbitre, pas par le LLM
(cf. `turn-arbiter`).

**Architecture imposée : cascade (STT → LLM → TTS), pas speech-to-speech.**
Décision consignée dans `docs/adr/0001-couche-vocale.md`. Une session S2S ne
porte qu'une seule voix, or un palier à plusieurs interlocuteurs exige plusieurs
personas distinctes dans la même conversation. Ne pas rouvrir ce débat sans
élément nouveau.

## Procédure

### 1. Modèle de session

Voir `docs/DATA-MODEL.md §4`. États : `intro → roleplay → debrief → done`.
Une session qui sort de `roleplay` sans passer par `debrief` est un bug : le
bilan est le livrable pédagogique, pas un bonus.

### 2. Pipeline (LiveKit Agents, Python)

```
vad      : Silero (agressif en milieu bruyant, doux sinon)
stt      : streaming, FR + EN, détection de langue par tour
llm      : modèle rapide pour le tour, modèle fort pour le bilan (hors session)
tts      : streaming, voix FR/EN, phrases de remplissage pré-enregistrées
turn     : interruption activée (barge-in), silence max 8 s → relance
```

### 3. System prompt — la persona, pas les règles du produit

Le prompt de `simulated_parent` décrit **qui parle** : un parent inquiet, avec
son niveau de langue, son degré de résistance, ce qu'il ne sait pas dire, ce qui
le fait se fermer. Les règles de sécurité et de budget ne sont **pas** dans ce
prompt : elles sont dans les garde-fous serveur.

**Un prompt par persona, jamais un prompt pour le groupe.** Dans un palier à
plusieurs interlocuteurs, chaque persona a son propre `system_prompt` et son
propre historique. Un seul appel LLM par tour, pour une seule persona : c'est
l'arbitre qui a désigné qui parle (`turn-arbiter`), le prompt ne doit pas
contenir « vous jouez le père et la mère ».

### 4. Latence — le budget est une exigence produit

| Segment | Cible |
|---|---|
| VAD fin de parole | < 150 ms |
| STT partiel → final | < 250 ms |
| LLM premier token | < 350 ms |
| TTS premier paquet audio | < 250 ms |
| **Total p50** | **< 900 ms** |

Leviers : streaming partout, modèle rapide pour le tour, contexte résumé,
phrases de remplissage courtes (pré-enregistrées, jamais générées), cache des
relances fixes, VAD réglé avec de vrais locuteurs marocains.

**Ne jamais** masquer une latence élevée par un spinner : si la réponse dépasse
1,5 s, une phrase d'attente doit être audible, sinon l'utilisateur parle
par-dessus et le barge-in casse le tour.

### 5. Barge-in

Un utilisateur qui interrompt doit être écouté immédiatement.

- Couper la sortie TTS au premier événement VAD de parole utilisateur.
- Le tour LLM en cours est annulé (pas seulement masqué).
- L'historique contient ce qui a **réellement été entendu**, pas ce qui avait été
  généré — sinon le modèle croit avoir dit une phrase jamais écoutée.
- Tester avec des interruptions à 0,3 s, 1 s et en milieu de phrase.

### 6. Transcription live

- Affichage en `aria-live="polite"`, avec un délai visuel court mais un texte
  qui ne « saute » pas (regrouper les corrections partielles).
- Mention « Transcription automatique » visible, et une note que des erreurs
  sont possibles (honnêteté + valeur juridique).
- Persistance : le transcript complet va en base ; pour un mineur, version
  tronquée/agrégée (voir `privacy-minors`).

### 7. Fin de session et bilan

Déclencheurs : tours épuisés, durée max, critères de scénario atteints, clic
utilisateur. Le bilan est un **job séparé** (modèle fort, hors session) qui
produit un JSON conforme à `resources/prompts/mentor/schema/bilan.json` :
score, points forts, axes, phrase modèle, prochaine étape. Le professeur peut
relire et modifier sa phrase modèle : c'est ce qu'il utilisera vraiment en
classe.

### 8. Budgets et coûts

- Plafond de coût par session vérifié **avant** l'appel, côté serveur.
- Cible < 0,15 € pour 8 minutes de voix, < 0,02 € par bilan.
- Compteur de tours dur, non contournable par le LLM.
- Kill switch par agent (`agent_flags`) : couper Mentor sans déploiement.

## Pièges connus

1. **VAD aux réglages par défaut.** Il coupe les hésitations et les accents non
   natifs. Un enseignant qui réfléchit 1,2 s se fait interrompre : la session
   devient inutilisable. Régler, tester avec de vraies personnes.
2. **Barge-in cosmétique.** Si seul le son est coupé et que le tour continue, le
   modèle répond à une question déjà remplacée. Annuler réellement.
3. **Historique complet à chaque tour.** Coût et latence explosent après 6 tours.
   Résumer.
4. **Voix TTS trop rapide / trop neutre.** Choisir et tester avec des
   enseignants ; la crédibilité du jeu de rôle en dépend.
5. **Pas de mode « je ne peux pas répondre ».** L'agent doit savoir sortir du
   rôle pour une question de sécurité ou hors périmètre.
6. **Tester uniquement au casque, dans le silence.** Tester au haut-parleur, dans
   une salle, avec écho — condition réelle.
7. **Oublier que l'utilisateur peut être en 4G instable.** Audio d'abord,
   dégradation visible, jamais de session muette sans message.
8. **Bilan généré dans la même session.** Il rallonge l'appel et coûte cher.
   Job séparé, notification quand prêt.

## Checklist avant de rendre

- [ ] TTL token ≤ 60 s, refresh authentifié, aucune fuite de token.
- [ ] Latence mesurée par segment et tracée ; p50 < 900 ms vérifié.
- [ ] Barge-in réel (annulation du tour, historique corrigé).
- [ ] Plafond de coût et de tours appliqués côté serveur.
- [ ] Transcript persisté selon la règle de rétention ; mineur protégé.
- [ ] Bilan : schéma conforme, job séparé, éditable par le professeur.
- [ ] Évals `mentor.yaml` passées (pertinence ≥ 4,0, difficulté ≥ 95 %).
- [ ] Test avec réseau dégradé et haut-parleur documenté dans la PR.
