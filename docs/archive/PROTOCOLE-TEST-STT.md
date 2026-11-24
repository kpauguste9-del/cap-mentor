# Protocole de test STT — décider avant de coder

> **⚠️ MISE À JOUR DU 2026-11-24 — voir l'ADR 0003.** Le professeur parle
> **français exclusivement**. Les conditions 4 (darija seule) et 5 (mixte
> FR/darija) sont **retirées** : elles testaient une entrée que le produit
> n'accepte plus. Ce document reste valable pour les conditions 1, 2, 3 et 6.
> Le corpus mixte est conservé en §3 comme trace du test qui a motivé l'ADR 0003.

> **Pourquoi ce test existe.** Tout le produit repose sur un transcript juste : les
> métriques, le bilan, la grille pédagogique. Si le STT se trompe, le bilan est
> faux, et **aucun choix d'architecture ne le rattrape**. Les benchmarks publics
> ne mesurent que l'arabe standard ou l'anglais : ils ne disent rien du français
> mélangé au darija par un professeur de Casablanca.
>
> Durée : **une heure** pour la version rapide, une journée pour la version
> complète. Seuils de décision en §5.

---

## 1. Ce qu'il te faut

- Un micro (ton casque ou le micro du portable, mais **le même pour tous les essais**)
- 3 minutes d'enregistrement par condition, en `.wav`
- Accès à Speech Studio : https://speech.microsoft.com/portal

## 2. Les 6 enregistrements

Fais-les **toi-même** en premier (version rapide), puis avec 2 autres enseignants
(version complète). Le but n'est pas de bien parler : c'est de parler comme en
classe.

| # | Condition | Ce que tu dis | Ce que ça teste |
|---|---|---|---|
| 1 | Français standard | une explication de cours, débit normal | la référence, doit être excellente |
| 2 | Français, accent marocain marqué | la même chose, sans te forcer | l'accent ne doit pas dégrader |
| 3 | Français avec hésitations | « alors euh… donc voilà, enfin je veux dire » | les faux départs, nombreuses en vrai |
| 4 | Darija seule | un échange avec un parent | la base |
| 5 | **Mixte FR/darija dans la même phrase** | voir §3 | **le cas décisif** |
| 6 | Salle de classe | mêmes phrases, avec du bruit de fond | les conditions réelles |

## 3. Le corpus qui compte : le mixte

Lis ces phrases à voix haute, sans les préparer. Ce sont de vraies phrases de
professeur, pas des phrases de test.

**Phrase 1**
> « Voilà, votre fils il a 9 de moyenne ce trimestre, et franchement خصني نهدر معاكم على الطريقة اللي كيخدم بها. »

**Phrase 2**
> « أنا ما عنديش مشكل مع النقطة, le problème c'est qu'il ne rend plus ses devoirs. »

**Phrase 3**
> « On a fait un contrôle continu la semaine dernière, و كان صعيب بزاف, mais la moyenne de la classe est restée correcte. »

**Phrase 4**
> « Écoutez, je comprends votre inquiétude, mais il faut aussi que je vous dise que بحال هكذا ما غاديش نوصلو لنتيجة. »

**Phrase 5**
> « Le conseil de classe est prévu le 15 décembre, donc خاصنا نشوفو حل قبل هاد التاريخ. »

Ces cinq phrases contiennent : des chiffres, du vocabulaire scolaire
(« moyenne », « trimestre », « contrôle continu », « conseil de classe »), et
surtout des **basculements de langue au milieu d'une phrase**.

## 4. Comment mesurer

Dans Speech Studio → **Real-time speech to text** → langue `ar-MA` (puis `fr-FR`
en second essai) → uploade ton `.wav` ou parle au micro.

Pour chaque phrase, note trois choses :

| Mesure | Comment la noter |
|---|---|
| **Mots faux** | compte les mots du transcript qui ne correspondent pas à ce que tu as dit |
| **WER approximatif** | `mots faux ÷ mots prononcés` — pas besoin d'être précis à 1 % |
| **Dégâts métier** | les mots-clés sont-ils passés ? (moyenne, trimestre, conseil de classe) |

Et un quatrième point, décisif pour la suite :

| Question | Pourquoi |
|---|---|
| **Langue dominante du transcript** | Si le mélange sort entièrement en arabe standard illisible, ou entièrement en français en perdant le darija, le transcript est inexploitable |

## 5. Les seuils de décision

| WER sur le mixte | Décision |
|---|---|
| **< 10 %** | ✅ La pile tient. On continue avec Azure, on passe à la Mission 02. |
| **10 à 15 %** | ⚠️ Viable, mais il faut prévoir une **correction manuelle du transcript** par le professeur avant le bilan. À intégrer au design. |
| **> 15 %** | ❌ **Stop.** On bascule sur ElevenLabs Scribe v2 avant tout travail d'UX. |

**Test complémentaire obligatoire** : refais les 5 phrases avec la langue
réglée sur `fr-FR`. Si le français est nettement meilleur mais que le darija
disparaît, alors la bonne stratégie est le **routage par langue** (déjà prévue
dans l'ADR 0001) : un modèle par langue, aiguillé par détection.

## 6. Ce qu'on consigne après

Remplis ce tableau et colle-le dans `docs/adr/0002-fournisseurs-vocaux.md` §Suivi :

```
| Condition | WER estimé | Mots métier perdus | Verdict |
|---|---|---|---|
| Français standard      |      %  |                   |         |
| Français accentué      |      %  |                   |         |
| Hésitations            |      %  |                   |         |
| Darija seule           |      %  |                   |         |
| Mixte FR/darija        |      %  |                   |         |
| Bruit de salle         |      %  |                   |         |
| Mixte, réglé fr-FR     |      %  |                   |         |
```

Puis on écrit la décision : **Azure reste / Azure + correction manuelle / bascule
sur Scribe v2**.

---

## 7. Si tu n'as pas le temps maintenant

Le test le plus rapide qui donne 80 % de l'information : **les 5 phrases du §3,
en une seule prise, dans Speech Studio, langue `ar-MA`.** Dix minutes. Si la
transcription est lisible et garde « moyenne » et « trimestre », le pari est
bon. Si tu dois deviner ce que tu as dit, c'est déjà perdu.
