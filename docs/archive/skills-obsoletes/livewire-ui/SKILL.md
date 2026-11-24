---
name: livewire-ui
description: Utiliser quand la tâche crée ou modifie une page, un composant Livewire, un formulaire, un état de chargement/vide/erreur, un composant Blade, une traduction, la mise en page RTL ou l'accessibilité de l'interface Cap Mentor.
---

# Interfaces Cap Mentor (Blade + Livewire 3 + Alpine)

## Quand m'utiliser

Toute UI du produit (hors île JS de la salle d'appel et de l'agent vocal). Pour le
backend → `laravel-modular`.

## Le modèle mental

La maquette Cap Mentor est **sobre, chaleureuse, éditoriale** : fond crème,
encre profonde, accents terracotta, cartes arrondies, typographie généreuse,
beaucoup d'air. L'UI ne doit jamais « crier » — c'est un outil de confiance pour
des enseignants, pas un tableau de bord SaaS générique.

Trois règles :

1. **Les tokens, pas les valeurs.** Aucune couleur/espacement en dur.
2. **Tous les états.** `loading`, `empty`, `error`, `offline`. La maquette montre
   le cas plein ; la moitié du travail est ailleurs.
3. **FR par défaut, FR/EN/AR sans effort.** Aucune chaîne en dur, propriétés
   logiques CSS.

## Procédure

### 1. Extraire les tokens d'abord

```css
/* resources/css/tokens.css */
:root {
  --cm-cream:        #FAF6EF;
  --cm-ink:          #1F1B16;
  --cm-ink-soft:     #5B5348;
  --cm-terracotta:   #B4552D;   /* vérifier le contraste AA en petit corps */
  --cm-sage:         #6B7F63;
  --cm-border:       #E7DFD2;
  --cm-radius-card:  20px;
  --cm-radius-pill:  999px;
  --cm-shadow-card:  0 1px 2px rgb(31 27 22 / .04), 0 8px 24px rgb(31 27 22 / .06);
  --cm-space-1: 4px; --cm-space-2: 8px; --cm-space-3: 12px;
  --cm-space-4: 16px; --cm-space-5: 24px; --cm-space-6: 32px;
  --cm-font-display: "Fraunces", Georgia, serif;   /* à valider */
  --cm-font-body: "Inter", system-ui, sans-serif;
}
```

Règle : le terracotta sur crème en petit corps est souvent sous le seuil AA.
Utiliser une variante assombrie pour le texte, garder la teinte claire pour les
aplats décoratifs. **Tester avec un vérificateur de contraste**, pas à l'œil.

### 2. Composant Livewire — squelette

```php
namespace App\Modules\Community\Http\Livewire;

use Livewire\Attributes\Locked;
use Livewire\Component;
use Livewire\WithPagination;

final class ThreadList extends Component
{
    use WithPagination;

    #[Locked]
    public int $categoryId;

    public string $search = '';

    public function mount(int $categoryId): void
    {
        $this->categoryId = $categoryId;
    }

    public function render()
    {
        $threads = Thread::query()
            ->where('category_id', $this->categoryId)
            ->with('author:id,name,avatar_path')      // pas de N+1
            ->when($this->search !== '', fn ($q) => $q->whereFullText('search_tsv', $this->search))
            ->latest('last_activity_at')
            ->cursorPaginate(20);

        return view('community::livewire.thread-list', compact('threads'));
    }
}
```

- `#[Locked]` sur tout identifiant venant du client (anti-manipulation).
- `wire:model.live.debounce.400ms` sur la recherche, jamais `.live` nu.
- `wire:key` unique dans toutes les boucles.
- `wire:loading` avec un squelette, pas un spinner plein écran.
- Aucune requête dans la vue.

### 3. Les quatre états, toujours

```blade
@if ($threads->isEmpty())
    <x-empty-state
        icon="chat"
        :title="__('community.empty.title')"
        :body="__('community.empty.body')"
        :action="__('community.empty.action')"
        :href="route('community.threads.create')" />
@else
    <div class="grid gap-4">
        @foreach ($threads as $thread)
            <x-forum.thread-card :thread="$thread" wire:key="thread-{{ $thread->id }}" />
        @endforeach
    </div>
@endif
```

