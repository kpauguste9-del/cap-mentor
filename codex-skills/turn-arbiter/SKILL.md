---
name: turn-arbiter
description: Utiliser pour l'arbitre de tour de parole : qui parle, les interruptions, l'adressage, le silence.
---

# L'arbitre de tour de parole

## Quand m'utiliser

Dès qu'une conversation implique **plus d'un interlocuteur simulé** : décider qui
répond, gérer une interruption, relancer un professeur silencieux, terminer une
session. C'est le composant le plus important du produit et celui qu'aucun outil
du marché ne fournit.

## La règle fondatrice

**Le LLM ne décide jamais qui parle.** Il produit la réplique du persona que
l'arbitre a désigné, un point c'est tout.

Trois raisons, toutes décisives :
1. **Testabilité** — une machine à états se teste sans réseau, sans coût.
2. **Cohérence** — le LLM, laissé libre, fait parler le même persona deux fois
   ou en ignore un silencieusement.
3. **Multi-voix** — chaque persona a sa propre voix TTS ; il faut savoir *avant*
   l'appel lequel va parler.

## Contrat

```php
final readonly class TurnArbiter
{
    public function next(ArbitrationState $state): NextSpeaker;
}

final readonly class NextSpeaker
{
    public function __construct(
        public ?string $personaKey,     // null = fin de session
        public string $reasonCode,      // traçable, journalisé
        public ?string $interruptedKey, // si interruption
    ) {}
}
```

`reasonCode` est obligatoire et journalisé : sans lui, un comportement inattendu
est inexplicable et impossible à corriger.

## L'algorithme, dans cet ordre exact

L'ordre des règles **est** la spécification. Ne pas le réorganiser.

1. **Fin de session** — tours épuisés, temps écoulé, critère atteint →
   `personaKey = null`, `reason = session_end_*`.
2. **Adressage explicite** — le professeur nomme ou désigne un persona
   (« et vous, monsieur, qu'en pensez-vous ? », « pour la maman d'Adam… ») →
   ce persona répond, `reason = addressed`.
3. **Interruption** — si le palier l'autorise **et** que le tour du professeur
   dépasse `interruption_threshold_ms` → un persona `hostile` ou `demanding`
   disponible coupe, `reason = interruption`.
4. **Relance de silence** — professeur muet au-delà de `silence_threshold_ms` →
   un persona relance, `reason = silence_prompt`. Priorité au `withdrawn`, qui
   n'ose pas parler sans être sollicité.
5. **Rotation pondérée** — sinon, tirer un persona selon son tempérament :
   `hostile` et `demanding` reprennent plus vite, `withdrawn` attend d'être
   invité, `calm` suit l'alternance naturelle.
6. **Anti-répétition** — interdire qu'un persona parle deux fois de suite quand
   un autre a quelque chose à dire, sauf adressage explicite ou relance de
   silence.

La pondération de l'étape 5 est **déterministe et aléatoire contrôlée** : même
graine (`seed` de session) = même séquence. Indispensable pour rejouer une
session et reproduire un bug.

## Tempéraments et effet sur la parole

| Tempérament | Effet |
|---|---|
| `calm` | attend son tour, répond posément |
| `anxious` | intervenait tôt mais se retire vite si contredit |
| `demanding` | reprend vite, revient sur ce qui n'a pas été répondu |
| `hostile` | coupe, monte le ton, ne lâche pas une promesse vague |
| `withdrawn` | ne parle que si on l'adresse ou après un silence prolongé |

Ces tempéraments vivent dans `scenario_personas.temperament` (données).

## Ce qui n'est pas de son ressort

- ❌ Le contenu de la réplique (c'est le LLM du persona).
- ❌ Le score (métriques + grille).
- ❌ Les règles métier du palier (elles sont lues, pas décidées ici).

## Tests obligatoires — un par règle, plus les conflits

```
1. fin de session quand les tours sont épuisés
2. adressage explicite par prénom reconnu
3. adressage explicite par rôle ("le papa")
4. interruption autorisée par le palier
5. interruption interdite → pas d'interruption
6. silence prolongé → relance par le withdrawn
7. rotation : pas deux fois le même persona de suite
8. graine identique → séquence identique (reproductibilité)
9. CONFLIT : adressage + interruption simultanés → l'adressage gagne
10. CONFLIT : tous les personas sont "en cooldown" → relance par le calm
11. déblocage : aucune persona disponible → fin propre, jamais d'exception
```

Le cas 9 est celui qui casse tout en production si on l'oublie : un persona
adressé ne doit **jamais** être court-circuité par un interrupteur.

## Pièges connus

1. **Déléguer l'arbitrage au LLM** (« réponds en tant que personne concernée »).
   Il choisit mal, double, ou fait parler tous les personas en un tour.
2. **Un seul appel LLM pour tous les personas.** Tu obtiens un dialogue
   artificiel où l'arbitre ne contrôle rien. Un appel = un persona.
3. **Interruptions en rafale.** Sans cooldown, les personas hostiles parlent
   tous, en boucle, et le professeur ne peut plus finir une phrase. C'est
   humiliant, pas formateur.
4. **Le silence n'est pas géré.** Le professeur réfléchit trois secondes et la
   session se fige. La relance de silence est une fonctionnalité, pas un
   détail.
5. **Pas de raison tracée.** « Pourquoi c'est la maman qui a coupé ? » Sans
   `reasonCode`, impossible de répondre.
6. **Aléatoire non seedé.** Impossible de reproduire un bug, impossible d'écrire
   une éval stable.

## Checklist

- [ ] Arbitre en PHP pur, aucun appel réseau, aucun LLM.
- [ ] Un test par règle + les 3 cas de conflit ci-dessus.
- [ ] `reasonCode` journalisé à chaque tour.
- [ ] Graine de session persistée et rejouable.
- [ ] Interruption jamais prioritaire sur l'adressage.
- [ ] Persona adressé toujours disponible malgré le cooldown.
- [ ] Fin de session propre, sans exception, même sans persona disponible.
