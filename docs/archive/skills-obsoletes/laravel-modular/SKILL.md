---
name: laravel-modular
description: Utiliser quand la tâche crée ou modifie un module métier, une route, un contrôleur, une Action, un Form Request, une Policy, un DTO, un event, un job, une migration ou un test Pest dans Cap Mentor.
---

# Le squelette d'un module Cap Mentor

## Quand m'utiliser

Toute écriture de code applicatif backend. Pour une page/composant →
`livewire-ui`. Pour une migration de recherche → `db-pgvector`.

## Le modèle mental

```
Route (5 lignes) → FormRequest → Action (invokable, une transaction)
   → Event de domaine → Listener/Job (hors transaction, idempotent)
   → Resource / redirection Livewire
```

Un fichier fait **une** chose. Si tu hésites entre deux noms de fichier, c'est
que tu mélanges deux responsabilités.

## Procédure

### 1. Arborescence d'un module

```
app/Modules/Community/
├── Actions/          CreateThreadAction, LockThreadAction
├── Contracts/        (interface publiée vers les autres modules)
├── Data/             CreateThreadData (DTO readonly)
├── Events/           ThreadCreated
├── Http/
│   ├── Controllers/  ThreadController
│   ├── Requests/     StoreThreadRequest
│   └── Resources/    ThreadResource
├── Jobs/             ScorePostForModerationJob
├── Models/           Thread, Post
├── Policies/         ThreadPolicy
├── Listeners/        NotifyMentions
├── Providers/        CommunityServiceProvider
└── Tests/            Feature/, Unit/
```

Le module déclare ses routes dans `Routes/web.php` et `Routes/api.php`, chargées
par son provider. Aucune route de module dans `routes/web.php` global.

### 2. Action invokable — le cœur

```php
declare(strict_types=1);

namespace App\Modules\Community\Actions;

final readonly class CreateThreadAction
{
    public function __construct(private ThreadPolicy $policy) {}

    public function __invoke(CreateThreadData $data, User $author): Thread
    {
        $thread = DB::transaction(function () use ($data, $author): Thread {
            return Thread::create([
                'category_id' => $data->categoryId,
                'author_id'   => $author->id,
                'title'       => $data->title,
                'body_md'     => $data->bodyMd,
                'state'       => ThreadState::Open,
            ]);
        });

        ThreadCreated::dispatch($thread); // après commit, jamais dedans

        return $thread;
    }
}
```

