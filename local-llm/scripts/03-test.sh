#!/usr/bin/env bash
# ============================================================
#  03-test.sh — verifie la chaine complete en 5 tests
#  Usage :  ./scripts/03-test.sh              (utilise .last-key)
#           ./scripts/03-test.sh sk-xxxxx
# ============================================================
set -uo pipefail
cd "$(dirname "$0")/.."

if [[ -f .env ]]; then set -a; source .env; set +a; fi
URL="http://127.0.0.1:${LITELLM_PORT:-4000}"
CLE="${1:-$(cat .last-key 2>/dev/null || true)}"
MODELE="${MODELE_TEST:-mistral-small}"
PASS=0; FAIL=0
res() { if [[ "$1" -eq 0 ]]; then echo "  OK   $2"; PASS=$((PASS+1)); else echo "  ECHEC $2"; FAIL=$((FAIL+1)); fi; }

echo "== 1. Le proxy repond =="
curl -sf "${URL}/health/liveliness" >/dev/null; res $? "GET /health/liveliness"

echo "== 2. La cle est acceptee, la liste des modeles arrive =="
if [[ -n "${CLE}" ]]; then
  curl -sf "${URL}/v1/models" -H "Authorization: Bearer ${CLE}" \
    | jq -r '.data[].id' | sed 's/^/       - /'
  res ${PIPESTATUS[0]} "GET /v1/models"
else
  echo "  (aucune cle fournie : lance 02-new-key.sh)"; FAIL=$((FAIL+1))
fi

echo "== 3. Une mauvaise cle est bien refusee =="
CODE="$(curl -s -o /dev/null -w '%{http_code}' "${URL}/v1/models" -H 'Authorization: Bearer sk-invalide')"
[[ "$CODE" == "401" ]]; res $? "cle invalide -> HTTP ${CODE} (attendu 401)"

echo "== 4. Chat completion sur ${MODELE} =="
if [[ -n "${CLE}" ]]; then
  REP="$(curl -sS "${URL}/v1/chat/completions" \
    -H "Authorization: Bearer ${CLE}" -H 'Content-Type: application/json' \
    -d "{\"model\":\"${MODELE}\",\"messages\":[{\"role\":\"user\",\"content\":\"Reponds en une phrase : qu'est-ce qu'un mentor ?\"}],\"temperature\":0.2,\"max_tokens\":120}")"
  TEXTE="$(printf '%s' "$REP" | jq -r '.choices[0].message.content // empty')"
  if [[ -n "$TEXTE" ]]; then
    res 0 "reponse recue"
    echo "       >> $(printf '%s' "$TEXTE" | head -c 300 | tr '\n' ' ')"
  else
    res 1 "pas de contenu"; echo "$REP" | head -20 | sed 's/^/       /'
  fi
else
  FAIL=$((FAIL+1))
fi

echo "== 5. Streaming (SSE) =="
if [[ -n "${CLE}" ]]; then
  N="$(curl -sN "${URL}/v1/chat/completions" \
    -H "Authorization: Bearer ${CLE}" -H 'Content-Type: application/json' \
    -d "{\"model\":\"${MODELE}\",\"stream\":true,\"max_tokens\":40,\"messages\":[{\"role\":\"user\",\"content\":\"Compte de 1 a 5.\"}]}" \
    | grep -c '^data: ')"
  [[ "$N" -gt 0 ]]; res $? "streaming (${N} evenements recus)"
else
  FAIL=$((FAIL+1))
fi

echo
echo "Resultat : ${PASS} OK / ${FAIL} echec(s)"
[[ "$FAIL" -eq 0 ]] || { echo "Voir : docker compose logs --tail=50 litellm"; exit 1; }
