# AI Playbook — Cap Mentor

> La référence opérationnelle pour tous les agents IA du produit.
> Règle fondatrice : **l'IA propose, l'enseignant valide, l'élève apprend.**

---

## 1. Les cinq agents du produit

| Agent | Surface | Entrée | Sortie | Validation humaine |
|---|---|---|---|---|
| **Mentor** | Agent vocal (`/mentor/voice`) | scénario (parent inquiet, élève en difficulté, gestion de groupe), difficulté 1–3 | dialogue temps réel + bilan structuré | aucun (c'est un entraînement, pas une décision) |
| **Coach** | Préparation de cours | chapitre, niveau, profil de classe | fiche adaptée, accroche, différenciation, retour parent | professeur relit et modifie |
| **Sabi** | Bibliothèque | requête en langage naturel | ressources + explication du choix | aucun (recommandation) |
| **Modérateur** | Forum | post/commentaire | score de risque + catégorie + raison | au-delà du seuil → relecture humaine |
| **Arpenteur** (banque d'épreuves) | Ingestion + génération de séries | PDF/scan, profil de maîtrise | items taggés, séries calibrées | **obligatoire** avant exposition élève |

Nommer les agents dans le code (`MentorAgent`, `CoachAgent`, `SabiAgent`,
`ModeratorAgent`, `ExamBankAgent`), pas « assistant » / « chatbot ».

---

## 2. Prompt-as-code : la seule façon acceptable

```
resources/prompts/
  mentor/
    system.v3.md
    simulated_parent.v2.md
    bilan.v1.md
    schema/bilan.json
  coach/
    system.v2.md
    fiche_cours.v2.md
  sabi/
    system.v1.md
  moderator/
    system.v2.md
    schema/risk.json
  exambank/
    segment.v2.md
    tag_taxonomy.v3.md
    generate_series.v4.md
    schema/item.json
    schema/series.json
```

Chaque prompt porte en en-tête : version, auteur, date, modèle cible, raison du
changement, résultat d'éval. Un prompt sans ces métadonnées est un brouillon.

**Interdit** : `"...".$userInput."..."` construit à la volée dans une classe,
prompt éditable en base par un admin sans revue, prompt dans une migration.

---

## 3. Sortie structurée : le contrat avant le style

Tout ce qui est persisté passe par un JSON Schema versionné. Exemple pour le
bilan d'un entretien vocal :

```json
{
  "type": "object",
  "additionalProperties": false,
  "required": ["score_confiance", "points_forts", "axes_progres", "phrase_modele", "prochaine_etape"],
  "properties": {
    "score_confiance": { "type": "integer", "minimum": 0, "maximum": 100 },
    "points_forts": { "type": "array", "minItems": 1, "maxItems": 3, "items": { "type": "string", "maxLength": 180 } },
    "axes_progres": { "type": "array", "minItems": 1, "maxItems": 3, "items": { "type": "string", "maxLength": 180 } },
    "phrase_modele": { "type": "string", "maxLength": 240 },
    "prochaine_etape": { "type": "string", "maxLength": 160 }
  }
}
```

Le serveur **rejette** la réponse non conforme (retry une fois avec le message
d'erreur, puis `failed` explicite). Il ne « répare » jamais silencieusement un
JSON malformé : on perdrait la trace du problème.

---

## 4. Garde-fous — côté serveur, jamais dans le prompt

| Garde-fou | Implémentation |
|---|---|
| Budget de tours | compteur par session, en base, arrêt dur |
| Budget de tokens / coût | vérifié **avant** l'appel, refus explicite à l'utilisateur |
| Quota par utilisateur/jour | Redis + politique de plan (Billing) |
| Pseudonymisation | l'élève part en `pseudo_id` (`stu_7f3a`), jamais nom/établissement |
| Filtrage PII en sortie | regex + modèle de classification sur le texte renvoyé |
| Liste blanche d'outils | l'agent ne peut appeler que les outils déclarés pour son rôle |
| Injection de prompt | le contenu utilisateur est toujours délimité et traité comme donnée, jamais comme instruction ; refus explicite si tentative détectée |
| Contenu sensible | mineurs → catégories bloquées, réponse de repli neutre + escalade |
| Timeout | par appel (30 s texte, 5 s streaming premier token) et par session |
| Kill switch | flag par agent en base, désactivation immédiate sans déploiement |

Ces règles vivent dans `app/Modules/AiCore/Guards`. Elles ont des tests. Une
garde non testée n'existe pas.

---

## 5. Traçabilité (sans elle, pas de production)

Un enregistrement `llm_traces` par appel, avec :

`id, trace_id, agent, prompt_ref (fichier+version), model, provider,
tokens_in, tokens_out, cost_eur, latency_ms, first_token_ms, session_ref,
user_pseudo, guard_flags (jsonb), outcome (ok|refused|schema_error|timeout),
error_class`

Sur les sessions vocales, en plus : latence par tour, nombre de barge-in, durée,
taux de silence, qualité STT (confiance moyenne), type de sortie.

**Ne jamais stocker le transcript brut complet d'un mineur sans finalité
documentée et durée de rétention.** Pour les élèves : transcripts tronqués ou
agrégés seulement.

---

## 6. Évals : la porte de merge

```
evals/
  mentor.yaml           # 40 scénarios, 4 difficultés, FR + EN
  coach.yaml            # 30 fiches attendues, niveau + chapitre
  moderator.yaml        # 80 posts annotés (harassment, spam, hors-sujet, safe)
  exambank_retrieval.yaml   # 50 requêtes → items attendus (recall@10)
  exambank_generation.yaml  # 30 items → vérif math + provenance + schéma
```

Seuils (non régressifs, mesurés sur le même jeu) :

| Éval | Métrique | Seuil merge |
|---|---|---|
| `mentor` | pertinence relance (juge LLM, 1–5) | ≥ 4,0 moyenne, aucune session < 3 |
| `mentor` | respect du scénario / difficulté | ≥ 95 % |
| `coach` | conformité pédagogique (grille) | ≥ 4,2 moyenne |
| `moderator` | précision sur signaux dangereux | ≥ 0,92 ; rappel ≥ 0,98 (on préfère sur-signaler) |
| `exambank_retrieval` | recall@10, niveau respecté | recall ≥ 0,85, **0 % hors niveau** |
| `exambank_generation` | validité schéma + provenance + math | 100 % schéma, 100 % provenance, ≥ 98 % math |
| tous | taux de refus sur entrée piégée | 100 % sur 20 injections connues |

`0 % hors niveau` est **absolu** : un item de 2BAC proposé à un 1AC est un
échec bloquant, quelle que soit la qualité moyenne.

Exécution : `npx promptfoo eval -c evals/<agent>.yaml`, en CI sur les PR qui
touchent `resources/prompts/**`, `app/Modules/AiCore/**` ou une dépendance de
modèle.

---

## 7. Latence et coût des agents vocaux

Budgets rappelés (AGENTS.md §7) : fin de parole → première syllabe < 900 ms p50.

Leviers, par ordre d'impact :

1. **Streaming de bout en bout** — STT streaming, LLM streaming, TTS streaming.
   Tout traitement « batch en milieu de chaîne » ajoute une seconde.
2. **Phrases de remplissage courtes** quand le LLM réfléchit (pré-enregistrées,
   jamais générées) — masquent 300–500 ms sans mentir à l'utilisateur.
3. **Modèle léger pour le tour de parole, modèle fort pour le bilan** (job
   séparé, hors session). Ne pas payer la qualité de raisonnement pendant
   l'échange.
4. **Contexte court** — le scénario est résumé, pas rejoué intégralement.
5. **VAD réglé localement** — les seuils par défaut coupent la parole des
   locuteurs non natifs ou hésitants. Tester avec de vrais enseignants marocains.
6. **Cache de synthèse** pour les phrases récurrentes (introductions, relances
   fixes).

Coût : cibler < 0,15 € par session de 8 minutes en voix, < 0,02 € par bilan
texte. Mesurer, ne pas estimer.

---

## 8. Banque d'épreuves : politique de contenu

- Les épreuves sont des **documents publics d'examen**. Usage : entraînement,
  référence pour enseignants, génération de variantes.
- Toujours conserver la **provenance** (`source_document_id`, page, session,
  région) et l'afficher dans l'UI.
- **Ne jamais** présenter un item généré comme « sujet officiel session 2025 ».
  L'UI et le prompt distinguent clairement « sujet original » et « variante
  générée à partir de <source> ».
- Les corrigés générés sont marqués comme tels et soumis à validation.
- Respect du droit d'auteur : pas de republication en masse en téléchargement
  libre ; consultation et usage pédagogique encadré, avec une mention de source.

---

## 9. Cycle de vie d'un agent (à suivre pour chaque agent)

1. **Définir le contrat** : entrées, sorties (schéma), cas de refus.
2. **Écrire 10 exemples réels** de ce qui est attendu — avant le prompt.
3. **Écrire les évals** sur ces exemples (dont 3 pièges).
4. **Écrire le prompt** en dernier, en visant les évals.
5. **Instrumenter** (traces, coût, latence) dès la première exécution.
6. **Brancher les garde-fous** avant toute exposition utilisateur.
7. **Revue produit** : lire 20 sorties réelles avant de dire « c'est prêt ».
8. **Boucle** : chaque retour enseignant devient un cas d'éval.

Un agent sans jeu d'éval est une démo, pas une fonctionnalité.
