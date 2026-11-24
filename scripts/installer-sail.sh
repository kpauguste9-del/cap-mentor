#!/usr/bin/env bash
# ============================================================================
# Installe Laravel Sail (PostgreSQL + Redis en conteneurs) dans le dépôt.
# À lancer APRÈS scripts/bootstrap-laravel.sh.
#
# Relançable sans rien détruire :
#   - si un fichier compose existe ET que pgsql construit déjà localement,
#     le script s'arrête en le disant (rien à faire) ;
#   - si un fichier compose existe mais que le patch pgvector manque,
#     il saute 1/3 et 2/3 et refait seulement 3/3.
#
# Sail >= 1.71 génère `compose.yaml` (et non plus `docker-compose.yml`) :
# le nom n'est jamais codé en dur, les quatre noms sont essayés.
#
# Tous les `docker run` passent par -u "$(id -u):$(id -g)" : les fichiers
# créés appartiennent à l'utilisateur, jamais à root.
# ============================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

say() { printf '\n\033[1m%s\033[0m\n' "$*"; }
cs()  { docker run --rm -u "$(id -u):$(id -g)" -e COMPOSER_HOME=/tmp/composer \
         -v "$ROOT":/app -w /app composer:2 "$@"; }

[[ -f artisan ]] || { echo "ERREUR : artisan absent. Lance bootstrap-laravel.sh." >&2; exit 1; }

# --- détection du fichier compose (les 4 noms, dans l'ordre de Sail) --------
COMPOSE=""
for c in compose.yaml compose.yml docker-compose.yaml docker-compose.yml; do
  if [[ -f "$c" ]]; then COMPOSE="$c"; break; fi
done

# --- déjà fini ? ------------------------------------------------------------
if [[ -n "$COMPOSE" ]] && COMPOSE="$COMPOSE" python3 scripts/lib/check-compose-pgsql.py >/dev/null 2>&1; then
  echo "Rien à faire : Sail est installé et pgvector est branché ($COMPOSE)."
  exit 0
fi

if [[ -n "$COMPOSE" ]]; then
  say "1/3 et 2/3 — sauté : un fichier compose existe déjà ($COMPOSE)"
  echo "  Sail ne sera pas réinstallé. Seul le patch pgvector (3/3) est appliqué."
else
  say "1/3 Installation de laravel/sail"
  cs composer require laravel/sail --dev --no-interaction

  say "2/3 Génération du docker-compose (pgsql + redis)"
  cs php artisan sail:install --with=pgsql,redis --no-interaction
fi

say "3/3 pgvector"

# Re-détection : c'est l'étape 2/3 qui vient de créer le fichier.
if [[ -z "$COMPOSE" ]]; then
  for c in compose.yaml compose.yml docker-compose.yaml docker-compose.yml; do
    if [[ -f "$c" ]]; then COMPOSE="$c"; break; fi
  done
fi

if [[ -z "$COMPOSE" ]]; then
  echo "  ERREUR : aucun fichier compose trouve. sail:install a-t-il reussi ?" >&2
  exit 1
fi
echo "  Fichier compose detecte : $COMPOSE"

mkdir -p docker/pgsql
cat > docker/pgsql/Dockerfile <<'DOCKER'
# PostgreSQL 17 + pgvector pour Cap Mentor (recherche vectorielle)
FROM pgvector/pgvector:pg17
DOCKER

COMPOSE="$COMPOSE" python3 scripts/lib/patch-compose-pgsql.py

say "Terminé"
cat <<'EOF'
Prochaines étapes :

  ./vendor/bin/sail up -d
  ./vendor/bin/sail artisan migrate
  ./vendor/bin/sail pest

Puis vérifier pgvector :

  ./vendor/bin/sail psql -U sail -d laravel -c "CREATE EXTENSION IF NOT EXISTS vector;"

Contrôle global :

  bash scripts/verifier-sail.sh

Si `git status` devient incohérent après coup :
  bash scripts/reparer-proprietaire.sh
EOF