Règles : une Action = une intention métier ; pas d'appel HTTP dedans ; pas de
`Auth::user()` (l'utilisateur est un paramètre) ; elle lève une exception métier
si le pré-requis manque, elle ne renvoie pas `false`.

### 3. DTO readonly à toute frontière

```php
final readonly class CreateThreadData
{
    public function __construct(
        public int $categoryId,
        public string $title,
        public string $bodyMd,
    ) {}

    public static function fromRequest(StoreThreadRequest $request): self
    {
        return new self(...$request->safe()->only(['category_id', 'title', 'body_md']));
    }
}
```

Jamais de `array $data` entre deux couches. Un DTO nommé est un contrat.

### 4. Contrôleur = 5 lignes

```php
final class ThreadController
{
    public function store(StoreThreadRequest $request, CreateThreadAction $action): RedirectResponse
    {
        $thread = $action(CreateThreadData::fromRequest($request), $request->user());

        return to_route('community.threads.show', $thread)->with('status', 'thread-created');
    }
}
```

Pas de validation dans le contrôleur, pas de requête Eloquent dans le contrôleur,
pas de `try/catch` générique.

### 5. Policy systématique

```php
final class ThreadPolicy
{
    public function view(User $user, Thread $thread): bool
    {
        return $thread->state !== ThreadState::Removed || $user->isModerator();
    }

    public function reply(User $user, Thread $thread): bool
    {
        return $thread->state === ThreadState::Open;
    }
}
```

Tester **le refus** en priorité : `$this->actingAs($u)->post(...)->assertForbidden()`.

### 6. Job idempotent

```php
final class ScorePostForModerationJob implements ShouldQueue
{
    public int $tries = 3;
    public int $backoff = 30;

    public function __construct(public int $postId) {}

    public function handle(ModeratorAgent $agent): void
    {
        $post = Post::find($this->postId);
        if ($post === null || $post->moderation_scored_at !== null) {
            return; // idempotent : déjà traité ou disparu
        }
        // ...
    }

    public function failed(Throwable $e): void
    {
        report($e);
        Post::whereKey($this->postId)->update(['moderation_state' => 'deferred']);
    }
}
```

`retry_after` de la queue > durée max du job. Un job sans `failed()` est
incomplet.

### 7. Events et listeners

Un event de domaine décrit **ce qui s'est passé** (`ThreadCreated`), pas une
action à faire (`SendEmail`). Les effets de bord sont des listeners en queue.
Un listener qui échoue ne doit jamais annuler l'action métier.

### 8. Tests Pest (écrits avant)

```php
it('creates a thread and dispatches the domain event', function () {
    Event::fake([ThreadCreated::class]);
    $teacher = User::factory()->teacher()->create();
    $category = Category::factory()->create();

    $this->actingAs($teacher)
        ->post(route('community.threads.store'), [
            'category_id' => $category->id,
            'title' => 'Comment gérer un élève qui refuse de participer ?',
            'body_md' => 'Contexte : 3e collège, classe de 32.',
        ])
        ->assertRedirect();

    $this->assertDatabaseHas('threads', ['author_id' => $teacher->id]);
    Event::assertDispatched(ThreadCreated::class);
});

it('forbids a guest from creating a thread', function () {
    $this->post(route('community.threads.store'), [])->assertRedirect(route('login'));
});

it('rejects an empty title', function () {
    $this->actingAs(User::factory()->teacher()->create())
        ->post(route('community.threads.store'), ['title' => '', 'body_md' => 'x'])
        ->assertSessionHasErrors('title');
});
```

Pyramide : beaucoup d'unit (Actions, calculateurs), des feature ciblées, peu
d'E2E.

## Pièges connus

1. **Logique métier dans le modèle.** `$thread->closeAndNotify()` finit par
   contenir du HTTP, des mails et trois transactions. Action.
2. **Transaction qui enveloppe un appel externe.** Un LLM dans une transaction
   tient un verrou pendant 8 s. Effets externes après commit.
3. **`dispatch()` après le commit mais sans `afterCommit`.** Configurer la queue
   en `after_commit = true` pour éviter les événements sur des données annulées.
4. **Un module qui importe les classes internes d'un autre.** Faille la modularité.
   Contrat publié.
5. **N+1 invisible.** `$thread->posts->each(fn ($p) => $p->author->name)` = 50
   requêtes. Eager loading systématique + test qui compte les requêtes.
6. **Validation dans l'Action et dans le FormRequest.** Deux sources de vérité.
   La validation d'entrée HTTP est dans le FormRequest ; les invariants métier
   dans l'Action (exceptions typées).
7. **`env()` dans le code applicatif.** Retourne `null` quand la config est
   cachée. `config()` uniquement.

## Checklist avant de rendre

- [ ] `declare(strict_types=1)` et types de retour explicites.
- [ ] DTO readonly à chaque frontière, aucun `array` non typé.
- [ ] Politique + test 403 pour chaque route.
- [ ] Event de domaine émis ; effets de bord en job/listener.
- [ ] Job idempotent, `failed()` géré, `retry_after` cohérent.
- [ ] Migrations réversibles, index justifiés.
- [ ] Tests : nominal + limites + autorisation refusée.
- [ ] `pint --test` et `phpstan` verts ; aucune requête dans une boucle.
- [ ] Traductions FR/EN/AR ajoutées.
