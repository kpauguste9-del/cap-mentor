---
name: simulation-tiers
description: Utiliser pour les paliers, le nombre d'interlocuteurs simultanés ou l'ordre de progression conseillé.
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
  persona_keys       jsonb   -- quelles personas parlent à ce palier
  resistance         tinyint -- 1..5 : à quel point ils contestent
  interruptions      bool    -- peuvent-ils couper la parole ?
  time_budget_s      int
  success_criteria   jsonb   -- ce qui définit la réussite du palier
  sort_order         int     -- ordre de progression conseillé
  recommended_after  jsonb   -- ex. {tier: 2, min_score: 70} — CONSEIL, pas verrou
  is_baseline        bool    -- palier proposé d'office aux nouveaux
  UNIQUE(scenario_id, tier)
```

`persona_keys` référence `scenario_personas.key` (clé stable par scénario).
Une persona peut apparaître à plusieurs paliers — c'est le cas normal.

## Accès — pas de déblocage (correction du 2026-11-23)

**Tous les paliers sont accessibles dès le départ. Il n'y a aucun verrou.**

Un professeur est un professionnel : il choisit sa difficulté, il ne la mérite
pas. Les trois modes de déblocage écrits dans une version précédente de cette
skill (`open`, `after_tier`, `manual_approval`) **sont supprimés**. Aucune
Policy de blocage, aucun test de 403 sur un palier.

Ce qui existe à la place :

- **`sort_order`** : ordonne l'affichage de façon pédagogique.
- **`recommended_after`** : affiche un conseil (« ce palier se joue plus
  sereinement après le 2 »). Du texte, jamais une condition bloquante.
- **La répétition libre** : le professeur rejoue autant de fois qu'il veut et
  compare deux bilans. C'est le moteur de progression réel.

**Erreur à ne pas commettre :** transformer `recommended_after` en condition
d'accès. Si une requête contient un `abort(403)` ou un `->can()` lié à un
palier, c'est faux.

## Où vit le contenu

Le **mécanisme** est ici. Le **contenu** (combien de paliers, qui parle, avec
quelle résistance) vit dans **`docs/TIERS.md`**, document de référence du
fondateur. Cette skill ne fixe aucune échelle : elle fixe la façon de la ranger.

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
3. Vérifier que `recommended_after` pointe vers un palier existant et inférieur
   (c'est un conseil d'affichage, pas une condition d'accès).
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
        'sort_order' => 4,
        'recommended_after' => ['tier' => 3, 'min_score' => 75],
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
4. **Croire qu'un palier se « mérite ».** Non : le professeur choisit. Le
   `is_baseline` sert à proposer un point de départ, pas à verrouiller les
   autres. Afficher un conseil, jamais un refus.
5. **Un palier injouable faute de personas.** Valider la cohérence
   `persona_keys` à l'enregistrement, pas au démarrage de session.

## Checklist

- [ ] Paliers entièrement en données ; zéro `if` sur le numéro de palier.
- [ ] `persona_keys` validées à l'écriture (existent dans le scénario).
- [ ] Aucune Policy, aucun 403, aucun seuil bloquant sur un palier.
- [ ] `recommended_after` traité comme du texte d'affichage uniquement.
- [ ] Tous les paliers accessibles dès le départ, `is_baseline` en tête.
- [ ] Test de non-régression « ajouter un palier sans code » vert.
