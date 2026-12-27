#!/usr/bin/env bash
# ============================================================
#  05-start-flowise.sh — lance Flowise (profil docker "ui")
# ============================================================
set -euo pipefail
cd "$(dirname "$0")/.."
# shellcheck source=_common.sh
source scripts/_common.sh
docker compose --profile ui up -d flowise
echo "Flowise : http://localhost:${FLOWISE_PORT:-3000}"
echo "Identifiants : ${FLOWISE_USERNAME:-admin} / ${FLOWISE_PASSWORD:-voir .env}"
echo
echo "Sans Docker (Node 20+) :  npx flowise start"
