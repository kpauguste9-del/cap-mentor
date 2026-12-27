#!/usr/bin/env bash
# ============================================================
#  01-pull-models.sh — telecharge les modeles dans Ollama (Docker)
#  Usage :  ./scripts/01-pull-models.sh                 -> profil standard
#           ./scripts/01-pull-models.sh light|heavy
#           ./scripts/01-pull-models.sh "mistral:7b deepseek-r1:1.5b"
# ============================================================
set -euo pipefail
cd "$(dirname "$0")/.."
# shellcheck source=_common.sh
source scripts/_common.sh

PROFIL="${1:-standard}"
case "$PROFIL" in
  light)    LISTE="${MODELES_LIGHT:-mistral:7b}" ;;
  standard) LISTE="${MODELES_STANDARD:-mistral-small:24b deepseek-r1:8b nomic-embed-text}" ;;
  heavy)    LISTE="${MODELES_HEAVY:-mistral-small:24b deepseek-r1:32b nomic-embed-text}" ;;
  *)        LISTE="$PROFIL" ;;   # liste explicite passee en argument
esac

echo "Modeles a installer : $LISTE"
for m in $LISTE; do
  printf '\n\033[1;34m>> %s\033[0m\n' "$m"
  docker compose exec -T ollama ollama pull "$m"
done

printf '\n\033[1;32mInstalles :\033[0m\n'
docker compose exec -T ollama ollama list
printf '\nEspace disque utilise :\n'
docker system df --format 'table {{.Type}}\t{{.Size}}\t{{.Reclaimable}}' 2>/dev/null || true
