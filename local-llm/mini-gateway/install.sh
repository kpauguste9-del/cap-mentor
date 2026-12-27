#!/usr/bin/env bash
# ============================================================
#  install.sh — passerelle legere + Ollama, pour PC 8 Go
#  Installe :
#    - verif d'Ollama (service systemd)
#    - 2 modeles legers (deepseek-r1:1.5b, nomic-embed-text) ~1,5 Go
#    - la passerelle dans un venv (~50 Mo) + cle API
#    - un service systemd utilisateur (demarre au boot)
#
#  Usage : ./mini-gateway/install.sh [--sans-modeles]
# ============================================================
set -euo pipefail
RACINE="$(cd "$(dirname "$0")/.." && pwd)"
cd "$RACINE"

bleu() { printf '\033[1;34m%s\033[0m\n' "$*"; }
ok()   { printf '\033[1;32m%s\033[0m\n' "$*"; }
jaune(){ printf '\033[1;33m%s\033[0m\n' "$*"; }
ko()   { printf '\033[1;31m%s\033[0m\n' "$*" >&2; }

PORT="${GATEWAY_PORT:-4000}"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}/mini-gateway"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}/mini-gateway"
SANS_MODELES=0
[[ "${1:-}" == "--sans-modeles" ]] && SANS_MODELES=1

# ---------- 0. espace disque ----------
LIBRE_GO=$(df -BG --output=avail "$HOME" | tail -1 | tr -dc '0-9')
echo "Espace libre dans \$HOME : ${LIBRE_GO} Go"
if [[ "$LIBRE_GO" -lt 3 ]]; then
  ko "Il faut au moins 3 Go libres (Ollama ~1,5 Go + modeles ~1,5 Go + venv)."
  ko "Lance ./scripts/disk-report.sh pour voir ce qui remplit le disque."
  exit 1
fi

# ---------- 1. Ollama ----------
bleu "1/5  Ollama"
if command -v ollama >/dev/null 2>&1; then
  ok "   deja installe : $(ollama --version 2>/dev/null | head -1)"
else
  jaune "   installation (telechargement ~1,5 Go)..."
  curl -fsSL https://ollama.com/install.sh | sh
fi
# Sans GPU NVIDIA, l'installeur a quand meme pose ~2 Go de libs CUDA/ROCm
# inutilisables : on les retire pour recuperer de la place.
if ! command -v nvidia-smi >/dev/null 2>&1 || ! nvidia-smi -L >/dev/null 2>&1; then
  LIB_OLLAMA=/usr/local/lib/ollama
  if [[ -d "$LIB_OLLAMA" ]]; then
    TAILLE_AVANT=$(sudo du -sm "$LIB_OLLAMA" 2>/dev/null | cut -f1)
    for d in cuda_v11 cuda_v12 cuda_v13 cuda_v13_ggml rocm; do
      if [[ -d "$LIB_OLLAMA/$d" ]]; then
        sudo rm -rf "${LIB_OLLAMA:?}/$d"
        echo "   libs GPU inutiles supprimees : $d"
      fi
    done
    TAILLE_APRES=$(sudo du -sm "$LIB_OLLAMA" 2>/dev/null | cut -f1)
    [[ -n "${TAILLE_AVANT:-}" && -n "${TAILLE_APRES:-}" ]] \
      && ok "   /usr/local/lib/ollama : ${TAILLE_AVANT} Mo -> ${TAILLE_APRES} Mo"
  fi
fi

if systemctl list-unit-files 2>/dev/null | grep -q '^ollama.service'; then
  sudo systemctl enable --now ollama >/dev/null 2>&1 || true
else
  pgrep -x ollama >/dev/null || (nohup ollama serve >/tmp/ollama.log 2>&1 &)
fi
for i in $(seq 1 30); do curl -sf http://127.0.0.1:11434/api/tags >/dev/null 2>&1 && break; sleep 1; done
curl -sf http://127.0.0.1:11434/api/tags >/dev/null 2>&1 \
  && ok "   API sur http://127.0.0.1:11434" \
  || { ko "   Ollama ne repond pas : sudo journalctl -u ollama -n 50"; exit 1; }

# ---------- 2. modeles ----------
bleu "2/5  Modeles legers"
if [[ "$SANS_MODELES" -eq 1 ]]; then
  jaune "   --sans-modeles : ignore"
