---
name: exam-bank-rag
description: Utiliser quand la tâche touche l'ingestion d'épreuves marocaines (PDF, scan, OCR), la segmentation d'exercices, la taxonomie (niveau, filière, chapitre, compétence), les formules LaTeX, le retrieval hybride ou la provenance des items.
---

# Banque d'épreuves : ingestion, taxonomie, retrieval

## Quand m'utiliser

Upload d'examen, OCR, découpage en exercices, tags taxonomiques, embeddings,
recherche d'items, correction/validation. Pour générer une série à partir du
retrieval → voir `adaptive-mastery`. Pour les prompts de génération → aussi
`llm-agent-tools`.

## Le modèle mental

```
DOCUMENT → (brut, provenance) → EXAMS → ITEMS → (tag, embedding, statut)
                                    ↓
                          validation humaine obligatoire
                                    ↓
                   retrieval filtré → génération ancrée
```

**Quatre étages strictement séparés.** Ne jamais fusionner ingestion et
génération : lorsqu'elles sont couplées, on ne sait plus si un mauvais exercice
vient d'un mauvais OCR, d'un mauvais tag ou d'un mauvais prompt.

## Étage A — Ingestion

### A1. Réception

```php
final class ValidateExamUploadJob implements ShouldQueue
{
    public function handle(): void
    {
        // magic bytes (pas l'extension), taille, sha256 → doublon ?
        // stockage privé, chemin non devinable
        // status = uploaded, puis ExtractTextJob
    }
}
```

- Un PDF identique déjà présent : ne pas réingérer, attacher le nouveau document
  comme doublon et le signaler.
- Un scan photographié (téléphone, incliné) est le cas **normal** au Maroc, pas
  l'exception. Prévoir la déformation et le contraste faible.

### A2. Extraction

Ordre des tentatives, du moins coûteux au plus coûteux :

1. **Couche texte native** (`pdftotext`/`unpdf`) — si le PDF a du texte, c'est
   gratuit et fiable.
2. **OCR** si pages image ou couche texte vide/absurde. Arabe + français sur la
   même page : détecter la langue par bloc, pas par page.
3. **Score de confiance par page.** Sous le seuil → `needs_human_ocr_review`,
   jamais d'ingestion silencieuse.

```php
$page->ocr_confidence // 0..1
if ($page->ocr_confidence < 0.80) {
    $this->flagForReview($page, reason: 'ocr_low_confidence');
}
```

### A3. Segmentation

Détecter les exercices : numérotation (`Exercice 1`, `تمرين 1`), barème
(`(3 pts)`, `(3 ن)`), sauts de page, titres de parties. Résultat : liste
d'`items` avec `page_from`, `page_to`, `position`, `statement_md`.

Pièges réels :
- Un exercice à cheval sur deux pages, avec une figure au milieu.
- Des points indiqués en fin d'énoncé, parfois en chiffres arabes (
  `٣`), parfois en chiffres européens.
