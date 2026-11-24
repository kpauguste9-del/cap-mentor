#!/usr/bin/env bash
# ============================================================================
# Installe Pest dans le projet (Laravel 13 ne le fournit plus d'origine).
#
# POURQUOI PEST 5 ET PAS PEST 4
#
#   laravel/pao v1.1.6 (fourni par Laravel 13, « agent-optimized output for PHP
#   testing tools » — c'est lui qui rend la sortie des tests lisible par Codex)
#   déclare :
#       conflict: pestphp/pest  <4.6.3 || >=6.0.0
#       conflict: phpunit/phpunit  <12.5.23 || >=13.0.0 <13.1.7 || >=14.0.0
#
#   Or pestphp/pest 4.x déclare :
#       require:  phpunit/phpunit ^12.5.33
#       conflict: phpunit/phpunit  >12.5.33
#
#   Le projet a phpunit 12.5.45 → aucune version de Pest 4 n'est installable.
#   Pest 5 exige phpunit ^13.4.7 et php ^8.4 : le projet a php 8.5.13 → OK.
#
#   La résolution demande de laisser composer remonter phpunit de 12.5.45 à
#   13.4.x, d'où --with-all-dependencies (-W).
#
# Relançable : si Pest est déjà présent, le script ne fait rien.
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

say "1. Installation de Pest 5 (phpunit remonte en 13.x)"
echo "  laravel/pao impose Pest >= 4.6.3 ; Pest 4 refuse phpunit > 12.5.33."
echo "  Pest 5 exige phpunit ^13.4.7 — c'est la seule combinaison possible."
./vendor/bin/sail composer require "pestphp/pest:^5.0" --dev --with-all-dependencies --no-interaction

say "2. Version installée"
./vendor/bin/sail bin pest --version

say "Terminé"
cat <<'EOF'
Prochaine étape :

  ./vendor/bin/sail pest

Tu dois voir « Tests: 2 passed » (les deux exemples fournis par Laravel).
EOF
