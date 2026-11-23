# Cap Mentor

Espace professeur de démonstration réalisé avec Laravel 12 et Blade.

## Démarrer

Prérequis : PHP 8.2 ou plus récent et Composer.

```bash
composer setup
php artisan serve
```

Ouvrir `http://127.0.0.1:8000`. Les ressources CSS et JavaScript sont servies par Laravel depuis `public/assets`. La démo utilise des sessions sur fichiers.

Le cercle YB en bas à gauche ouvre le menu de profil avec le retour. La déconnexion de démonstration est accessible au-dessus du profil sur ordinateur et dans son menu sur mobile. Le soleil et la lune en haut à droite changent le thème, qui est mémorisé dans le navigateur. La connexion de démonstration ne demande aucun identifiant.

## Vérifier

```bash
php artisan test
```

Les rendus sur ordinateur et mobile sont dans le dossier `captures`.

Les icônes utilisent Lucide 0.468.0 via un sprite SVG local. La licence figure dans `public/assets/lucide-LICENSE.txt`.

La visite guidée s’ouvre lors de la première visite dans le navigateur. Le bouton d’aide dans l’en-tête permet de la relancer.
