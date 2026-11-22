# Cap Mentor

Espace professeur de démonstration réalisé avec Laravel 12 et Blade.

## Démarrer

Prérequis : PHP 8.2 ou plus récent et Composer.

```bash
composer setup
php artisan serve
```

Ouvrir `http://127.0.0.1:8000`. Les ressources CSS et JavaScript sont servies par Laravel depuis `public/assets`. La démo utilise des sessions sur fichiers.

Le menu de Yassine Benali regroupe le retour, le thème et la déconnexion de démonstration. Le thème est mémorisé dans le navigateur. La connexion de démonstration ne demande aucun identifiant.

## Vérifier

```bash
php artisan test
```

Les rendus sur ordinateur et mobile sont dans le dossier `captures`.
