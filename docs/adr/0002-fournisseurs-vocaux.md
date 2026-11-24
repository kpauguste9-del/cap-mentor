# ADR 0002 — Fournisseurs vocaux : Azure Speech d'abord, par fournisseur interchangeable

- **Date** : 2026-11-23
- **Statut** : acceptée
- **Décideur** : fondateur Cap Mentor
- **Complète** : ADR 0001 (qui fixe la cascade, pas les fournisseurs)
- **Impacte** : `MentorVoice`, `AiCore`, la facture, la conformité loi 09-08

---

## Contexte

ADR 0001 a décidé **l'architecture** (cascade STT → LLM → TTS) sans figer les
fournisseurs. Il faut maintenant choisir, sous trois contraintes :

1. **Le marocain.** Le produit s'adresse à des enseignants francophones de
   Casablanca qui parlent darija. Un TTS en arabe standard est inutilisable.
2. **Le coût.** Budget posé : **< 0,15 € par session** (≈ 5 min).
3. **Le démarrage.** Phase de conception : il faut pouvoir tout valider
   **gratuitement**, sans engagement.

Le mode multi-voix d'ElevenLabs (« Text to Dialogue ») a été évalué et **écarté** :
il restitue un script statique, sans interruption ni chevauchement possible.
Il ne peut donc pas porter les paliers 2 à 4 (cf. `docs/TIERS.md`), qui reposent
précisément sur des gens qui se coupent la parole.

## Décision

**Azure AI Speech comme fournisseur STT et TTS de référence**, derrière une
interface abstraite qui permet de changer de fournisseur sans réécrire.

### Pourquoi Azure

- **Seul grand fournisseur avec une locale marocaine** : `ar-MA`, deux voix
  (`Mouna`, `Jamal`). Google Cloud n'a que `ar-XA` (arabe standard) ; Amazon
  Polly n'a aucune voix marocaine ; Cartesia n'a qu'un `ar` générique.
- **Une API pour le STT et le TTS** : un seul SDK, une seule facture, un seul
  point de conformité.
- **Palier gratuit permanent (F0)** : 500 000 caractères TTS + 5 h de STT par
  mois, sans expiration. Soit environ **166 sessions gratuites** par mois.
- **Custom Speech disponible sur `ar-MA`** : on peut entraîner un modèle sur
  nos propres enregistrements de professeurs marocains. Aucun concurrent ne
  l'offre sur cette locale — c'est la réponse structurelle au problème du
  darija, que les benchmarks publics ne résolvent pas (Whisper : ~54 % de WER
  sur le darija).
- **Région `Maroc Central` disponible** : les enregistrements peuvent rester
  au Maroc, ce qui simplifie la conformité loi 09-08 / CNDP.

## La contrainte majeure du palier gratuit — à connaître avant de coder

**F0 autorise UNE seule requête STT simultanée, non ajustable.**
Le TTS est limité à **20 transactions par 60 secondes** (S0 : 30/s ajustable à
1 000/s).

Conséquences concrètes :

- **Le palier gratuit suffit pour la Mission 02**, où une seule voix parle à la
  fois : une requête STT à la fois est exactement le besoin.
- **F0 ne suffit PAS pour tester la concurrence** (plusieurs sessions
  simultanées, tests de charge). Il faudra passer en S0 à ce moment-là.
- **`audio_duration_s` doit être persisté.** En cas de réponse 429, on sait
  exactement combien d'audio a déjà été facturé (ou retenu du quota) sans être
  utilisé. C'est ce qui permettra de **rediffuser un tour gratuitement sans
  re-facturer le professeur** lors du passage en payant.

## Abstraction imposée

Aucun appel direct à Azure depuis le code métier. Deux interfaces :

```php
interface TtsProvider {
    public function synthesize(SpeechRequest $r): AudioChunk;
}

interface SttProvider {
    public function stream(StreamHandle $h): TranscriptStream;
}

final class SpeechRequest {
    public string  $text;
    public string  $voiceId;     // ex. "ar-MA-JamalNeural"
    public ?string $style;       // ex. "serious"
    public ?string $role;        // ex. "OlderAdultMale"
    public ?int    $ratePct;     // ex. -10
    public ?int    $pitchPct;    // ex. -5
    public string  $personaKey;  // pour l'audit
}
```

