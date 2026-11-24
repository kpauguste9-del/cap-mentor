#!/usr/bin/env bash
# ============================================================================
# Vérifie l'installation Sail + pgvector. À lancer APRÈS installer-sail.sh.
# ============================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
say() { printf '\n\033[1m%s\033[0m\n' "$*"; }
KO=0

say "1. Fichiers Sail"
for f in docker-compose.yml vendor/laravel/sail docker/pgsql/Dockerfile; do
  if [[ -e "$f" ]]; then echo "  ✅ $f"; else echo "  ❌ MANQUE : $f"; KO=1; fi
done

say "2. docker-compose : pgsql construit localement ?"
if grep -A2 "^    pgsql:" docker-compose.yml | grep -q "build:"; then
  echo "  ✅ pgsql utilise build: ./docker/pgsql"
else
  echo "  ❌ pgsql utilise encore une image directe (pas de pgvector)"
  KO=1
fi

say "3. Syntaxe du compose"
if docker compose config >/dev/null 2>&1; then
  echo "  ✅ docker compose config valide"
else
  echo "  ❌ docker compose config échoue :"
  docker compose config 2>&1 | tail -5
  KO=1
fi

say "4. Conteneurs"
docker compose ps 2>/dev/null || true

say "5. pgvector dans PostgreSQL"
if docker compose exec -T pgsql psql -U sail -d laravel -tAc \
   "SELECT extversion FROM pg_extension WHERE extname='vector';" 2>/dev/null | grep -qE '^[0-9]'; then
  echo "  ✅ extension vector installée"
else
  echo "  ⚠️  extension vector absente. Après 'sail up -d' :"
  echo "     ./vendor/bin/sail psql -U sail -d laravel -c 'CREATE EXTENSION IF NOT EXISTS vector;'"
fi

say "Verdict"
[[ "$KO" == "0" ]] && echo "  ✅ Sail opérationnel" || echo "  ❌ Voir les ❌ ci-dessus"
