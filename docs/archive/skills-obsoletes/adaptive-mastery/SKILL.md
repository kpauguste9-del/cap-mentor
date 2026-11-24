---
name: adaptive-mastery
description: Utiliser quand la tâche touche la progression d'un élève, le modèle de maîtrise, un diagnostic, le séquencement des exercices, la génération d'une série adaptée, la justification d'une recommandation ou la boucle de feedback des tentatives.
---

# Séries adaptées au niveau réel de l'élève

## Quand m'utiliser

Calcul de maîtrise, diagnostic, sélection/séquencement d'items, génération de
série, explication d'une recommandation. Pour l'ingestion et le retrieval →
`exam-bank-rag`. Pour les prompts d'agent → `llm-agent-tools`.

## Le modèle mental

```
attempts (faits bruts)  →  mastery_snapshots (cache recalculable)
                                    ↓
                     diagnostic (lacunes + prérequis)
                                    ↓
                       retrieval filtré (items approved)
                                    ↓
                  génération ancrée + provenance (pending)
                                    ↓
                     validation enseignant → série assignée
                                    ↓
                            nouveaux attempts → boucle
```

Deux principes : **explicable** et **ancré**.

- Explicable : toute recommandation doit tenir en une phrase compréhensible par
  un parent — « on retravaille les équations parce que 2 échecs sur 3 essais
  cette semaine ».
- Ancrée : les exercices viennent d'items validés, jamais d'une invention. Le LLM
  adapte, il n'invente pas.

## Procédure

### 1. Maîtrise par compétence, pas par chapitre

Une compétence = une unité évaluable (`eq_first_degree_solve`,
`frac_add_unlike_denominators`). Un chapitre est un regroupement d'affichage. On
recommande sur les compétences, on présente par chapitre.

```php
final class UpdateMasteryAction
{
    public function __invoke(Attempt $attempt): void
    {
        DB::transaction(function () use ($attempt): void {
            $snapshot = MasterySnapshot::firstOrNew([
                'student_id'       => $attempt->student_id,
                'competency_code'  => $attempt->item->competencies[0],
            ]);

            // Elo simplifié : chaque item a une difficulté, chaque élève un niveau.
            $expected = 1 / (1 + 10 ** (($attempt->item->difficulty * 400 - $snapshot->mastery * 1000) / 400));
            $alpha    = $snapshot->attempts < 3 ? 0.5 : 0.25;   // apprendre vite au début

            $snapshot->mastery    = round(max(0.0, min(1.0, $snapshot->mastery + $alpha * ((int) $attempt->is_correct - $expected))), 3);
            $snapshot->attempts  += 1;
            $snapshot->successes += (int) $attempt->is_correct;
            $snapshot->confidence = round(1 - exp(-$snapshot->attempts / 5), 3); // croît avec les preuves
            $snapshot->last_seen_at = now();
            $snapshot->save();
        });
    }
}
```

Pas de réseau de neurones au démarrage : on doit pouvoir expliquer chaque point
de maîtrise et le corriger à la main.

### 2. Diagnostic : lacunes **et** prérequis

Le piège classique est de ne cibler que la compétence la plus faible. Si l'élève
échoue en « équations », c'est souvent le « calcul littéral » qui bloque.

```php
$targets = $mastery->weakest($student, $discipline, limit: 3)
    ->flatMap(fn ($c) => [$c, ...$c->hardPrerequisites()])   // graphe de prérequis
    ->filter(fn ($c) => $mastery->for($student, $c) < 0.6)
    ->unique()
    ->take(4);
```

Le graphe de prérequis vit dans `taxonomy_links` (relation `prerequisite`), pas
dans un prompt.

### 3. Construire la série

```
1. objectif : fixé par le professeur (consolider / renforcer / approfondir)
2. taille   : 6–12 items (au-delà, abandon)
3. équilibre: 60 % compétence cible, 30 % prérequis, 10 % réussite accessible
4. ancrage  : retrieval filtré (level, discipline, chapters, approved)
5. adaptation du LLM : difficulté et contexte uniquement, jamais le fond
6. fin      : 1 item de réussite pour terminer sur une expérience positive
```

