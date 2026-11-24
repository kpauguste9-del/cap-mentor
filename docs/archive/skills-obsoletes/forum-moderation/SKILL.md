---
name: forum-moderation
description: Utiliser quand la tâche touche le forum, les catégories, les threads, les posts, les réactions, la recherche full-text, la diffusion Reverb, la présence en ligne, le signalement ou la modération automatique.
---

# Forum de la communauté (Community)

## Quand m'utiliser

Threads, posts, réponses, notifications temps réel, présence, recherche,
modération, réputation, anti-spam. Pour la room vidéo → `realtime-livekit`.

## Le modèle mental

```
Post écrit → validation → persistance → event de domaine
                                        ├─ diffusion Reverb (payload minimal)
                                        ├─ score de modération (job)
                                        └─ réputation / badges (job nocturne)
```

Un post est **visible immédiatement** ; la modération automatique peut le passer
en `pending_review` **avant** affichage aux autres, mais jamais le supprimer
silencieusement.

## Procédure

### 1. Catégories

`discipline × level × region` + une catégorie « Nouveaux profs » et une
« Cas du terrain ». Les catégories sont des données (`categories`), pas des
routes en dur : un admin doit pouvoir en créer sans déploiement.

### 2. Création de thread

```php
final class CreateThreadAction
{
    public function __invoke(CreateThreadData $data, User $author): Thread
    {
        $thread = DB::transaction(fn () => Thread::create([...]));

        ThreadCreated::dispatch($thread);   // après la transaction

        return $thread;
    }
}
```

Squelette, titre, catégorie : les 3 champs qui déterminent la qualité d'un
forum. Le titre est validé (longueur, pas de MAJUSCULES intégrales, pas
d'emoji spam), et une suggestion de catégorie peut être proposée.

### 3. Recherche full-text (PostgreSQL)

```sql
ALTER TABLE threads
  ADD COLUMN search_tsv tsvector
  GENERATED ALWAYS AS (
    setweight(to_tsvector('french', coalesce(title,'')), 'A') ||
    setweight(to_tsvector('french', coalesce(body_md,'')), 'B')
  ) STORED;

CREATE INDEX threads_search_idx ON threads USING gin(search_tsv);
```

- Configuration `french` pour le FR ; `arabic` (ou `simple` si indisponible)
  pour l'AR — vérifier la disponibilité de la configuration dans l'image PG.
- Le Darija translittérée n'est pas bien couverte : prévoir une normalisation
  légère (accents, « 9 »/« q », « kh ») ou un fallback trigramme (`pg_trgm`)
  plutôt que d'espérer que le full-text suffise.
- Pas d'Elasticsearch au démarrage : complexité sans bénéfice à ce volume.

### 4. Diffusion Reverb

```php
broadcast(new ThreadCreatedEvent($thread))
    ->toOthers()
    ->on('community.category.'.$thread->category_id);
```

- **Payload minimal** : `id`, `title`, `author_name`, `excerpt`, `created_at`.
  Jamais le HTML complet, jamais `body_md`.
- Canaux : `community.category.{id}` (public aux inscrits) ; notifications
  personnelles sur `private-user.{id}`.
- `toOthers()` obligatoire, sinon l'auteur voit son post en double (optimistic UI
  + broadcast).
- Présence en ligne : ne pas publier chaque aller-retour réseau ; un heartbeat
  Redis (TTL 90 s) et un badge « en ligne » calculé, pas diffusé à chaque
  connexion.

### 5. Modération

Deux couches :

1. **Règles déterministes** (gratuites, instantanées) : liens en masse, numéros
   de téléphone (démarchage de cours particuliers non sollicité), mots-clés
   interdits, flood (N posts/min), contenu identique sur plusieurs threads.
2. **`ModeratorAgent`** (job) : score de risque + catégorie (`harassment`,
   `spam`, `off_topic`, `sensitive_minors`, `safe`) + justification courte.

Politique :

| Score | Effet |
|---|---|
| < 0,4 | visible |
| 0,4 – 0,75 | visible + file de relecture prioritaire |
| > 0,75 | `pending_review` : visible pour l'auteur, invisible pour les autres, notification « en cours de vérification » |
| `sensitive_minors` | toujours `pending_review`, jamais automatique |

- **Seuils orientés rappel** : mieux vaut faire relire un post inoffensif que
  laisser passer une attaque. La revue humaine est peu coûteuse au début.
- **Aucune suppression automatique.** `removed` est réservé à un humain
  (modérateur) avec raison enregistrée.
- Escalade : signalements multiples sur un même post → priorité immédiate.
- Chaque décision écrit `moderation_scores` avec `model`, `prompt_version`,
  `decided_by` : on doit pouvoir expliquer pourquoi un post a été retenu.

### 6. Réputation et badges

Calculés par un job nocturne, jamais à la lecture :
conseil utile reçu en réaction, réponse acceptée, ressource validée, sessions de
mentorat. Stocker `reputation_score` sur `teacher_profiles`. Un badge s'attribue
une fois (idempotence) et notifie.

### 7. Anti-spam spécifique au contexte marocain

- Cours particuliers : les posts qui proposent des cours payants en réponse à une
  demande d'aide pédagogique sont fréquents. Règle explicite : les annonces
  payantes vont dans une catégorie dédiée, sinon `off_topic`.
- Numéros WhatsApp partagés publiquement : avertir, masquer par défaut, laisser
  l'auteur envoyer en message privé.

## Pièges connus

1. **Diffuser le post complet.** Bande passante, risque d'injection HTML, double
   affichage. Payload minimal.
2. **Modération dans le contrôleur.** Elle doit être un job : un appel LLM sur le
   chemin de requête ajoute 1 s au post et peut échouer.
3. **Compteurs `views` sur chaque requête.** Écriture par page vue = verrous et
   contention. Buffer Redis + flush par job.
4. **`last_activity_at` non dénormalisé.** La liste des threads devient une
   requête lourde. Le maintenir à chaque post.
5. **Pagination par offset sur les fils actifs.** Nouveaux posts insérés →
   doublons/pages manquantes. Curseur (`created_at, id`).
6. **Policies oubliées.** Un thread verrouillé ou supprimé doit refuser les
   réponses au niveau Policy, pas seulement dans l'UI.
7. **Notifications par mail à chaque post.** Un forum actif noie les gens.
   Digest + préférences par catégorie.

## Checklist avant de rendre

- [ ] Policies + tests 403 sur édition/suppression/réponse en thread verrouillé.
- [ ] `search_tsv` généré + index GIN + requête testée sur données réelles.
- [ ] Diffusion avec payload minimal + `toOthers()`.
- [ ] Modération en job, seuils documentés, jamais de suppression auto.
- [ ] Pagination par curseur.
- [ ] `last_activity_at` maintenu ; compteurs bufferisés.
- [ ] Anti-spam : liens, téléphone, flood, contenu dupliqué.
- [ ] Traductions FR/EN/AR des états (`pending_review`, `locked`, `removed`).