else
  for m in deepseek-r1:1.5b nomic-embed-text; do
    echo "   -> $m"
    ollama pull "$m"
  done
fi

# ---------- 3. venv ----------
bleu "3/5  Environnement Python (~50 Mo)"
command -v python3 >/dev/null || { sudo apt-get update -qq && sudo apt-get install -y -qq python3 python3-venv; }
mkdir -p "$DATA" "$CONF"

# Avec conda/pyenv actifs, "python3" peut etre un interprete sans module venv.
# On essaie dans l'ordre : python3, puis /usr/bin/python3, puis installation apt.
if [[ ! -x "$DATA/venv/bin/pip" ]]; then
  rm -rf "$DATA/venv"
  if ! python3 -m venv "$DATA/venv" 2>/dev/null; then
    jaune "   python3 ($(python3 -V 2>&1)) n'a pas pu creer le venv, essai avec /usr/bin/python3"
    if ! /usr/bin/python3 -m venv "$DATA/venv" 2>/dev/null; then
      sudo apt-get update -qq
      sudo apt-get install -y -qq python3-venv python3-pip
      /usr/bin/python3 -m venv "$DATA/venv" || { ko "   impossible de creer le venv"; exit 1; }
    fi
  fi
fi
[[ -x "$DATA/venv/bin/pip" ]] || { ko "   venv invalide : $DATA/venv"; exit 1; }
"$DATA/venv/bin/pip" install -q --upgrade pip wheel setuptools
"$DATA/venv/bin/pip" install -q -r "$RACINE/mini-gateway/requirements.txt"
ok "   venv : $DATA/venv"

# ---------- 4. cle API ----------
bleu "4/5  Cle API"
if [[ -f "$CONF/env" ]]; then
  # shellcheck disable=SC1091
  set -a; source "$CONF/env"; set +a
  ok "   cle existante reutilisee"
else
  CLE="sk-local-$(openssl rand -hex 16)"
  cat > "$CONF/env" <<ENV
GATEWAY_API_KEY=${CLE}
OLLAMA_URL=http://127.0.0.1:11434
GATEWAY_PORT=${PORT}
GATEWAY_TIMEOUT=900
ENV
  chmod 600 "$CONF/env"
  ok "   cle generee"
fi
echo "$GATEWAY_API_KEY" > "$RACINE/.last-key"
chmod 600 "$RACINE/.last-key"

# ---------- 5. service systemd ----------
bleu "5/5  Service systemd utilisateur"
UNIT_DIR="$HOME/.config/systemd/user"
mkdir -p "$UNIT_DIR"
cat > "$UNIT_DIR/mini-gateway.service" <<UNIT
[Unit]
Description=Passerelle OpenAI-compatible vers Ollama (cle API)
After=network-online.target ollama.service

[Service]
Type=simple
EnvironmentFile=${CONF}/env
WorkingDirectory=${RACINE}/mini-gateway
ExecStart=${DATA}/venv/bin/python ${RACINE}/mini-gateway/server.py
Restart=always
RestartSec=3

[Install]
WantedBy=default.target
UNIT

systemctl --user daemon-reload
systemctl --user enable --now mini-gateway.service
sudo loginctl enable-linger "$USER" 2>/dev/null || true
sleep 3

if curl -sf "http://127.0.0.1:${PORT}/health/liveliness" >/dev/null 2>&1; then
  ok "   passerelle active"
else
  jaune "   pas encore prete : systemctl --user status mini-gateway -n 30"
fi

echo
ok "================= PRET ================="
echo "  Base URL / Base Path : http://localhost:${PORT}/v1"
echo "  API Key              : ${GATEWAY_API_KEY}"
echo
echo "  Modeles : deepseek-r1 (1.5B) | deepseek-coder (1.3B)"
echo "            mistral (7B, lent)  | embeddings (nomic)"
echo
echo "  Test rapide :"
echo "    curl -s http://localhost:${PORT}/v1/models \\"
echo "      -H 'Authorization: Bearer ${GATEWAY_API_KEY}' | jq -r '.data[].id'"
echo
echo "  Flowise : npx flowise start    (http://localhost:3000)"
echo "  n8n     : npx n8n              (http://localhost:5678)"
echo "  -> un seul a la fois sur 8 Go."
echo
echo "  Espace disque restant :"
df -h / | sed 's/^/    /'
echo "======================================="
