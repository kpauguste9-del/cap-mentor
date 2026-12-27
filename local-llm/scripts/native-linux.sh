#!/usr/bin/env bash
# ============================================================
#  native-linux.sh — tout installer SANS Docker (Linux / macOS)
#  Ollama natif + LiteLLM en Python, expose sur :4000 avec cle API
#  Usage :  ./scripts/native-linux.sh [light|standard|heavy]
# ============================================================
set -euo pipefail
cd "$(dirname "$0")/.."
PROFIL="${1:-standard}"
bleu() { printf '\033[1;34m%s\033[0m\n' "$*"; }
ok()   { printf '\033[1;32m%s\033[0m\n' "$*"; }

# ---------- 1. Ollama ----------
bleu "1/4  Installation d'Ollama"
if command -v ollama >/dev/null 2>&1; then
  ok "   deja installe : $(ollama --version 2>/dev/null | head -1)"
else
  case "$(uname -s)" in
    Darwin) brew install ollama ;;
    Linux)  curl -fsSL https://ollama.com/install.sh | sh ;;
    *)      echo "OS non gere, installe Ollama a la main : https://ollama.com/download"; exit 1 ;;
  esac
fi

# ---------- 2. serveur Ollama ----------
bleu "2/4  Demarrage du serveur Ollama (11434)"
if curl -sf http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  ok "   serveur deja actif"
else
  brew services start ollama >/dev/null 2>&1 || true     # macOS
  if ! curl -sf http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
    nohup ollama serve >/tmp/ollama.log 2>&1 &
    for i in $(seq 1 30); do
      curl -sf http://127.0.0.1:11434/api/tags >/dev/null 2>&1 && break
      sleep 1
    done
  fi
  curl -sf http://127.0.0.1:11434/api/tags >/dev/null 2>&1 \
    && ok "   serveur actif" \
    || { echo "Ollama ne demarre pas, voir /tmp/ollama.log"; exit 1; }
fi

# ---------- 3. modeles ----------
bleu "3/4  Telechargement des modeles (profil: ${PROFIL})"
case "$PROFIL" in
  light)    LISTE="mistral:7b" ;;
  standard) LISTE="mistral-small:24b deepseek-r1:8b nomic-embed-text" ;;
  heavy)    LISTE="mistral-small:24b deepseek-r1:32b nomic-embed-text" ;;
  *)        LISTE="$PROFIL" ;;
esac
for m in $LISTE; do
  echo "   -> $m"
  ollama pull "$m"
done

# ---------- 4. LiteLLM ----------
bleu "4/4  Installation de LiteLLM (passerelle OpenAI + cle API)"
command -v python3 >/dev/null || { echo "python3 requis"; exit 1; }
[[ -d .venv ]] || python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q --upgrade pip
pip install -q "litellm[proxy]" "uvicorn"

if [[ -f .env.natif ]]; then
  # shellcheck disable=SC1091
  set -a; source .env.natif; set +a
else
  CLE="sk-master-$(openssl rand -hex 24)"
  printf 'LITELLM_MASTER_KEY=%s\n' "$CLE" > .env.natif
  chmod 600 .env.natif
fi
ok "   cle maitresse : ${LITELLM_MASTER_KEY}"
echo "$LITELLM_MASTER_KEY" > .last-key

echo
ok "================= TOUT EST PRET ================="
echo "  Flowise / n8n : Base URL = http://localhost:4000/v1"
echo "                  API Key  = ${LITELLM_MASTER_KEY}"
echo
echo "  Demarrer la passerelle (garde ce terminal ouvert) :"
echo "    source .venv/bin/activate && \\"
echo "    export LITELLM_MASTER_KEY=\$(grep -o 'sk-[a-f0-9]*' .env.natif) && \\"
echo "    litellm --config litellm/config.natif.yaml --port 4000"
echo "================================================="
