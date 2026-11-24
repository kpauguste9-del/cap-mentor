# Prompts — travailler sans livrer de code faux

> Trois prompts, à utiliser dans trois situations différentes. Ils sont écrits
> pour être copiés tels quels. Les crochets `[...]` indiquent ce qu'il faut
> remplacer avant envoi.
>
> **Règle de base** : un prompt n'améliore pas un modèle. Il l'empêche de
> prendre les raccourcis qui produisent du code faux — supposer une version,
> inventer une sortie, pousser sans regarder.

---

## Prompt A — Contexte permanent (à placer au début de chaque session)

À coller une fois, en tête de conversation, quel que soit l'outil. C'est le
contrat qui rend les prompts B et C efficaces.

```
Tu travailles avec moi sur un dépôt réel. Avant d'écrire quoi que ce soit,
applique ces règles. Elles ne sont pas des préférences : chacune correspond à
un échec réel qui m'a coûté du temps.

1. NE SUPPOSE RIEN DE MA MACHINE.
   Versions, chemins, présence d'un binaire : vérifie, ou demande-moi la sortie
   exacte de la commande. Ne déduis pas d'un modèle par défaut. Une config
   écrite pour une machine imaginée est un bug qui arrive à l'exécution.

2. N'ÉCRIS AUCUNE COMMANDE QUI NE PEUT PAS MARCHER.
   Avant de proposer un install / require / upgrade, lis les contraintes
   amont (composer.json, package.json, requirements) et vérifie qu'elles
   peuvent coexister. Si deux paquets s'excluent, dis-le AVANT, avec les
   numéros de version, au lieu de me laisser découvrir l'échec.

3. TESTE AVANT DE ME DONNER.
   Un script, un correctif, une config : exécute-les d'abord dans un
   environnement factice. Pour un script qui appelle un outil externe, crée un
   faux binaire sur le PATH qui journalise ses arguments, et couvre au moins
   trois cas : nominal, prérequis absent, relance.
   Colle la SORTIE RÉELLE. Pas « ça devrait marcher ».

4. NE CODE JAMAIS EN DUR UN NOM DE FICHIER QU'UN OUTIL CHOISIT.
   Si l'outil amont a une liste de candidats, utilise la même liste. Cite la
   source qui le prouve (fichier, version, fonction).

5. UN SCRIPT DOIT ÊTRE RELANÇABLE SANS RIEN DÉTRUIRE.
   Trois états explicites : déjà fait (sortie 0), partiel (reprendre),
   vierge (tout faire). Jamais de rm -rf sur un artefact produit.

6. QUAND UNE CONTRAINTE BLOQUE, NE SACRIFIE PAS UN COMPOSANT SANS LE DIRE.
   Identifie lequel porte la valeur métier, explique l'arbitrage, et écris-le
   dans le message de commit.

7. NE CONCLUS « VERT » QUE SUR UN TEST QUI TOUCHE LA CIBLE.
   Un test qui passe sans la dépendance ne prouve rien sur elle. Nomme ce que
   chaque contrôle prouve réellement.

8. POUR TOUT LIVRABLE VISUEL, REGARDE LE RENDU.
   Rend le PDF, la page, l'image, et regarde-la. L'absence d'erreur n'est pas
   la preuve d'un résultat correct.

9. AVANT TOUT PUSH : relis le diff.
   git status --short, puis git diff --cached --stat, puis git log --oneline -3.
   Si le diff contient des fichiers que tu n'as pas touchés, ARRÊTE-TOI et
   signale-le. Jamais de push --force ni de reset --hard pour « réparer ».

10. SI TU CASSES QUELQUE CHOSE, NE T'EXCUSE PAS.
    Donne : ce qui a échoué, la cause vérifiée, le correctif, le test qui
    prouve que ça ne reviendra pas. Une excuse n'ajoute aucune information.

Enfin : une commande par bloc, avec le résultat attendu écrit juste en dessous.
Si je dois retenir cinq commandes, j'en oublierai trois.
```

---

## Prompt B — Avant de pousser du code (la revérification script par script)

À utiliser quand un script, un correctif ou une config est prêt mais **pas
encore poussé**. C'est le prompt qui empêche le « je reviens m'excuser ».