Le dernier point n'est pas cosmétique : c'est ce qui fait revenir l'élève.

### 4. Génération ancrée — le contrat

Le LLM reçoit les items retrieved et produit des variantes :

```json
{
  "items": [
    {
      "derived_from_item_id": 1234,
      "statement_latex": "Résoudre 4x - 7 = 21",
      "difficulty": 2,
      "solution_latex": "x = 7",
      "target_competency": "eq_first_degree_solve",
      "changes": ["numbers_changed"]
    }
  ],
  "rationale": "Reprise de l'équation du premier degré avec des coefficients entiers, difficulté abaissée de 3 à 2."
}
```

Contrôles serveur (échec = rejet, pas d'avertissement) :

1. `derived_from_item_id` existe, `approved`, même `level` et même `chapter`.
2. Schéma conforme.
3. Solution vérifiée par calcul symbolique (`sympy`) pour les mathématiques.
4. Aucune duplication d'un item déjà vu par l'élève dans les 14 derniers jours.
5. `validation_status = pending`.

### 5. Validation et assignation

La série passe par l'écran de validation enseignant : items, justification, coût.
Il peut retirer/remplacer un item. **Aucune série n'atteint l'élève sans cette
étape.** C'est l'engagement produit : « Le professeur garde la main sur le
contenu envoyé ».

### 6. Explicabilité (obligatoire, pas un bonus)

Chaque série porte un `rationale_md` en langage naturel, généré à partir des
**faits** (compétences, scores, nombre d'échecs), pas inventé :

> « On retravaille *résoudre une équation du 1er degré* : 2 échecs sur 3 essais
> cette semaine. On révise d'abord *réduire une expression* (prérequis), puis 4
> exercices progressifs, avec un dernier plus simple pour finir en confiance. »

### 7. Boucle de feedback

`attempts` alimente la maîtrise → prochaine série. Points d'attention :

- Un item **réussi du premier coup** ne doit pas être re-proposé.
- Un item **échoué deux fois** revient sous une autre forme (même compétence,
  autre contexte), jamais identique.
- Ne pas punir : une série entièrement d'échec est un défaut de calibrage, à
  corriger (baisser la difficulté), pas un message à envoyer à l'élève.

## Pièges connus

1. **Maîtrise mise à jour à l'affichage.** Seule une correction (tentative
   soumise) doit compter, sinon l'élève « progresse » en regardant.
2. **Ignorer les prérequis.** Recommander l'équation à un élève qui ne réduit pas
   une expression crée une spirale d'échec.
3. **Séries trop longues.** 20 items = abandon. 6–12, avec une fin encourageante.
4. **Générer ex nihilo.** Un exercice inventé peut être faux, hors niveau, ou
   attribué à une session réelle. Provenance obligatoire.
5. **Recommandation non expliquée.** L'élève (et le parent) décroche s'il ne
   comprend pas pourquoi. La phrase de justification est une fonctionnalité.
6. **Confondre difficulté et niveau.** Deux axes : le niveau scolaire filtre, la
   difficulté calibre.
7. **Tout cacher au professeur.** Le prof doit voir la liste des items et la
   raison ; sinon il refusera le dispositif.

## Checklist avant de rendre

- [ ] Maîtrise par compétence, recalculable depuis `attempts`.
- [ ] Graphe de prérequis en base (`taxonomy_links`), pas dans un prompt.
- [ ] Retrieval filtré par niveau, `approved` uniquement.
- [ ] Génération avec `derived_from_item_id` + vérification mathématique.
- [ ] `rationale_md` généré à partir de faits vérifiables.
- [ ] Série en `pending_validation` ; aucune exposition élève sans validation.
- [ ] Anti-répétition (items récents exclus ; formes variées).
- [ ] Tests : élève sans historique, élève à 100 %, élève en échec total.
