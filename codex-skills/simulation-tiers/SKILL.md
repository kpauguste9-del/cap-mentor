---
name: simulation-tiers
description: Utiliser pour les paliers de difficulté, le nombre d'interlocuteurs simultanés ou les règles de déblocage.
---

# Les paliers de difficulté

## Quand m'utiliser

Dès qu'on touche : la progression d'une simulation, le nombre d'interlocuteurs,
les conditions de déblocage, les critères de réussite d'un palier, l'ajout d'un
niveau, le choix du palier proposé à un professeur.

## L'invariant — à ne jamais trahir

**La difficulté n'est pas un curseur de 1 à 5 sur un dialogue unique. C'est le
nombre d'interlocuteurs simultanés que le professeur doit gérer.**

```
Palier 1 : une personne parle
Palier 2 : deux personnes se répondent
Palier 3 : un petit groupe
Palier N : plusieurs fronts en même temps
```

Corollaire technique, non négociable : **les paliers sont des données, jamais du
code.** Ajouter un palier se fait par seed ou par l'interface d'administration,
sans migration, sans modification PHP, sans redéploiement.

## Répartition des rôles (importante)

- **Le fondateur définit le contenu** : combien de paliers, quels interlocuteurs,
  quelle résistance, quels critères. Ce contenu vit dans les seeds.
- **Toi, tu définis le mécanisme** : le schéma, les règles, le moteur, les tests.

**N'invente jamais l'échelle.** Si le nombre de paliers ou leur contenu n'est pas
explicitement fourni, utilise les seeds de démonstration et pose la question.
Écrire une échelle inventée en dur est une faute grave : elle devient invisible
et impossible à corriger sans refonte.

## Le modèle de données

```sql
scenario_tiers
  id, scenario_id, tier (unsigned), label,
  persona_keys     jsonb   -- quelles personas parlent à ce palier
  resistance       tinyint -- 1..5 : à quel point ils contestent
  interruptions    bool    -- peuvent-ils couper la parole ?
  time_budget_s    int
  success_criteria jsonb   -- ce qui définit la réussite du palier
  unlock_rule      jsonb   -- condition d'accès (voir §Déblocage)
  is_baseline      bool    -- palier proposé d'office aux nouveaux
  UNIQUE(scenario_id, tier)
```

`persona_keys` référence `scenario_personas.key` (clé stable par scénario).
Une persona peut apparaître à plusieurs paliers — c'est le cas normal.

## Déblocage — deux modes, à supporter tous les deux

```json
{ "mode": "open" }                                        // libre : le prof choisit
{ "mode": "after_tier", "tier": 2, "min_score": 70 }      // après réussite
{ "mode": "manual_approval" }                             // validé par un mentor
```

Règles :
- Le **palier de base** (`is_baseline`) est toujours accessible, quel que soit
  l'état du professeur.
- Un déblocage se vérifie **côté serveur**, dans une Policy, pas dans l'UI.
- Un professeur qui échoue ne doit jamais être **bloqué** : il peut rejouer le
  palier courant autant de fois qu'il veut.
- Le score utilisé pour débloquer est celui du **bilan validé**, pas une
  estimation intermédiaire.

## Ce que reçoit le LLM — et ce qu'il ne reçoit pas

Le prompt d'un persona reçoit **des variables**, jamais une logique de palier :

```
résistance      → injectée comme trait de caractère
interruptions   → gérée par l'arbitre, PAS par le prompt
temps restant   → affiché, jamais utilisé pour forcer une conclusion
personas présentes → listées pour que le persona sache à qui il parle
```

Interdits :
- ❌ `if ($tier === 3)` dans un prompt ou une classe métier.
- ❌ Une liste de paliers dans un enum PHP.
- ❌ Un texte de scénario écrit dans une migration.

## Procédure pour ajouter un palier

1. Ajouter une entrée dans le seeder (ou l'admin) du scénario.
2. Vérifier que chaque `persona_key` existe dans `scenario_personas`.
3. Vérifier que `unlock_rule` pointe vers un palier existant et inférieur.
4. Lancer le test de non-régression qui prouve qu'aucun code PHP n'a changé.

```php
// Test de référence — il doit rester vert pour toujours
it('permet d\'ajouter un palier sans modifier le code', function () {
    $scenario = Scenario::factory()->create();

    ScenarioTier::create([
        'scenario_id' => $scenario->id,
        'tier' => 4,
        'label' => 'Deux parents et le principal',
        'persona_keys' => ['parent_strict', 'parent_anxieux', 'principal'],
        'resistance' => 4,
        'interruptions' => true,
        'unlock_rule' => ['mode' => 'after_tier', 'tier' => 3, 'min_score' => 75],
    ]);

    $this->get(route('simulation.start', [$scenario, 4]))->assertOk();
});
```

## Pièges connus

1. **Confondre palier et difficulté de contenu.** Un palier 1 avec un parent
   hostile reste un palier 1 (une seule voix). La résistance est un axe
   séparé.
2. **Mapper « difficulté 1-3 » de la maquette sur un enum.** La maquette est un
   écran, pas un modèle de données.
3. **Empiler les personas sans limiter la parole.** À 4 personas, deux qui
   parlent en alternance serrée rendent l'exercice inaudible. C'est l'arbitre
   qui régule (voir `turn-arbiter`).
4. **Sauter un palier.** Un professeur catapulté au palier 4 décroche. Le
   `is_baseline` existe pour ça.
5. **Un palier injouable faute de personas.** Valider la cohérence
   `persona_keys` à l'enregistrement, pas au démarrage de session.

## Checklist

- [ ] Paliers entièrement en données ; zéro `if` sur le numéro de palier.
- [ ] `persona_keys` validées à l'écriture (existent dans le scénario).
- [ ] `unlock_rule` vérifiée côté serveur (Policy + test 403).
- [ ] Palier de base toujours accessible.
- [ ] Rejouer le palier courant toujours possible (aucun blocage).
- [ ] Test de non-régression « ajouter un palier sans code » vert.