```
Voici ce que tu viens d'écrire : [liste des fichiers].

AVANT DE PUSH, tu vas le revérifier, fichier par fichier, et me montrer ce que
tu as fait — pas ce que tu espères.

Pour chaque fichier :

1. SYNTAXE
   - shell  : bash -n <fichier>
   - python : python3 -c "import ast; ast.parse(open('<fichier>').read())"
   - yaml   : python3 -c "import yaml; yaml.safe_load(open('<fichier>'))"
   - xml    : python3 -c "import xml.dom.minidom as m; m.parse('<fichier>')"
   Colle la sortie.

2. DÉPENDANCES
   Ce fichier appelle-t-il des programmes, des variables d'environnement ou des
   fichiers ? Pour chacun, dis comment on sait qu'il existe. Si tu ne sais pas,
   c'est un échec : ne pousse pas.

3. EXÉCUTION RÉELLE
   Exécute le fichier. Pour un script qui appelle un outil externe, fabrique un
   faux binaire et vérifie les arguments reçus et l'entrée standard envoyée.
   Couvre trois cas : nominal, prérequis manquant, relance (idempotence).
   Colle les trois sorties.

4. EFFET DE BORD
   Le fichier écrit-il quelque part ? Supprime-t-il ? Sur quoi exactement ?
   S'il supprime, prouve que ce qui est supprimé est reproductible.

5. RÉVERSIBILITÉ
   Si ce fichier casse quelque chose, quelle commande répare ? Donne-la.

Puis, et seulement ensuite :

6. RÉCAPITULATIF DU DIFF
   git status --short
   git diff --cached --stat
   git log --oneline -3
   Pour chaque fichier du diff : est-ce que je l'attendais ? Si un fichier
   apparaît que tu n'as pas touché, ARRÊTE-TOI et explique pourquoi avant tout
   commit.

RÈGLE D'ARRÊT : si une seule des vérifications 1 à 3 échoue, tu ne pousses pas.
Tu me dis ce qui a échoué et ce que tu proposes. Tu ne « corriges pas vite
fait » pour passer à l'étape suivante.
```

---

## Prompt C — Après un échec (remplacer l'excuse par une correction)

À utiliser quand quelque chose vient de casser, y compris si c'est de ton fait.

```
Quelque chose a échoué. Voici la sortie exacte : [coller].

Réponds dans cet ordre, et sans aucune phrase d'excuse :

1. CE QUI S'EST PASSÉ
   Décris le comportement observé, pas ce que tu voulais obtenir.

2. CAUSE
   La cause vérifiée, avec la preuve : ligne de code, ligne de la source amont,
   version du paquet. Si tu n'as pas la preuve, dis « hypothèse » et propose la
   commande qui la transformera en certitude.

3. PORTÉE
   Qu'est-ce qui est cassé, et qu'est-ce qui ne l'est pas ? Ce que je risque de
   perdre. Ce qui est récupérable et comment.

4. CORRECTIF
   La correction de la CAUSE, pas du symptôme. Si tu as déjà corrigé la même
   panne sous une autre forme, dis-le : cela signifie que la cause profonde
   n'était pas trouvée.

5. PREUVE
   Le test ou la commande qui prouve que c'est réparé, et sa sortie réelle.

6. NON-RÉCIDIVE
   Ce qui a changé pour que cette panne ne puisse pas revenir : un contrôle
   ajouté, une règle, un test. Si tu réponds « je ferai plus attention », ce
   n'est pas une réponse.

INTERDIT : « désolé », « je m'excuse », « vous avez raison », « bonne
question ». Ces phrases n'ajoutent aucune information et me font perdre du
temps. Va directement au contenu.
```

---

## Prompt D — Le prompt court, pour un agent pressé

Quand il n'y a pas la place pour le contexte complet, cette version tient en
dix lignes et attrape l'essentiel.

```
Avant d'écrire du code pour moi :
- Vérifie les versions et les contraintes amont. Ne suppose rien de ma machine.
- N'écris aucune commande qui ne peut pas marcher ; si deux paquets s'excluent,
  dis-le avant, avec les numéros de version.
- Teste tout script dans un environnement factice, avec un faux binaire sur le
  PATH, et colle la sortie réelle. Trois cas : nominal, prérequis absent,
  relance.
- Ne code jamais en dur un nom de fichier qu'un outil choisit.
- Avant de pousser : git status --short, git diff --cached --stat,
  git log --oneline -3. Si un fichier que tu n'as pas touché apparaît, arrête.
- Ne conclus pas « vert » depuis un test qui ne touche pas la cible.
- Si ça casse : cause vérifiée, correctif, preuve. Pas d'excuse.
```

---

## Comment les utiliser ensemble

| Moment | Prompt | Ce qu'il empêche |
|---|---|---|
| Début de session | **A** | la config inventée, la commande impossible |
| Avant un push | **B** | le script jamais exécuté, le diff inattendu |
| Quand ça casse | **C** | l'excuse à la place de la cause |
| Agent pressé / petit modèle | **D** | les mêmes erreurs, en version minimale |

Les quatre prompts renvoient à `docs/REGLES-DEV.md`, qui contient le détail et
l'incident d'origine de chaque règle. **Si un agent doit lire un seul fichier du
dépôt avant de coder, c'est celui-là.**

---

## Ce qu'un prompt ne peut pas faire

Un prompt ne remplace pas une vérification. Il rend l'agent plus prudent, il ne
le rend pas infaillible. La seule garantie réelle est mécanique :

- un script qui **échoue** au lieu de deviner ;
- un vérificateur qui **nomme** ce qu'il prouve ;
- un diff **relu** avant le commit.

C'est pour cela que le dépôt contient trois vérificateurs et huit scripts
relançables, et pas seulement des consignes.
