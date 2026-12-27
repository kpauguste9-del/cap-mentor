#!/usr/bin/env bash
# ============================================================
#  07-revoke-key.sh — desactive une cle (par alias ou par valeur)
#  Usage : ./scripts/07-revoke-key.sh flowise-local
#          ./scripts/07-revoke-key.sh sk-abc123...
# ============================================================
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -f .env ]]; then set -a; source .env; set +a; fi
CIBLE="${1:?usage: 07-revoke-key.sh <alias|cle>}"
URL="http://127.0.0.1:${LITELLM_PORT:-4000}"

if [[ "$CIBLE" == sk-* ]]; then
  CORPS="{\"keys\":[\"${CIBLE}\"]}"
else
  # revocation par alias (LiteLLM retrouve la cle tout seul)
  CORPS="{\"key_aliases\":[\"${CIBLE}\"]}"
fi
curl -sS -X POST "${URL}/key/delete" \
  -H "Authorization: Bearer ${LITELLM_MASTER_KEY}" \
  -H "Content-Type: application/json" \
  -d "$CORPS" | jq . 2>/dev/null || true
echo "Cle '${CIBLE}' traitee. Verifie avec ./scripts/04-list-keys.sh"
