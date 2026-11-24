#!/usr/bin/env bash
# ============================================================================
# Installe Pest dans le projet (Laravel 13 ne le fournit plus d'origine).
#
# POURQUOI DEUX ÉTAPES
#
#   Le projet déclare dans son composer.json une contrainte RACINE :
#       "phpunit/phpunit": "^12.5.12"
#
#   Composer peut faire monter un paquet verrouillé, mais il ne peut pas violer
#   une exigence écrite à la racine. `--with-all-dependencies` ne suffit donc
#   pas : il faut d'abord changer la contrainte elle-même vers ^13.0, puis
#   installer Pest 5.
#
# POURQUOI PEST 5 ET PAS PEST 4
#
#   laravel/pao v1.1.6 (livré par Laravel 13, « agent-optimized output for PHP
#   testing tools » — c'est lui qui rend la sortie des tests lisible par Codex)
#   déclare :  conflict pestphp/pest <4.6.3 || >=6.0.0
#
#   Or pestphp/pest 4.x déclare : conflict phpunit/phpunit >12.5.33
#   et le projet a phpunit 12.5.45  ->  aucune 4.x n'est installable.
#
#   Compatibilités vérifiées pour la cible :
#       phpunit 13.4.8            require php >=8.4.1        (projet : 8.5.13)
#       nunomaduro/collision 8.9.6 conflict phpunit >=14.0.0 (OK)
#       laravel/framework 13.x    require-dev phpunit ^13.0.3 (OK)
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

# --- ce que le projet exige aujourd'hui -------------------------------------
CONTRAINTE_PHPUNIT="$(python3 - <<'PY'
import json
try:
    d = json.load(open("composer.json"))
except Exception:
    print("")
    raise SystemExit
for section in ("require", "require-dev"):
    c = d.get(section, {}).get("phpunit/phpunit")
    if c:
        print(c)
        break
PY
)"

say "1. Contrainte phpunit actuelle dans composer.json"
if [[ -z "$CONTRAINTE_PHPUNIT" ]]; then
  echo "  (aucune) — rien à assouplir"
else
  echo "  phpunit/phpunit : $CONTRAINTE_PHPUNIT"
  if [[ "$CONTRAINTE_PHPUNIT" == *"12."* ]]; then
    echo "  Cette contrainte racine interdit phpunit 13, dont Pest 5 a besoin."
    echo "  Elle est remplacée par ^13.0 (compatible laravel/framework 13.x,"
    echo "  collision 8.9.x, et php 8.5 du projet)."
    ./vendor/bin/sail composer require "phpunit/phpunit:^13.0" --dev \
      --with-all-dependencies --no-interaction
  else
    echo "  Elle accepte déjà phpunit 13 — pas de modification."
  fi
fi

say "2. Installation de Pest 5"
./vendor/bin/sail composer require "pestphp/pest:^5.0" --dev \
  --with-all-dependencies --no-interaction

say "3. Versions installées"
./vendor/bin/sail bin pest --version
./vendor/bin/sail bin phpunit --version 2>/dev/null || true

say "Terminé"
cat <<'EOF'
Prochaine étape :

  ./vendor/bin/sail pest

Tu dois voir « Tests: 2 passed » (les deux exemples fournis par Laravel).
EOF
