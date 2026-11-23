---
name: pedagogical-rubric
description: Utiliser pour la grille d'évaluation pédagogique, les critères du bilan et la liaison formation-bilan.
---

# La grille pédagogique

## Quand m'utiliser

Dès qu'on touche : le contenu du bilan, un critère d'évaluation, un axe de
progression, la liaison entre une leçon de formation et le score, l'ajout ou la
modification d'une compétence évaluable.

## L'invariant

**Le score mesure la pédagogie, pas l'élocution.**

Le ratio parole/écoute et les mots parasites sont utiles, mais ce ne sont pas
eux qui font un bon professeur. La grille métier — *a-t-il accueilli l'émotion
avant de parler de résultats ? a-t-il posé une question ouverte ? a-t-il évité
de surpromettre ? a-t-il fixé un objectif réaliste ?* — porte la valeur du
produit.

## Le critère, pas l'adjectif

Un critère évaluable a **quatre** propriétés. S'il en manque une, ce n'est pas un
critère, c'est un slogan.

| Propriété | Mauvais | Bon |
|---|---|---|
| Observable | « être empathique » | « a nommé l'émotion du parent avant de proposer une solution » |
| Ancré dans un tour | — | « dans les 2 premiers tours du professeur » |
| Noté par un juge outillé | « bonne attitude » | « passe / partiel / échec, justifié par une citation du transcript » |
| Relié à une leçon | (aucun lien) | « leçon *Accueillir l'inquiétude*, réflexe 1 sur 3 » |

## Modèle de données

```sql
rubric_versions     id, code(uk), version, is_active, notes, created_at
rubric_criteria     id, rubric_version_id, code, label_fr, label_ar, label_en,
                    axis (accueil|exploration|engagement|cadre),
                    observable_definition_md,
                    evaluation (`boolean`|`scale_0_2`),
                    lesson_ref (nullable),        -- lien vers la formation
                    weight numeric(3,2),
                    UNIQUE(rubric_version_id, code)
rubric_signals      id, criterion_id, kind(positive|negative), pattern_md,
                    examples(jsonb)
```

`rubric_versions` est **immuable** : on ne modifie pas une grille, on en crée une
nouvelle. Le bilan stocke `rubric_version` pour rester interprétable des mois
plus tard.

## Ce que le LLM juge, et ce qu'il ne juge pas

| Tâche | Acteur |
|---|---|
| Ratio parole/écoute, mots parasites, débit, nombre de questions | **calcul déterministe** sur les horodatages |
| « A-t-il nommé l'émotion ? » | **juge LLM, critère par critère** |
| « A-t-il posé une question ouverte ? » | **calcul** (heuristique interro-négative) + **juge** si ambigu |
| Score global | **moyenne pondérée déterministe** des notes de critères |

Jamais : un LLM qui produit directement « 78/100 ». Le score se déduit de notes
par critère, chacune justifiée par une citation du transcript. Un score sans
justification est inutilisable par l'enseignant et impossible à contester.

```json
{
  "criterion": "nommer_emotion_avant_solution",
  "verdict": "partiel",
  "evidence_turn": 2,
  "evidence_quote": "Je comprends que ça vous préoccupe.",
  "rationale": "L'émotion est nommée, mais la solution est proposée dans le même tour."
}
```

## Le lien formation ↔ bilan — ce qui fait revenir le professeur

Chaque critère porte `lesson_ref`. Le bilan ne dit donc pas seulement « vous avez
échoué ici », il dit **quelle leçon reprendre** :

> « *Accueillir l'inquiétude* : 1 tour sur 3. Reprendre la leçon 1 du module 02
> (3 min). »

Le parcours de formation et le bilan sont deux vues du même référentiel. Si tu
les construis séparément, ils divergeront en un mois.

## Le bilan ne doit pas humilier

- Toujours **1 à 3 points forts** avant les axes. Un bilan sans point fort est
  un échec de génération, pas un verdict.
- Le `phrase_modele` est **modifiable par le professeur** : c'est ce qu'il
  utilisera vraiment en classe.
- Aucune comparaison entre collègues. Aucun classement.
- Les axes sont formulés en action (« ouvrir par une question »), jamais en
  jugement (« vous êtes directif »).

## Ajouter un critère — procédure

1. Nouvelle `rubric_versions` (jamais modifier l'active).
2. Ajouter le critère avec : définition observable, mode d'évaluation, `lesson_ref`.
3. Écrire 5 exemples de transcript qui doivent le valider, 5 qui doivent l'échouer.
4. Passer l'éval du juge sur ces 10 cas avant activation.
5. Mesurer le coût : chaque critère = un appel au juge. Au-delà de ~8 critères,
   regrouper en un appel multi-critères.

## Pièges connus

1. **Critères non observables.** « Être à l'écoute » ne se mesure pas ; « a
   laissé le parent finir sa phrase avant de répondre » se mesure.
2. **Juge LLM non évalué.** Un juge qui note 4/5 à tout est un faux critère. Il
   faut des cas dont on connaît la note, et un taux d'accord mesuré.
3. **Score global calculé par le LLM.** Non déterministe, non contestable.
4. **Grille modifiée en place.** Les bilans passés deviennent faux et
   incompréhensibles.
5. **Critère sans lien de formation.** Le professeur sait qu'il a échoué et ne
   sait pas quoi faire : c'est la première cause de décrochage.
6. **Trop de critères.** 15 critères = un auditeur, pas un coach. 4 à 8 axes.

## Checklist

- [ ] Chaque critère est observable, ancré dans un tour, noté, relié à une leçon.
- [ ] Grille versionnée et immuable ; le bilan stocke sa version.
- [ ] Les métriques quantitatives sont déterministes, pas générées.
- [ ] Score = moyenne pondérée de notes justifiées par des citations.
- [ ] 1 à 3 points forts systématiques.
- [ ] `phrase_modele` éditable par le professeur.
- [ ] 10 cas d'éval par critère avant activation.
