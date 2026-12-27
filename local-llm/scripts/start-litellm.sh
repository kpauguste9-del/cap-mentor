#!/usr/bin/env bash
# ============================================================
#  start-litellm.sh — demarre la passerelle (mode natif Linux/macOS)
# ============================================================
set -euo pipefail
cd "$(dirname "$0")/.."

[[ -f .env.natif ]] || { echo ".env.natif absent : lance ./scripts/native-linux.sh"; exit 1; }
# shellcheck disable=SC1091
set -a; source .env.natif; set +a
export LITELLM_MASTER_KEY

curl -sf http://127.0.0.1:11434/api/tags >/dev/null 2>&1 || {
  echo "Ollama ne repond pas : demarrage..."
  nohup ollama serve >/tmp/ollama.log 2>&1 &
  sleep 5
}

echo "LiteLLM sur http://localhost:4000/v1  (Ctrl+C pour arreter)"
echo "Cle maitresse : ${LITELLM_MASTER_KEY}"
exec .venv/bin/litellm --config litellm/config.natif.yaml --port 4000
