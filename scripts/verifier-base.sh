#!/usr/bin/env bash
# ============================================================================
# Démarre l'environnement si besoin et prouve que la chaîne
# Sail → PostgreSQL 17 → pgvector → base `testing` est réellement branchée.
#
# Relançable sans rien détruire :
#   - conteneurs déjà là -> rien à faire ;
#   - conteneurs arrêtés  -> `up -d` puis attente de la santé de pgsql ;
#   - base `testing` absente -> elle est créée.
#
# Pourquoi ce script : « Sail is not running. » est le message renvoyé par
# `sail artisan …` quand les conteneurs sont arrêtés, sans jamais dire lequel
# ni pourquoi. Et les deux tests livrés par Laravel ne touchent aucune table :
# ils passent même si PostgreSQL est éteint.
# ============================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

say() { printf '\n\033[1m%s\033[0m\n' "$*"; }
KO=0

# shellcheck source=scripts/lib/compose-env.sh
source scripts/lib/compose-env.sh

COMPOSE=""
for c in compose.yaml compose.yml docker-compose.yaml docker-compose.yml; do
  if [[ -f "$c" ]]; then COMPOSE="$c"; break; fi
done
[[ -n "$COMPOSE" ]] || { echo "ERREUR : aucun fichier compose. Lance installer-sail.sh." >&2; exit 1; }

dc() { docker compose -f "$COMPOSE" "$@"; }

say "1. Démon Docker"
if ! docker info >/dev/null 2>&1; then
  echo "  ❌ docker ne répond pas"
  echo "     sudo usermod -aG docker \$USER   puis reconnexion"
  exit 1
fi
echo "  ✅ docker répond"

say "2. Conteneurs"
EN_LIGNE="$(dc ps --services --status running 2>/dev/null || true)"
MANQUANTS=""
for svc in laravel.test pgsql redis; do
  printf '%s\n' "$EN_LIGNE" | grep -qx "$svc" || MANQUANTS="$MANQUANTS $svc"
done

if [[ -z "$MANQUANTS" ]]; then
  echo "  ✅ les 3 services tournent déjà"
else
  echo "  Services à démarrer :$MANQUANTS"
  dc up -d
  echo "  Attente de PostgreSQL (max 120 s)…"
  for i in $(seq 1 60); do
    if dc exec -T pgsql pg_isready -q 2>/dev/null; then
      echo "  ✅ PostgreSQL accepte les connexions (après $((i*2)) s)"
      break
    fi
    sleep 2
    if [[ "$i" == "60" ]]; then
      echo "  ❌ PostgreSQL n'a pas répondu en 120 s"
      echo "     dc logs pgsql :" >&2
      dc logs --tail 20 pgsql >&2 || true
      exit 1
    fi
  done
fi

say "3. Extension pgvector"
VERSION="$(dc exec -T pgsql bash -c \
  'psql -tA -U "$POSTGRES_USER" -d "$POSTGRES_DB"' 2>/dev/null <<'SQL' | tr -d '[:space:]'
SELECT extversion FROM pg_extension WHERE extname = 'vector';
SQL
)"
if [[ -z "$VERSION" ]]; then
  echo "  ❌ extension vector absente"
  echo "     bash scripts/activer-pgvector.sh"
  KO=1
else
  echo "  ✅ pgvector $VERSION"
fi

say "4. Base de test (celle que phpunit.xml pointe)"
EXISTE="$(dc exec -T pgsql bash -c \
  'psql -tA -U "$POSTGRES_USER" -d "$POSTGRES_DB"' 2>/dev/null <<'SQL' | tr -d '[:space:]'
SELECT 1 FROM pg_database WHERE datname = 'testing';
SQL
)"
if [[ "$EXISTE" == "1" ]]; then
  echo "  ✅ base « testing » présente"
else
  echo "  Base « testing » absente — création…"
  dc exec -T pgsql bash -c \
    'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "CREATE DATABASE testing;"'
  echo "  ✅ base « testing » créée"
fi

say "5. Migrations sur la base principale"
if ./vendor/bin/sail artisan migrate:status >/dev/null 2>&1; then
  ./vendor/bin/sail artisan migrate:status | head -10
else
  echo "  ⚠️  migrate:status a échoué. Migration initiale à lancer :"
  echo "     ./vendor/bin/sail artisan migrate"
fi

say "Verdict"
if [[ "$KO" == "0" ]]; then
  echo "  ✅ Environnement opérationnel : PostgreSQL + pgvector + base de test"
else
  echo "  ❌ Voir les ❌ ci-dessus"
  exit 1
fi
