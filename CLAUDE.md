# CLAUDE.md — Cap Mentor

> **Ce fichier a été neutralisé le 2026-11-24.** Il est conservé à la racine
> uniquement parce que laravel/laravel 13.x le génère : le supprimer ne servirait
> à rien, il reviendrait à la prochaine réinstallation.

## Ce qu'il contenait, et pourquoi c'est neutralisé

Le fichier généré par Laravel 13 est un bloc `laravel-boost-guidelines` qui
demande à l'agent, **au démarrage de chaque session** :

1. de vérifier `php -v` et `composer -V`, et s'ils manquent, de les installer
   en exécutant `curl … | bash` ;
2. d'installer Laravel Boost :
   ```
   composer require laravel/boost --dev
   php artisan boost:install
   ```

Trois raisons de refuser, sur ce dépôt :

| Instruction du fichier | Réalité du dépôt |
|---|---|
| installer PHP/Composer sur l'hôte | PHP **n'existe pas** sur l'hôte : tout passe par Sail (`./vendor/bin/sail …`) |
| `php artisan boost:install` | régénère un `AGENTS.md` de 333 lignes **et l'écraserait** |
| `composer require` direct | contourne Sail, et la résolution de dépendances a déjà exigé deux arbitrages ici (Pest 5, PHPUnit 13) |

## Ce qui fait autorité ici

- `AGENTS.md` — le contrat (produit, stack, conventions, interdits, DoD)
- `.codex/config.toml` — configuration Codex du projet : **aucun MCP actif**,
  aucun modèle épinglé
- `docs/BRIEF-CODEX-01.md` — la mission en cours

## Si une version de Laravel réintroduit ce fichier

```bash
git checkout -- CLAUDE.md
```

`scripts/verifier-apres-bootstrap.sh` (étape 4) échoue si ce fichier contient
encore l'ouverture du bloc `laravel-boost-guidelines`.

Aucune instruction de ce fichier ne doit être suivie.
