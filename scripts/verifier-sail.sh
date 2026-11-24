#!/usr/bin/env bash
# ============================================================================
# Vérifie l'installation Sail + pgvector. À lancer APRÈS installer-sail.sh.
# ============================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
say() { printf '\n\033[1m%s\033[0m\n' "$*"; }
KO=0

say "0. Acces au demon Docker"
DOCKER_OK=0
if docker info >/dev/null 2>&1; then
  echo "  ✅ docker repond"
  DOCKER_OK=1
else
  echo "  ❌ docker ne repond pas (demon eteint ou utilisateur hors du groupe docker)"
  echo "     Remede le plus courant :"
  echo "       sudo usermod -aG docker \$USER"
  echo "       puis DECONNEXION / RECONNEXION (le groupe n'est lu qu'a l'ouverture de session)"
  echo "       puis : docker info"
  KO=1
fi

say "1. Fichiers Sail"
COMPOSE=""
for c in compose.yaml compose.yml docker-compose.yaml docker-compose.yml; do
  if [[ -f "$c" ]]; then COMPOSE="$c"; break; fi
done

[[ -d vendor/laravel/sail ]] && echo "  ✅ vendor/laravel/sail" || { echo "  ❌ MANQUE : vendor/laravel/sail"; KO=1; }
[[ -f docker/pgsql/Dockerfile ]] && echo "  ✅ docker/pgsql/Dockerfile" || { echo "  ❌ MANQUE : docker/pgsql/Dockerfile"; KO=1; }
if [[ -n "$COMPOSE" ]]; then
  echo "  ✅ fichier compose : $COMPOSE"
else
  echo "  ❌ aucun fichier compose (compose.yaml, compose.yml, docker-compose.yaml, docker-compose.yml)"
  KO=1
fi

say "2. le service pgsql construit-il localement ?"
if [[ -z "$COMPOSE" ]]; then
  echo "  ⏭  sans fichier compose, impossible a verifier"
else
  COMPOSE="$COMPOSE" python3 scripts/lib/check-compose-pgsql.py || KO=1
fi

say "3. Syntaxe du compose"
if [[ "$DOCKER_OK" != "1" ]]; then
  echo "  ⏭  sans demon Docker, impossible a verifier"
elif docker compose config >/dev/null 2>&1; then
  echo "  ✅ docker compose config valide"
else
  echo "  ❌ docker compose config échoue :"
  docker compose config 2>&1 | tail -5
  KO=1
fi

say "4. Conteneurs"
if [[ "$DOCKER_OK" == "1" ]]; then
  docker compose ps 2>/dev/null || true
else
  echo "  ⏭"
fi

say "5. pgvector dans PostgreSQL"
if [[ "$DOCKER_OK" != "1" ]]; then
  echo "  ⏭  sans demon Docker, impossible a verifier"
elif docker compose exec -T pgsql psql -U sail -d laravel -tAc \
   "SELECT extversion FROM pg_extension WHERE extname='vector';" 2>/dev/null | grep -qE '^[0-9]'; then
  echo "  ✅ extension vector installée"
else
  echo "  ⚠️  extension vector absente. Après 'sail up -d' :"
  echo "     ./vendor/bin/sail psql -U sail -d laravel -c 'CREATE EXTENSION IF NOT EXISTS vector;'"
fi

say "Verdict"
[[ "$KO" == "0" ]] && echo "  ✅ Sail opérationnel" || echo "  ❌ Voir les ❌ ci-dessus"
