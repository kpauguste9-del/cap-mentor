#!/usr/bin/env bash
# ============================================================
#  06-start-n8n.sh — lance n8n (profil docker "ui")
# ============================================================
set -euo pipefail
cd "$(dirname "$0")/.."
# shellcheck source=_common.sh
source scripts/_common.sh
docker compose --profile ui up -d n8n
echo "n8n : http://localhost:${N8N_PORT:-5678}"
echo
echo "Import du workflow d'exemple :"
echo "  n8n -> Workflows -> ... -> Import from File -> n8n/workflow-litellm.json"
echo "  puis selectionne la credential 'LiteLLM (header)' et colle ta cle."
echo
echo "Sans Docker (Node 20+) :  N8N_SECURE_COOKIE=false npx n8n"
