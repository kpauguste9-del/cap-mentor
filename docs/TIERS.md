# Les paliers de simulation — document de référence

> **Statut : source de vérité.** Ce document fixe le contenu des paliers.
> Le mécanisme est décrit dans la skill `simulation-tiers` ; le contenu est ici.
> Codex lit ce fichier en Phase B (schéma) et en Phase F (seeds).
>
> **Version : 0.1 — 2026-11-23.** Les libellés des paliers 2, 3 et 4 sont des
> propositions. Les paliers 1 et 2 sont calés. À compléter avec les retours
> réels des professeurs du vivier.

---

## 1. Le principe, en une phrase

**Le professeur est l'apprenant.** Il n'y a pas d'élève apprenant dans la
simulation. On entraîne un enseignant à affronter des interlocuteurs difficiles
— un parent qui conteste, un principal qui recadre, une réunion qui dérape —
pour qu'il ait déjà vécu la scène avant qu'elle se produise pour de vrai.

La difficulté n'est pas un curseur de 1 à 5 sur un dialogue. C'est le **nombre
d'interlocuteurs simultanés** que le professeur doit tenir, et leur résistance.

```
Palier 1 : une personne parle
Palier 2 : deux personnes se répondent
Palier 3 : un petit groupe
Palier 4 : plusieurs fronts en même temps
```

## 2. L'accès — pas de déblocage

Le professeur accède à **tous** les paliers dès le départ. Il choisit sa
difficulté. Un professionnel n'a pas à mériter son niveau.

Ce qui existe à la place :

- un **ordre conseillé** (`sort_order`) ;
- un **conseil d'affichage** (« le palier 3 se joue plus sereinement après le
  2 »), tiré de `recommended_after` ;
- la **répétition libre** : rejouer le même scénario autant de fois qu'il veut,
  et comparer deux bilans. C'est le vrai moteur de progression, hérité de
  Yoodli : *rehearse → reflect → repeat with one change*.

Aucune Policy de blocage, aucun 403, aucun score seuil obligatoire.

## 3. Les quatre paliers

| Palier | Interlocuteurs | Ce que le professeur doit tenir | Critère de réussite dominant |
|---|---|---|---|
| **1** | 1 personne | Un interlocuteur seul, mais qui insiste. Aucune distraction possible : toute la difficulté est dans la teneur de l'échange. | Accueillir l'émotion avant les faits |
| **2** | 2 personnes qui se répondent | Gérer l'alternance, ne pas se laisser couper, et surtout : ne pas répondre à l'un en ignorant l'autre. | Tenir les deux, sans en sacrifier un |
| **3** | 3 à 5 personnes | La salle. Plusieurs sources de tension, des silences à occuper, un groupe qui se coalise. | Structurer sans perdre le fil |
| **4** | Plusieurs fronts | Deux contextes simultanés (ex. la classe + un parent qui relance), avec des enjeux contradictoires. | Prioriser et arbitrer à voix haute |

**Ce qui change d'un palier à l'autre, en base :**

| Colonne | Palier 1 | Palier 2 | Palier 3 | Palier 4 |
|---|---|---|---|---|
| `persona_keys` | 1 clé | 2 clés | 3 à 5 clés | 2+ groupes |
| `resistance` | 2–3 | 3 | 3–4 | 4–5 |
| `interruptions` | non | oui | oui | oui |
| `time_budget_s` | 180 | 300 | 420 | 600 |

> Ces valeurs sont un **point de départ**, pas une vérité pédagogique. Elles se
> règlent par seed, sans redéploiement — c'est tout l'intérêt du modèle en
> données.

## 4. Ce que le vivier apporte

La progression n'est pas conçue en chambre : elle se cale sur **les retours déjà
reçus des professeurs du vivier**. Concrètement :

- quelles situations reviennent le plus souvent dans leurs retours ;
- à quel palier ils se sentent le plus en difficulté ;
- quel ordre ils recommandent eux-mêmes.

Ces retours alimentent `sort_order` et `recommended_after`. **Ils ne créent pas
de verrou.** Un professeur débutant qui veut commencer au palier 3 peut le faire.

## 5. Ce qui n'est pas dans la simulation

- **Pas d'élève apprenant.** Un élève peut être un *persona* (un élève qui
  décroche, un camarade moqueur), jamais l'apprenant.
