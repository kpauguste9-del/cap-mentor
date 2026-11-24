# ADR 0003 — Le professeur parle français, exclusivement

- **Date** : 2026-11-24
- **Statut** : acceptée
- **Décideur** : fondateur Cap Mentor
- **Corrige** : ADR 0002 §stratégie STT — le darija n'est plus un cas à traiter
- **Impacte** : `MentorVoice`, les scénarios, l'onboarding, la grille

---

## Contexte

Deux tests réels ont échoué :

1. **Azure `ar-MA`** sur une phrase mixte français/darija → « Falla fort. Fish.
   And of the moyenne ». Cause documentée : les locales arabes d'Azure sont
   bilingues **arabe + anglais**, pas arabe + français.
2. **Gemini** sur le même corpus → échec également.

Les données publiques expliquent ces échecs : sur de l'arabe dialectal en parole
spontanée, **le meilleur modèle du marché est à ~53 % de WER**. Il n'existe
aujourd'hui **aucune API** qui transcrive correctement du français mélangé au
darija en temps réel.

Poursuivre sur ce terrain, c'était chercher un composant qui n'existe pas.

## Décision

**Le professeur s'exprime en français, exclusivement.** C'est une règle du
produit, annoncée à l'utilisateur, pas une limitation technique subie.

### Pourquoi cette décision est solide, pas un renoncement

- **Le STT ne transcrit que le professeur.** Les personas, elles, sont générées
  par TTS : leur darija ne dépend d'aucun moteur de reconnaissance. On perd donc
  zéro capacité sur la simulation.
- **Le public visé est francophone.** Les enseignants de l'entreprise sont à
  **C1 minimum**. Parler français en rendez-vous parent est leur pratique
  professionnelle réelle, pas une contrainte artificielle.
- **C'est réaliste.** Un rendez-vous avec un parent à Casablanca se tient en
  français. Le professeur qu'on entraîne doit savoir le tenir.
- **Le problème devient un non-problème.** Le STT français avec liste
  d'expressions métier est un cas maîtrisé, pas une recherche.

### Ce que ça n'interdit pas

Le professeur peut **comprendre** le darija : les personas peuvent en parler, et
le TTS le restitue. Un parent qui glisse une phrase en darija, un élève qui
répond par un mot d'arabe : c'est du contenu **produit**, pas du contenu à
transcrire. La simulation reste crédible et ancrée dans le réel.

Ce qui est exclu : que **le professeur réponde en darija** dans l'exercice.

## Conséquences

### Sur le STT

- Fournisseur : **Azure STT `fr-FR`** (déjà en place, même clé, même facture).
- **Liste d'expressions obligatoire**, alimentée par le vocabulaire du scénario :
  `moyenne, trimestre, bulletin, conseil de classe, contrôle continu, devoirs,
  redoublement, orientation, 2AC, 1AC, bac, note, absences`. Le test a prouvé
  que ce champ est décisif : c'est le seul mécanisme qui a sauvé un mot.
- Test de validation : le protocole `docs/PROTOCOLE-TEST-STT.md`, **conditions 1,
  2, 3 et 6 uniquement** (français standard, accentué, hésitations, bruit).
  Les conditions darija (4 et 5) sont **retirées** : elles ne concernent plus le
  produit.
- Seuils inchangés : < 10 % excellent, 10–15 % viable avec correction, > 15 %
  stop. Mais on peut désormais les attendre.

### Sur le TTS

**Inchangé.** Azure `ar-MA` (Mouna, Jamal) reste validé, et les personas DZ/TN/LY
aussi. Les interlocuteurs simulés peuvent parler darija, français, ou les deux.

### Sur le produit

- **Onboarding** : annoncer la règle dès le premier écran. Formulation suggérée :
  *« Cet exercice se déroule en français. Vos interlocuteurs peuvent employer
  quelques mots d'arabe, comme dans la réalité — vous, vous répondez en
  français. »*
- **Grille pédagogique** : ajouter un critère observable — *le professeur
  reformule-t-il en français ce qu'un interlocuteur a dit en darija ?* C'est une
  compétence professionnelle réelle, et elle est mesurable.
- **Scénarios** : les personas peuvent être darijophones. Aucune restriction.

### Sur la conformité

Les enregistrements du professeur partent chez Azure en `fr-FR`, région
`France Central`. Données françaises, professeurs marocains : la question loi
09-08 reste à traiter (consentement + région), mais elle est simplifiée — plus
de mélange de langues dans un même enregistrement.

## Ce qui est définitivement abandonné

- Tout travail sur un STT darija **temps réel**. Les modèles darija existants
  (MDVC 9 %, Atlasia moulsot) restent monolingues darija et non temps réel : ils
  ne servent pas ce produit.
- Le routage par langue **français/darija** côté STT. Inutile dès lors que
  l'entrée est monolingue française.
- Le protocole de test darija comme condition de lancement.

## Suivi

- **Métrique** : WER sur français marocain accentué, conditions 1-2-3-6.
- **Test à faire** : 3 minutes, le professeur parle naturellement en français
  avec son accent, vocabulaire scolaire. Si < 10 %, la Mission 02 est débloquée.
- **À rouvrir si** : un moteur darija temps réel et code-switching devient
  disponible **et** que le fondateur veut ouvrir les scénarios en darija.
