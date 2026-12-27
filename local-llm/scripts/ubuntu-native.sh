#!/usr/bin/env bash
# ============================================================
#  ubuntu-native.sh — variante SANS Docker pour Ubuntu
#    Ollama (service systemd) + LiteLLM (service systemd --user)
#    -> demarre automatiquement au boot, cle API statique
#
#  Usage :  ./scripts/ubuntu-native.sh [light|standard|heavy]
# ============================================================
set -euo pipefail
cd "$(dirname "$0")/.."
# shellcheck source=_common.sh
source scripts/_common.sh
RACINE="$(pwd)"
CONFIG="${LITELLM_CONFIG:-litellm/config.natif.yaml}"
PROFIL="${1:-standard}"
bleu() { printf '\033[1;34m%s\033[0m\n' "$*"; }
ok()   { printf '\033[1;32m%s\033[0m\n' "$*"; }
jaune(){ printf '\033[1;33m%s\033[0m\n' "$*"; }

# ---------- 1. Ollama ----------
bleu "1/5  Ollama"
if command -v ollama >/dev/null 2>&1; then
  ok "   deja installe : $(ollama --version 2>/dev/null | head -1)"
else
  curl -fsSL https://ollama.com/install.sh | sh
fi

# le script officiel cree le service systemd "ollama"
if systemctl list-unit-files 2>/dev/null | grep -q '^ollama.service'; then
  sudo systemctl enable --now ollama >/dev/null 2>&1 || true
  ok "   service systemd 'ollama' actif"
else
  jaune "   service systemd absent : demarrage manuel en arriere-plan"
  pgrep -x ollama >/dev/null || nohup ollama serve >/tmp/ollama.log 2>&1 &
fi

for i in $(seq 1 30); do
  curl -sf http://127.0.0.1:11434/api/tags >/dev/null 2>&1 && break
  sleep 1
done
curl -sf http://127.0.0.1:11434/api/tags >/dev/null 2>&1 \
  || { echo "Ollama ne repond pas : sudo journalctl -u ollama -n 50"; exit 1; }
ok "   API Ollama sur http://127.0.0.1:11434"

# ---------- 2. ressources ----------
bleu "2/5  Ressources"
RAM_GO=$(awk '/MemTotal/{printf "%d", $2/1024/1024}' /proc/meminfo)
echo "   RAM : ${RAM_GO} Go | CPU : $(nproc) threads"
if command -v nvidia-smi >/dev/null 2>&1; then
  echo "   GPU : $(nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | head -1)"
else
  jaune "   Pas de GPU NVIDIA detecte : inference CPU (lent sur les gros modeles)."
fi
[[ "$PROFIL" == "standard" && "$RAM_GO" -lt 12 ]] && { jaune "   -> profil 'light'"; PROFIL="light"; }

# ---------- 3. modeles ----------
bleu "3/5  Modeles (profil: ${PROFIL})"
case "$PROFIL" in
  light)    LISTE="${MODELES_LIGHT:-mistral:7b deepseek-r1:1.5b nomic-embed-text}" ;;
  standard) LISTE="${MODELES_STANDARD:-mistral-small:24b deepseek-r1:8b nomic-embed-text}" ;;
  heavy)    LISTE="${MODELES_HEAVY:-mistral-small:24b deepseek-r1:32b nomic-embed-text}" ;;
  *)        LISTE="$PROFIL" ;;
esac
for m in $LISTE; do echo "   -> $m"; ollama pull "$m"; done

# ---------- 4. LiteLLM dans un venv ----------
bleu "4/5  LiteLLM"
command -v python3 >/dev/null || { sudo apt-get update -qq && sudo apt-get install -y -qq python3 python3-venv; }
[[ -d .venv ]] || python3 -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
pip install -q --upgrade pip wheel
pip install -q "litellm[proxy]" uvicorn
ok "   litellm $(.venv/bin/litellm --version 2>/dev/null | head -1) installe dans .venv"

if [[ -f .env.natif ]]; then
  # shellcheck disable=SC1091
  set -a; source .env.natif; set +a
else
  CLE="sk-master-$(openssl rand -hex 24)"
  printf 'LITELLM_MASTER_KEY=%s\n' "$CLE" > .env.natif
  chmod 600 .env.natif
  export LITELLM_MASTER_KEY="$CLE"
fi
echo "$LITELLM_MASTER_KEY" > .last-key
chmod 600 .last-key

# ---------- 5. service systemd utilisateur ----------
bleu "5/5  Service systemd utilisateur 'litellm'"
UNIT_DIR="$HOME/.config/systemd/user"
mkdir -p "$UNIT_DIR"
cat > "$UNIT_DIR/litellm.service" <<UNIT
[Unit]
Description=LiteLLM proxy local (Ollama)
After=network-online.target

[Service]
Type=simple
WorkingDirectory=${RACINE}
EnvironmentFile=${RACINE}/.env.natif
ExecStart=${RACINE}/.venv/bin/litellm --config ${RACINE}/${CONFIG} --port ${LITELLM_PORT:-4000}
Restart=always
RestartSec=3

[Install]
WantedBy=default.target
UNIT

systemctl --user daemon-reload
systemctl --user enable --now litellm.service
# demarre meme sans session ouverte
sudo loginctl enable-linger "$USER" 2>/dev/null || jaune "   (loginctl indisponible : lance 'loginctl enable-linger \$USER' a la main)"

sleep 3
if curl -sf "http://127.0.0.1:${LITELLM_PORT:-4000}/health/liveliness" >/dev/null 2>&1; then
  ok "   LiteLLM actif"
else
  jaune "   LiteLLM pas encore pret : systemctl --user status litellm -n 30"
fi

echo
ok "================= PRET ================="
echo "  Base URL  : http://localhost:${LITELLM_PORT:-4000}/v1"
echo "  API Key   : ${LITELLM_MASTER_KEY}"
echo "  Config    : ${CONFIG}"
echo "  Modeles   : voir /v1/models (./scripts/03-test.sh)"
echo
echo "  Commandes utiles :"
echo "    systemctl --user status litellm"
echo "    journalctl --user -u litellm -f"
echo "    ./scripts/03-test.sh"
echo "======================================="