- **Pas de progression d'élève ici.** Les progrès réels des élèves alimentent la
  **boucle B** (préparation de l'épreuve et de la fiche de cours), qui est une
  autre partie du produit. Ne pas mélanger les deux boucles dans le code.

## 6. Ce que Codex doit semer (Phase F)

Trois scénarios, **quatre paliers chacun** (et non trois comme écrit
initialement). Les paliers 3 et 4 demandent un travail de rédaction
supplémentaire : les personas de groupe et les situations à plusieurs fronts
sont plus longues à écrire correctement.

1. **Première rencontre avec un parent inquiet**
   - P1 : le père, anxieux, seul
   - P2 : le père + la mère, qui ne disent pas la même chose
   - P3 : les deux parents + un grand frère qui a son mot à dire
   - P4 : les parents en rendez-vous + la classe qui attend, à quelques minutes
2. **Un élève qui n'ose plus participer**
   - P1 : l'élève, replié
   - P2 : l'élève + un camarade moqueur
   - P3 : un petit groupe d'élèves, dont un qui prend la parole pour tous
   - P4 : le groupe + le professeur principal qui veut des comptes
3. **Annoncer un mauvais résultat**
   - P1 : le père, déçu
   - P2 : le père + l'élève, qui se défend
   - P3 : les parents + la direction
   - P4 : la direction + un parent qui conteste la note publiquement

Textes en français, ton juste, réalistes. **Aucune personne réelle.**

## 7. À compléter (ouvert)

- [ ] Valider les libellés des paliers 3 et 4.
- [ ] Confirmer la résistance (1–5) attendue par palier.
- [ ] Récupérer les retours du vivier pour `sort_order`.
- [ ] Décider si un palier 5 est nécessaire pour les cas extrêmes.

## 8. Quatre personas, six voix (une seule clé API)

Les voix sont un **catalogue global** : une clé API ne limite pas le nombre de
voix disponibles. Une deuxième clé n'ajoute que du quota (et ne sert à rien).

Six voix maghrébines couvrent quatre paliers, sans second compte :

| Voix | Locale | Genre | Persona type |
|---|---|---|---|
| `ar-MA-MounaNeural` | Maroc | F | la mère, la professeure |
| `ar-MA-JamalNeural` | Maroc | H | le père, le principal |
| `ar-DZ-AminaNeural` | Algérie | F | la tante, la collègue |
| `ar-DZ-IsmaelNeural` | Algérie | H | l'oncle, le grand frère |
| `ar-TN-ReemNeural` | Tunisie | F | la direction adjointe |
| `ar-LY-OmarNeural` | Libye | H | un parent d'élève |

**Règle d'honnêteté :** seules `ar-MA` sont réellement marocaines. Les autres
locales ne sont attribuées qu'à des personas qui peuvent légitimement ne pas être
de Casablanca. Jamais à « la mère » d'un élève local.

Démultiplication par SSML (`style`, `role` jeune/âgé, `rate`, `pitch`) : six voix
donnent une quinzaine de timbres crédibles.
Voir `docs/adr/0002-fournisseurs-vocaux.md`.

## 9. Combien de personnes par palier

| Palier | Personas simultanées | Voix distinctes nécessaires |
|---|---|---|
| 1 | 1 | 1 |
| 2 | 2 | 2 |
| 3 | 3 à 5 | 3 à 5 |
| 4 | 2+ fronts | 2 à 4 (une persona peut revenir sur deux fronts) |

**Une seule persona parle à la fois** : le nombre de voix distinctes nécessaires
égale le nombre de personas, jamais plus. C'est ce qui rend six voix suffisantes.

## 10. Langue des interlocuteurs et du professeur

| Qui | Langue | Pourquoi |
|---|---|---|
| **Le professeur** | **français exclusivement** | règle produit, annoncée à l'utilisateur (ADR 0003) |
| **Les personas** | français, darija, ou mélange | c'est du TTS, aucune contrainte de reconnaissance |

Un parent peut lâcher une phrase en darija, un élève répondre par un mot
d'arabe : c'est ce qui rend la simulation crédible. Le professeur, lui, répond
en français — c'est la compétence qu'on entraîne, et celle qu'il doit tenir en
rendez-vous réel.

**Critère de grille à ajouter :** le professeur reformule-t-il en français ce
qu'un interlocuteur a dit en darija ? C'est une compétence mesurable.
