#!/usr/bin/env bash
# ============================================================
#  02-new-key.sh — cree une cle API "sk-..." pour une appli
#  Usage :  ./scripts/02-new-key.sh                       (alias flowise-local)
#           ./scripts/02-new-key.sh n8n-production
#           ./scripts/02-new-key.sh demo 2                 (budget 2 $)
#  La cle est aussi ecrite dans api-keys.local.txt (non versionne)
# ============================================================
set -euo pipefail
cd "$(dirname "$0")/.."

if [[ -f .env ]]; then set -a; source .env; set +a; fi
: "${LITELLM_MASTER_KEY:?LITELLM_MASTER_KEY manquante : lance bootstrap.sh}"

ALIAS="${1:-${DEFAULT_KEY_ALIAS:-flowise-local}}"
BUDGET="${2:-${DEFAULT_KEY_MAX_BUDGET:-5}}"
URL="http://127.0.0.1:${LITELLM_PORT:-4000}"
MODELE_AUTORISES='["mistral-small","mistral","mistral-nemo","deepseek-r1","deepseek-r1-32b","deepseek-coder","embeddings"]'

REPONSE="$(curl -sS -X POST "${URL}/key/generate" \
  -H "Authorization: Bearer ${LITELLM_MASTER_KEY}" \
  -H "Content-Type: application/json" \
  -d "{
        \"key_alias\": \"${ALIAS}\",
        \"models\": ${MODELE_AUTORISES},
        \"max_budget\": ${BUDGET},
        \"budget_duration\": \"30d\",
        \"rpm_limit\": 120,
        \"metadata\": {\"service\": \"${ALIAS}\", \"poste\": \"local\"}
      }")"

CLE="$(printf '%s' "$REPONSE" | jq -r '.key // empty' 2>/dev/null || true)"
if [[ -z "$CLE" ]]; then
  echo "Echec de creation de la cle. Reponse du proxy :" >&2
  echo "$REPONSE" >&2
  echo >&2
  echo "Pistes : le proxy tourne-t-il ? (docker compose ps)" >&2
  echo "         la base Postgres est-elle prete ? (docker compose logs postgres)" >&2
  exit 1
fi

echo "$CLE" > .last-key
{
  echo "# $(date '+%Y-%m-%d %H:%M')  alias=${ALIAS}  budget=${BUDGET}\$"
  echo "${ALIAS}=${CLE}"
} >> api-keys.local.txt
chmod 600 api-keys.local.txt

printf '\n\033[1;32mCle API creee pour "%s" :\033[0m\n' "$ALIAS"
printf '  \033[1;33m%s\033[0m\n\n' "$CLE"
echo "A coller dans Flowise / n8n :"
echo "  Base URL : ${URL}/v1"
echo "  API Key  : ${CLE}"
echo
echo "A revoquer plus tard :  ./scripts/07-revoke-key.sh ${ALIAS}"
