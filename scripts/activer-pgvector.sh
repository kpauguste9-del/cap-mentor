#!/usr/bin/env bash
# ============================================================================
# Active l'extension PostgreSQL `vector` (pgvector) dans la base Laravel.
# Relançable : la commande est en IF NOT EXISTS, ne detruit rien.
# À lancer APRÈS `./vendor/bin/sail up -d`.
#
# Pourquoi pas `sail psql -c "..."` : le binaire Sail (bin/sail, branche
# `elif [ "$1" == "psql" ]`) construit la commande ainsi :
#
#   ARGS+=(pgsql bash -c)
#   ARGS+=("PGPASSWORD=${PGPASSWORD} psql -U ${POSTGRES_USER} ${POSTGRES_DB}")
#
# donc tout ce qui suit `sail psql` devient les arguments positionnels de
# `bash -c` ($0, $1, ...) et n'est jamais execute. On passe donc par
# `docker compose exec`, avec le SQL sur stdin.
# ============================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

say() { printf '\n\033[1m%s\033[0m\n' "$*"; }

# Sans WWWUSER/WWWGROUP, compose affiche deux WARN inutiles (cf. bin/sail).
# shellcheck source=scripts/lib/compose-env.sh
source scripts/lib/compose-env.sh

COMPOSE=""
for c in compose.yaml compose.yml docker-compose.yaml docker-compose.yml; do
  if [[ -f "$c" ]]; then COMPOSE="$c"; break; fi
done
[[ -n "$COMPOSE" ]] || { echo "ERREUR : aucun fichier compose. Lance installer-sail.sh." >&2; exit 1; }

say "1. Le conteneur pgsql tourne-t-il ?"
if ! docker compose -f "$COMPOSE" ps --status running --services 2>/dev/null | grep -qx pgsql; then
  echo "  ERREUR : le service pgsql ne tourne pas." >&2
  echo "  Lance : ./vendor/bin/sail up -d" >&2
  exit 1
fi
echo "  ✅ pgsql tourne"

say "2. Activation de l'extension vector"
# POSTGRES_USER / POSTGRES_DB sont definis DANS le conteneur par l'image
# postgres (compose les remplit depuis DB_USERNAME / DB_DATABASE du .env).
docker compose -f "$COMPOSE" exec -T pgsql \
  bash -c 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
CREATE EXTENSION IF NOT EXISTS vector;
SQL

say "3. Verification"
VERSION="$(docker compose -f "$COMPOSE" exec -T pgsql \
  bash -c 'psql -tA -U "$POSTGRES_USER" -d "$POSTGRES_DB"' <<'SQL'
SELECT extversion FROM pg_extension WHERE extname = 'vector';
SQL
)"

VERSION="$(printf '%s' "$VERSION" | tr -d '[:space:]')"
if [[ -z "$VERSION" ]]; then
  echo "  ❌ extension absente apres la commande : l'image n'est pas pgvector" >&2
  echo "     Verifie que pgsql construit depuis ./docker/pgsql :" >&2
  echo "     bash scripts/verifier-sail.sh" >&2
  exit 1
fi

echo "  ✅ extension vector ${VERSION} installee"
