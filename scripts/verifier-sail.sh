#!/usr/bin/env bash
# ============================================================================
# Vérifie l'installation Sail + pgvector. À lancer APRÈS installer-sail.sh.
# ============================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
say() { printf '\n\033[1m%s\033[0m\n' "$*"; }

# Sans WWWUSER/WWWGROUP, compose affiche deux WARN inutiles (cf. bin/sail).
# shellcheck source=scripts/lib/compose-env.sh
source scripts/lib/compose-env.sh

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
MANQUANTS=""
if [[ "$DOCKER_OK" == "1" ]]; then
  EN_LIGNE="$(docker compose ps --services --status running 2>/dev/null || true)"
  docker compose ps 2>/dev/null || true
  for svc in laravel.test pgsql redis; do
    printf '%s\n' "$EN_LIGNE" | grep -qx "$svc" || MANQUANTS="$MANQUANTS $svc"
  done
  if [[ -z "$MANQUANTS" ]]; then
    echo "  ✅ 3 services en ligne (laravel.test, pgsql, redis)"
  else
    echo "  ⚠️  services non demarres :$MANQUANTS"
    echo "     Lance : ./vendor/bin/sail up -d"
  fi
else
  echo "  ⏭  sans demon Docker, impossible a verifier"
fi

say "5. pgvector dans PostgreSQL"
if [[ "$DOCKER_OK" != "1" ]]; then
  echo "  ⏭  sans demon Docker, impossible a verifier"
elif docker compose exec -T pgsql \
     bash -c 'psql -tA -U "$POSTGRES_USER" -d "$POSTGRES_DB"' 2>/dev/null <<'SQL' | grep -qE '^[0-9]'
SELECT extversion FROM pg_extension WHERE extname = 'vector';
SQL
then
  echo "  ✅ extension vector installée"
else
  echo "  ⚠️  extension vector absente." 
  echo "     bash scripts/activer-pgvector.sh"
fi

say "Verdict"
if [[ "$KO" != "0" ]]; then
  echo "  ❌ Voir les ❌ ci-dessus"
elif [[ "$DOCKER_OK" != "1" ]]; then
  echo "  ⏭  configuration OK, mais demon Docker injoignable : rien n'a pu etre demarre"
elif [[ -n "$MANQUANTS" ]]; then
  echo "  ✅ Configuration Sail valide"
  echo "  ⚠️  mais les conteneurs ne tournent pas encore : ./vendor/bin/sail up -d"
else
  echo "  ✅ Sail opérationnel (configure ET demarre)"
fi
