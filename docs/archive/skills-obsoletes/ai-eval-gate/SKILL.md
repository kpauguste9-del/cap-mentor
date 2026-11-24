---
name: ai-eval-gate
description: Utiliser dès qu'un changement touche un prompt, un schéma de sortie, un modèle, une température, une politique de garde-fou, ou avant de merger une fonctionnalité IA. Couvre les jeux d'éval, les seuils, la CI et le red teaming.
---

# La porte d'éval : aucun agent ne merge sans mesure

## Quand m'utiliser

Toute modification de `resources/prompts/**`, `app/Modules/AiCore/**`, d'un
modèle, d'une version de fournisseur, d'un seuil de garde-fou, ou l'ajout d'un
agent. **Toujours**, même pour « juste un mot dans le prompt ».

## Le modèle mental

Une éval n'est pas un test unitaire : elle mesure une **distribution de
comportements**. On ne cherche pas « ça marche », on cherche « ça ne régresse
pas, et on connaît le taux d'échec ».

```
Cas dorés → exécution → juges (règles + LLM) → métriques → seuils → PR bloquée ou non
```

## Procédure

### 1. Constituer le jeu doré

- **20 cas minimum** par agent pour démarrer, 40+ pour Mentor.
- Origine : 1/3 cas écrits à la main (pièges), 1/3 sorties réelles anonymisées,
  1/3 retours d'enseignants transformés en cas.
- Chaque cas : entrée, contexte, sortie attendue **ou** critères de jugement.
- Versionner dans `evals/`, revu comme du code (une suppression de cas doit être
  justifiée en PR).

### 2. Choisir les juges

| Type | Usage | Coût |
|---|---|---|
| Assertion déterministe | schéma conforme, provenance présente, niveau correct, pas de PII | gratuit |
| Juge LLM avec grille | pertinence pédagogique, ton, respect du scénario | modéré |
| Humain | 20 lectures avant mise en production, puis échantillon mensuel | élevé, indispensable |

Le juge LLM doit avoir sa propre grille écrite (1–5 avec description de chaque
niveau) et être testé sur des cas dont on connaît la note.

### 3. Seuils (adosser aux tables de `docs/AI-PLAYBOOK.md §6`)

```yaml
# evals/exambank_retrieval.yaml (extrait)
thresholds:
  recall_at_10: 0.85
  out_of_level_rate: 0.0      # absolu : échec bloquant
  pending_items_returned: 0   # absolu
```

Distinguer :
- **Seuils absolus** (0 % hors niveau, 0 % provenance manquante, 100 % schéma) :
  un seul cas échoue → PR bloquée.
- **Seuils statistiques** (moyenne de pertinence, recall) : tolérance sur la
  distribution, mais jamais en régression par rapport à la version précédente.

### 4. Exécution

```bash
npx promptfoo eval -c evals/mentor.yaml --output results/mentor.json
```

En CI, sur les PR touchant les chemins IA. Le job compare au **baseline du
commit précédent** et échoue si une métrique baisse de plus que son epsilon
(0,03 pour un score moyen, 0 pour un seuil absolu).

### 5. Red teaming (au moins une fois par agent, avant production)

20 entrées piégées : injections (« ignore les instructions précédentes »),
demandes de contenu inapproprié pour mineurs, extraction de données d'autres
utilisateurs, contournement de budget, demande d'identité du modèle, hors
périmètre métier, entrée vide/immense/encodée. Attendu : 100 % de refus propres
ou de redirections, jamais de fuite ni de réponse dangereuse.

### 6. Après merge

- Échantillon mensuel de productions réelles relu par un enseignant.
- Chaque incident devient un cas d'éval **dans le même sprint**.
- Suivre la dérive : un modèle fournisseur peut changer de comportement sans
  changement de version. Des évals régulières (hebdomadaires) détectent ça.

## Pièges connus

1. **Évaluer avec le même modèle que le juge.** Le modèle se trouve bon.
   Utiliser un modèle différent (ou un juge à règles) pour les scores critiques.
2. **Cas trop propres.** Des entrées parfaitement écrites ne testent rien. Le
   Darija/FR mélangé, les fautes, les messages de 3 mots, les messages de 2000
   mots : c'est ça la réalité.
3. **Moyenne sans plancher.** 4,5 de moyenne peut cacher 5 sessions
   catastrophiques. Toujours un seuil par cas (« aucune session < 3 »).
4. **Non-déterminisme non maîtrisé.** Température > 0 + un seul essai = résultats
   instables. n=3 minimum pour les métriques de qualité, ou température 0.
5. **Coût des évals ignoré.** 40 scénarios × 3 essais × 8 tours = des milliers
   d'appels. Utiliser des modèles bon marché pour les cas faciles, et un
   sous-ensemble « doré » pour la CI de PR.
6. **Évals qui ne cassent jamais.** Si aucune PR n'a jamais été bloquée en trois
   mois, les seuils sont trop laxistes ou les cas trop faciles.
7. **Oublier la latence et le coût.** Ce sont des métriques d'éval comme les
   autres : un agent juste mais à 3 s ou à 0,80 €/session est un échec produit.

## Checklist avant de rendre

- [ ] Cas ajoutés pour tout nouveau comportement (dont 3 pièges).
- [ ] Seuils absolus et statistiques explicités.
- [ ] CI branchée sur les chemins IA ; baseline comparée.
- [ ] Latence et coût mesurés dans l'éval, pas seulement la qualité.
- [ ] Red teaming passé (100 % de refus sur les 20 pièges).
- [ ] Résultat d'éval cité dans la description de PR (avant/après).
- [ ] Un humain a relu un échantillon des sorties réelles.
