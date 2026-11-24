#!/usr/bin/env bash
# ============================================================================
# Installe Pest 4 dans le projet (Laravel 13 ne le fournit plus d'origine).
#
# Laravel 13 (branche laravel/laravel 13.x) ne declare que phpunit/phpunit
# ^12.5.12 dans require-dev : ni Pest, ni Breeze, ni Fortify. `sail pest`
# echoue donc tant que Pest n'est pas ajoute.
#
# Compatibilite verifiee (composer.json de pestphp/pest, branche 4.x) :
#   phpunit/phpunit ^12.5.33   php ^8.3
# soit exactement la stack Laravel 13 / PHP 8.5 du projet.
#
# Relançable : si Pest est deja present, le script ne fait rien.
# ============================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

say() { printf '\n\033[1m%s\033[0m\n' "$*"; }

if [[ ! -f vendor/bin/sail || ! -f composer.json ]]; then
  echo "ERREUR : Sail ou composer.json absent. Lance installer-sail.sh." >&2
  exit 1
fi

if grep -q '"pestphp/pest"' composer.json; then
  say "Pest est déjà déclaré dans composer.json — rien à faire"
  ./vendor/bin/sail bin pest --version 2>/dev/null || true
  exit 0
fi

say "1. Installation de Pest 4"
./vendor/bin/sail composer require pestphp/pest --dev --no-interaction

say "2. Version installée"
./vendor/bin/sail bin pest --version

say "Terminé"
cat <<'EOF'
Prochaine étape :

  ./vendor/bin/sail pest

Tu dois voir « Tests: 2 passed » (les deux exemples fournis par Laravel).
EOF