- Des en-têtes/pieds de page répétés à supprimer (nom de l'académie, page x/y).

**Ne pas supprimer une figure sans la conserver** : extraire l'image et
l'attacher à l'item (`asset_path`). Un exercice de géométrie sans sa figure est
inutilisable.

### A4. Mathématiques

- Convertir vers **LaTeX canonique** et stocker `statement_latex`.
- Rendre côté client en KaTeX (jamais une image seule : accessibilité, copie,
  recherche).
- Les scans dégradent la reconnaissance des formules : marquer les items à
  formule non reconnue pour relecture. Ne jamais « deviner » un exposant.

### A5. Taxonomie

Tags obligatoires : `level` (1AC…2BAC), `stream`, `discipline`, `chapter`,
`competencies[]`, `exam_kind` (local/régional/national/contrôle), `session_year`,
`region`. Les nœuds vivent dans `taxonomy_nodes` (arbre, codes stables), jamais
en texte libre : sinon les filtres deviennent incohérents.

Un item sans `level` + `discipline` + `chapter` ne peut pas être publié.

### A6. Statut

Tout arrive en `validation_status = pending`. L'écran de validation enseignant
affiche : l'énoncé extrait, **l'image de la page source côte à côte**, les tags
proposés, et un bouton par tag pour corriger. C'est le point de contrôle qualité
du produit — le soigner plus que le reste.

## Étage B — Retrieval hybride

```sql
-- Filtres durs d'abord, similarité ensuite. Jamais l'inverse.
WITH filtered AS (
  SELECT i.id, i.statement_md, i.difficulty, i.chapter,
         1 - (i.embedding <=> :query_vec) AS semantic,
         ts_rank(i.search_tsv, websearch_to_tsquery('french', :q)) AS lexical
  FROM items i
  WHERE i.validation_status = 'approved'
    AND i.level = :level
    AND i.discipline = :discipline
    AND i.chapter = ANY(:chapters)
)
SELECT *, (0.6 * semantic + 0.4 * lexical) AS score
FROM filtered
ORDER BY score DESC
LIMIT :k;
```

Règles :

1. **Filtres durs avant** la similarité (level, discipline, chapter, statut).
2. **Hybride** (lexical + sémantique) : un élève qui tape « équations » doit
   trouver les items dont le mot n'apparaît pas littéralement.
3. **Jamais** d'item `pending` ou `rejected` dans un retrieval élève.
4. Index : HNSW (`m=16, ef_construction=64`) sur l'embedding, GIN sur `search_tsv`,
   btree `(level, discipline, chapter)`.
5. Vérifier le plan avec `EXPLAIN (ANALYZE, BUFFERS)` : un HNSW mal configuré
   dérive en seq scan silencieux.

## Étage C — Génération ancrée (le contrat anti-hallucination)

Le LLM **ne génère jamais un exercice ex nihilo**. Il adapte des items retrieved.

```json
{
  "derived_from_item_id": 1234,
  "statement_latex": "...",
  "difficulty": 3,
  "solution_latex": "...",
  "target_competency": "eq_first_degree",
  "changes": ["difficulty_raised", "numbers_changed"]
}
```

Contrôles serveur, dans cet ordre :

1. `derived_from_item_id` existe et est `approved`.
2. L'item source appartient au même `level` / `chapter`.
3. Le schéma est conforme.
4. **Vérification mathématique** : résoudre avec `sympy` et comparer à
   `solution_latex`. En cas d'écart → rejet, pas de publication.
5. `validation_status = pending`, validé par un enseignant.

Un item généré sans source vérifiée est un **rejet à l'insertion**, pas un
avertissement.

## Pièges connus

1. **Ingérer sans provenance.** Impossible ensuite de dire d'où vient un exercice
   — et impossible de le corriger. `source_document_id`, `page`, `session` sont
   obligatoires.
2. **Faire confiance à l'OCR.** Les scans marocains ont des scores très variables.
   Seuils + relecture humaine.
3. **Un seul embedding pour un item multi-questions.** Un item avec 4 questions
   se retrouve mal classé. Embedder l'énoncé principal ; les questions gardent le
   lien par `item_id`.
4. **Filtres appliqués après le top-k.** On récupère 10 items de 2BAC pour un
   élève de 1AC puis on filtre → 0 résultat. Filtrer **avant**.
5. **Confondre « difficulté » et « niveau ».** La difficulté (1–5) est une
   propriété de l'item, indépendante du niveau scolaire. Deux axes distincts.
6. **Prompts qui listent les chapitres en dur.** Ils se désynchronisent de la
   taxonomie. Le prompt reçoit les tags depuis la base.
7. **Chiffres arabes indiens** (`٣`) non normalisés → recherche et barèmes faux.
   Normaliser à l'ingestion, conserver l'original en `raw_text`.

## Checklist avant de rendre

- [ ] Toute ingestion écrit `source_document_id` + page + session + région.
- [ ] Confiance OCR calculée et seuil de relecture appliqué.
- [ ] LaTeX stocké, figure conservée, chiffres normalisés.
- [ ] Tags via `taxonomy_nodes` (codes stables), pas de texte libre.
- [ ] Retrieval : filtres avant similarité, hybride, `approved` seulement.
- [ ] Plan SQL vérifié avec `EXPLAIN`.
- [ ] Génération : provenance obligatoire + vérif mathématique + `pending`.
- [ ] Éval `exambank_retrieval` : recall@10 ≥ 0,85 et **0 % hors niveau**.
- [ ] Test : un item `pending` n'apparaît jamais côté élève.
