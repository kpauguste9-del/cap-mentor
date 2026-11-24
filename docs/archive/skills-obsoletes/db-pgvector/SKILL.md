---
name: db-pgvector
description: Utiliser quand la tâche touche PostgreSQL, une migration, un index, une recherche full-text, un embedding pgvector, une requête de retrieval hybride, ou une optimisation de requête lente.
---

# PostgreSQL + pgvector : schéma, recherche, performance

## Quand m'utiliser

Migration, index, requête de recherche, embeddings, plan d'exécution. Pour la
stratégie de retrieval métier → `exam-bank-rag`. Pour le squelette de code →
`laravel-modular`.

## Le modèle mental

Une seule base, deux moteurs de recherche côte à côte :

```
items.search_tsv  (tsvector, GIN)   → lexical, exact, rapide, gratuit
items.embedding   (vector, HNSW)    → sémantique, tolérant, coûteux à écrire
```

Le retrieval = **filtres durs SQL d'abord**, puis combinaison des deux scores.
Un `ORDER BY embedding <=> ...` sans `WHERE level = ...` est un bug produit, pas
une optimisation.

## Procédure

### 1. Activer l'extension (une fois)

```php
// migration dédiée, en premier
public function up(): void
{
    DB::statement('CREATE EXTENSION IF NOT EXISTS vector');
    DB::statement('CREATE EXTENSION IF NOT EXISTS pg_trgm');   // fallback Darija
}
```

Sur un hébergement managé, l'extension peut nécessiter une activation côté
console : vérifier avant d'écrire la migration.

### 2. Colonnes et index

```php
Schema::table('items', function (Blueprint $table) {
    $table->vector('embedding', dimensions: 1536)->nullable();
});

// HNSW : meilleur rappel que IVFFlat à volume moyen, pas d'entraînement
DB::statement('CREATE INDEX items_embedding_idx ON items USING hnsw (embedding vector_cosine_ops) WITH (m = 16, ef_construction = 64)');

DB::statement("CREATE INDEX items_search_idx ON items USING gin(search_tsv)");
$table->index(['level', 'discipline', 'chapter']);   // filtres durs
```

Choisir **la dimension une fois pour toutes** : en changer impose de tout
re-embedder. Documenter le modèle d'embedding utilisé dans `AiCore` et sa
version, sinon des vecteurs incompatibles cohabiteront silencieusement.

### 3. `search_tsv` généré

```php
DB::statement("
  ALTER TABLE items
  ADD COLUMN search_tsv tsvector
  GENERATED ALWAYS AS (
    setweight(to_tsvector('french', coalesce(statement_md,'')), 'A') ||
    setweight(to_tsvector('simple', coalesce(statement_ar,'')), 'B')
  ) STORED
");
```

Vérifier que les configurations de langue existent (`SELECT cfgname FROM
pg_ts_config;`). `arabic` n'est pas toujours présent ; `simple` est un repli
acceptable pour l'arabe (pas de stemming, mais pas d'erreur).

### 4. Requête hybride correcte

```sql
WITH candidates AS (
  SELECT id, 1 - (embedding <=> :vec) AS semantic,
         ts_rank(search_tsv, websearch_to_tsquery('french', :q)) AS lexical
  FROM items
  WHERE validation_status = 'approved'
    AND level = :level
    AND discipline = :discipline
    AND chapter = ANY(:chapters)
)
SELECT id, (0.6 * semantic + 0.4 * lexical) AS score
FROM candidates
ORDER BY score DESC
LIMIT :k;
```

- `<=>` = distance cosinus ; les vecteurs doivent être normalisés côté
  application (ou accepter la distance, mais rester cohérent partout).
- Pondération 0,6/0,4 : point de départ ; l'ajuster **avec des évals**, pas à
  l'intuition.
- Ne jamais faire `LIMIT k` avant les filtres.

### 5. Vérifier le plan

```sql
EXPLAIN (ANALYZE, BUFFERS) <requête>;
```

- HNSW utilisé ? (sinon `SET hnsw.ef_search = 100;` ou index absent)
- `Rows Removed by Filter` élevé → filtres mal placés ou index manquant.
- Seq scan sur une table de > 50k items → index `(level, discipline, chapter)`.

### 6. Migrations

- Réversibles : `down()` teste la suppression d'index et de colonnes.
- Une migration déjà déployée ne se modifie **pas** : en créer une nouvelle.
- Ajout de colonne `NOT NULL` sur une table peuplée → colonne nullable, backfill
  en job, puis contrainte dans une migration séparée. Jamais de verrou long.
- Créer les index en `CONCURRENTLY` sur une table vivante (hors transaction,
  `Algorithm::Concurrently` avec Laravel).

### 7. Conventions

- `bigint` interne + `public_id` (ulid) exposé.
- `created_at`/`updated_at` partout ; `deleted_at` si soft delete.
- Tout index est justifié par une requête réelle, en commentaire de migration.
- Types : `numeric(4,3)` pour un taux (mastery), jamais `float` pour un score
  qui doit être comparable et auditable.

## Pièges connus

1. **Changer la dimension d'embedding en cours de route.** Nécessite une colonne
   de version (`embedding_model`) et un backfill. Prévoir dès le départ.
2. **Index HNSW créé mais jamais utilisé.** Un `ORDER BY` avec un `WHERE` sur une
   colonne non indexée fait basculer le plan en seq scan.
3. **`vector` en `jsonb`.** Perte totale de l'index et des performances. Type
   `vector` natif.
4. **Filtres dans l'application après le top-k.** Résultat vide pour l'élève,
   silencieusement.
5. **Darija non gérée par le full-text.** Ajouter `pg_trgm` + similarité en
   complément, ou normaliser l'entrée. Ne pas prétendre que `french` couvre la
   Darija.
6. **`ALTER TABLE ... ADD COLUMN NOT NULL DEFAULT`** sur une grosse table en
   production (verrou). Colonne nullable + backfill.
7. **Oublier `retention` et purge** sur `llm_traces` et `session_turns` : volume
   et obligations légales.

## Checklist avant de rendre

- [ ] Extension `vector` (et `pg_trgm` si Darija) activée par migration.
- [ ] Dimension d'embedding fixée et documentée ; colonne de version de modèle.
- [ ] Index HNSW + GIN + composite présents et utilisés (EXPLAIN vérifié).
- [ ] Requête : filtres durs avant similarité, pondération explicite.
- [ ] Migration réversible, index `CONCURRENTLY` si table vivante.
- [ ] Aucun `NOT NULL` bloquant sur une table peuplée sans backfill.
- [ ] Test avec un volume réaliste (pas 10 lignes).
- [ ] Purge/rétention définie pour les tables qui grossissent.