`SpeechRequest` ne contient **aucun champ propre à Azure**. Le SSML est construit
dans l'implémentation `AzureTtsProvider`, jamais dans le code métier.

Le coût est **estimé avant l'appel** (`estimateCost(SpeechRequest)`) et
**journalisé après**. Un test vérifie qu'aucune session ne dépasse le budget.

## Stratégie des voix (6 voix, 1 seule clé)

Les voix sont un catalogue global : **une clé ne limite pas le nombre de voix**.
Deux clés n'apportent que du quota, jamais une voix de plus.

Le Maghreb partage un accent proche du darija. On utilise les locales
maghrébines pour élargir le casting :

| Voix | Locale | Genre | Usage |
|---|---|---|---|
| `ar-MA-MounaNeural` | Maroc | F | mère, professeure |
| `ar-MA-JamalNeural` | Maroc | H | père, principal |
| `ar-DZ-AminaNeural` | Algérie | F | tante, collègue |
| `ar-DZ-IsmaelNeural` | Algérie | H | oncle, grand frère |
| `ar-TN-ReemNeural` | Tunisie | F | direction adjointe |
| `ar-LY-OmarNeural` | Libye | H | parent d'élève |

**Règle d'honnêteté** : seules `ar-MA` sont réellement marocaines. Les voix DZ/TN/LY
ne sont attribuées qu'à des personas qui peuvent légitimement ne pas être d'ici.
Jamais à « la mère » d'un élève de Casablanca.

Démultiplication par SSML (`style`, `role` `YoungAdultMale`/`OlderAdultMale`,
`prosody rate/pitch`) — **uniquement sur les voix neurales standard, pas HD** :
`prosody pitch` est ignoré sur les voix HD.

## Arbitrage : exécuté côté agent, rejoué côté Laravel

L'arbitre est appelé à chaque tour. Un aller-retour HTTP à Laravel coûterait
50 à 300 ms par tour. Mais le mettre uniquement dans l'agent Python sortirait la
logique métier de Laravel.

**Solution retenue : les deux, avec un invariant testable.**

1. Laravel envoie à l'agent, **au démarrage de session**, un paquet de règles en
   données : poids par tempérament, seuils, seed, budget de tours. Pas de code.
2. L'agent exécute la machine à états en local (coût réseau nul).
3. **Au bilan, Laravel rejoue le transcript avec les mêmes règles et la même
   graine. Les deux résultats doivent être identiques.**

Test obligatoire : `arbiter_replay_matches_live()`. Une divergence est un bug
déterministe, pas une opinion. C'est la raison d'être de `reason_code` dans
`sim_turns`.

## Interruptions

- **Le professeur coupe une persona** → vrai barge-in : coupure du flux TTS et
  annulation de l'appel LLM en cours.
- **Une persona coupe une autre persona** → **pas de superposition audio**. On
  termine la phrase en cours, puis l'autre démarre. Les deux voix restent
  intelligibles et le professeur peut arbitrer — c'est précisément la compétence
  évaluée.

## Conséquences

- **Coût** : ~0,09 $ par session (0,048 $ TTS + 0,042 $ STT), soit 45 % de marge
  sous le budget. Contre ~0,17 $ chez ElevenLabs.
- **Développement** : gratuit jusqu'à ~166 sessions/mois.
- **Passage en S0** obligatoire pour les tests de concurrence, pas avant.
- **STT — corrigé par l'ADR 0003** : le professeur parle **français
  exclusivement**, le darija restant réservé aux personas (TTS). On utilise
  donc **Azure STT `fr-FR`**, pas `ar-MA`. Le plan B « ElevenLabs Scribe sur le
  darija » est **abandonné** : deux tests réels (Azure `ar-MA`, Gemini) ont
  échoué, et les données publiques plafonnent l'arabe dialectal à ~53 % de WER.
  Aucune API ne transcrit du français mélangé au darija.

## Suivi

- **Métrique de décision** : WER et latence sur 3 enseignants réels, en darija,
  avec le protocole de test 3 minutes.
- **Seuils** : WER < 10 % → on garde ; 10–15 % → on tente le fine-tuning Custom
  Speech ; > 15 % → on bascule sur Scribe v2 avant tout travail d'UX.
- **À rouvrir si** : Azure ne tient pas la latence en S0, ou si un fournisseur
  propose une vraie voix darija.
