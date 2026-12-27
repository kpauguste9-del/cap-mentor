#!/usr/bin/env bash
# ============================================================
#  04-list-keys.sh — liste les cles, leur usage et leur budget
# ============================================================
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -f .env ]]; then set -a; source .env; set +a; fi
URL="http://127.0.0.1:${LITELLM_PORT:-4000}"
curl -sS "${URL}/key/list?return_full_object=true&size=50" \
  -H "Authorization: Bearer ${LITELLM_MASTER_KEY}" \
| jq -r '
  (.keys // .data // .) | (if type=="array" then . else [.] end)
  | (.[] | select(type=="object"))
  | [ (.key_alias // "?"), ((.spend // 0)|tostring)+"$", ((.max_budget // "-")|tostring)+"$", ((.models // [])|join(",")) ]
  | @tsv' 2>/dev/null \
| column -t -s $'\t' 2>/dev/null || echo "(aucune cle ou reponse inattendue)"
