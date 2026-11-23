---
name: simulation-engine
description: Utiliser pour une session de simulation : démarrer, jouer un tour, métriques et bilan.
---

# Le moteur de session

## Quand m'utiliser

Créer ou modifier une session de simulation, soumettre une réplique du
professeur, terminer une session, calculer les métriques ou générer le bilan.
Pour *qui parle* → `turn-arbiter`. Pour *la difficulté* → `simulation-tiers`.
Pour *la notation* → `pedagogical-rubric`.

## Le cycle de vie

```
briefing → running → debriefing → done
                  ↘ abandoned
```

Chaque transition est une Action invokable, dans **une** transaction, qui émet un
event de domaine. Aucun état ne se modifie ailleurs.

| Action | Effet |
|---|---|
| `StartSimulationAction` | crée la session, fige `prompt_ref`, `prompt_version`, `rubric_version`, la graine ; émet `SimulationStarted` |
| `SubmitUserTurnAction` | enregistre le tour, appelle l'arbitre, produit **une** réplique, renvoie l'état |
| `EndSimulationAction` | clôt, calcule les métriques, dispatch `ComputeMetricsJob` puis `GenerateDebriefJob` |
| `AbandonSimulationAction` | clôt sans bilan, conserve les métriques techniques |

**Le bilan n'est jamais généré dans la requête HTTP.** Job séparé, notification
quand il est prêt.

## Une règle d'or : un tour = un persona = un appel

```php
public function __invoke(SubmitUserTurnData $data): TurnResult
{
    $session = SimulationSession::lockForUpdate()->findOrFail($data->sessionId);

    DB::transaction(function () use ($session, $data) {
        $turn = $session->appendUserTurn($data->text, $data->startedAtMs, $data->endedAtMs);

        $next = $this->arbiter->next($session->arbitrationState());

        if ($next->personaKey === null) {
            return $this->end($session, $next->reasonCode);
        }

        $reply = $this->llm->structured(
            AgentCall::forPersona($session, $next->personaKey, $turn)
        );

        $session->appendPersonaTurn($next->personaKey, $reply->text(), $next->reasonCode);
    });

    // effets de bord APRÈS le commit
    BroadcastTurnAdded::dispatch($session);

    return TurnResult::from($session);
}
```

Interdits : appeler le LLM dans la transaction ; produire plusieurs répliques en
un tour ; laisser le LLM choisir le persona.

## Les métriques — déterministes, jamais générées

Calculées **sur les horodatages du transcript**, par un `MetricComputer` pur.

| Code | Calcul | Pourquoi |
|---|---|---|
| `talk_ratio_user` | durée de parole prof / total | un prof qui parle 85 % n'écoute pas |
| `first_turn_is_question` | 0/1 | a-t-il écouté avant de parler de résultats |
| `open_questions_user` | heuristique interro-négative | ouvre le dialogue ou ferme ? |
| `questions_asked_user` | phrases interrogatives | exploration |
| `avg_turn_duration_user_ms` | moyenne | tours fleuves = monologue |
| `filler_count_user` | lexique versionné | hésitation |
| `wpm_user` | mots/minute | débit |
| `interruptions_suffered_user` | combien de fois coupé | subit-il la conversation |
| `longest_silence_ms` | silence max | gêne / réflexion |
| `time_to_first_question_ms` | latence avant 1re question | écoute initiale |

Règles :
- `computer_version` stockée : une métrique recalculée autrement n'est pas
  comparable à l'ancienne.
- Lexique de mots parasites dans `config/simulation/fillers.php` (FR + entrées
  arabe/darija configurables), jamais en dur.
- Une métrique = un test avec un transcript fabriqué à la main.

## Le bilan

Job séparé, schéma JSON versionné, **déduit** des métriques et des notes de
critères — jamais un « 78/100 » sorti du LLM.

```json
{
  "score_confidence": 62,
  "strengths": ["vous avez laissé le parent finir avant de répondre"],
  "axes_progres": ["ouvrir par une question plutôt qu'une solution"],
  "phrase_modele": "Je comprends votre inquiétude. Qu'est-ce qui est le plus difficile pour lui en ce moment ?",
  "prochaine_etape": "Reprendre la leçon 1 du module 02 (3 min)",
  "rubric_version": "v2"
}
```

`phrase_modele` est **éditable par le professeur** : c'est ce qu'il utilisera en
classe.

## Reprise et rejeu

- La **graine de session** est persistée → rejouer un transcript donne la même
  séquence d'arbitrage.
- `simulation:replay {session}` recalcule métriques + bilan sans appel réseau :
  c'est la base des évals.
- Une session interrompue (réseau, fermeture) reprend en `running` au dernier
  tour commité, jamais à zéro.

## Pièges connus

1. **LLM dans la transaction.** Verrou tenu 8 s, tout le monde attend.
2. **Bilan dans la requête.** La session « termine » pendant 12 s et le
   professeur croit que c'est cassé.
3. **Métriques générées par le LLM.** Non reproductibles, non contestables.
4. **Transcript modifié après coup sans nouvelle version.** Les métriques ne
   correspondent plus à ce qui a été dit.
5. **Session sans graine.** Bug impossible à reproduire.
6. **Oublier l'horodatage des tours.** Sans `started_at_ms`/`ended_at_ms`,
   aucune métrique de durée n'est calculable — et on ne peut pas la
   reconstituer après.

## Checklist

- [ ] Une Action par transition, une transaction, un event de domaine.
- [ ] Un tour = un persona = un appel ; l'arbitre décide, jamais le LLM.
- [ ] Bilan et métriques en jobs séparés ; jamais dans la requête.
- [ ] `computer_version` et `rubric_version` persistées.
- [ ] Horodatages par tour obligatoires à l'écriture.
- [ ] Graine persistée ; rejeu sans réseau possible.
- [ ] Test : session abandonnée, session reprise, session sans persona disponible.