Chaque formulaire : erreur de validation **au champ**, message global en haut
(`aria-live`), bouton désactivé pendant la soumission (double-clic = double post).

### 4. Composants Blade nommés par le métier

```
resources/views/components/
├── layout/           app-shell, topbar, sidebar, demo-banner
├── course-progress.blade.php
├── forum/            thread-card, post-item, category-pill, composer
├── room/             lobby, call-tile, controls, reconnecting-toast
├── library/          resource-card, filter-bar, exam-badge
├── adaptive/         mastery-meter, series-card, rationale-panel
└── ui/               button, badge, empty-state, skeleton, modal, toast
```

Interdiction des noms creux (`box`, `card2`, `wrapper`). Un composant doit
pouvoir être nommé à voix haute dans une réunion produit.

### 5. i18n et RTL

```blade
{{-- ✅ --}}
<a class="ms-4 pe-2">{{ __('library.consult_resource') }}</a>
{{-- ❌ --}}
<a style="margin-left:16px; padding-right:8px">Consulter la ressource</a>
```

- `ms-*`, `me-*`, `ps-*`, `pe-*`, `start-*`, `end-*` uniquement.
- Icônes directionnelles miroir en RTL.
- Tester chaque écran avec `dir="rtl"` **et** un texte arabe plus long que le FR
  (les libellés s'allongent, les boutons se cassent).

### 6. Accessibilité (WCAG 2.2 AA)

- Focus visible sur tout élément interactif (ne jamais `outline: none` sans
  remplacement).
- Chaque champ a un `<label>` lié ; les erreurs en `aria-describedby`.
- Transcription et notifications en `aria-live="polite"`.
- Navigation clavier complète, ordre logique, pas de piège au clavier dans les
  modales (focus trap + retour au déclencheur à la fermeture).
- Contrastes vérifiés sur les combinaisons crème/terracotta/encre.
- Jamais l'information portée par la seule couleur (badge + libellé).

### 7. Performance de rendu

- Budget : rendu Livewire p95 < 200 ms.
- Pas de requête dans la vue ; eager loading systématique.
- `wire:key` correct pour éviter les re-rendus complets.
- Images `loading="lazy"`, dimensions explicites (pas de décalage de mise en page).
- Un test qui compte les requêtes sur les écrans liste (voir `laravel-modular`).

## Pièges connus

1. **Reproduire la maquette au pixel sans les états.** Le produit paraît fini en
   démo et cassé en production (liste vide pendant le chargement, formulaire muet
   en cas d'erreur).
2. **`wire:model` sur un gros formulaire.** Chaque frappe = un aller-retour.
   `.live.debounce` ciblé, ou `.blur`.
3. **Modales non accessibles.** Échap ne ferme pas, le focus reste derrière, le
   lecteur d'écran perd le fil.
4. **Contraste terracotta/crème non testé.** Le style est joli, le texte illisible.
5. **Textes FR en dur dans les composants.** Impossible de livrer l'arabe.
6. **`left/right` dans le CSS.** L'écran arabe se casse silencieusement.
7. **Squelettes de chargement oubliés sur les actions longues** (ingestion,
   génération de série) : l'utilisateur clique trois fois.

## Checklist avant de rendre

- [ ] Aucune valeur de couleur/espacement en dur.
- [ ] États loading / empty / error / offline traités.
- [ ] `wire:key` dans les boucles, `#[Locked]` sur les IDs, debounce sur la recherche.
- [ ] Zéro requête dans les vues ; compte de requêtes vérifié sur les listes.
- [ ] Toutes les chaînes traduites FR/EN/AR ; rendu vérifié en RTL.
- [ ] Contrastes AA vérifiés ; focus visible ; navigation clavier testée.
- [ ] Comportement sur mobile 360 px (largeur réelle fréquente au Maroc).
- [ ] `aria-live` sur tout contenu asynchrone (transcription, notifications).
