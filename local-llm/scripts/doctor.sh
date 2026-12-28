#!/usr/bin/env bash
# ============================================================
#  doctor.sh — ou en est l'installation ? (lecture seule)
#  Verifie chaque couche : Ollama -> modeles -> venv -> cle ->
#  service -> HTTP, puis dit quoi faire.
# ============================================================
set -uo pipefail

OK=0; KO=0
ok()   { printf '\033[1;32m  OK   %s\033[0m\n' "$*"; OK=$((OK+1)); }
ko()   { printf '\033[1;31m  KO   %s\033[0m\n' "$*"; KO=$((KO+1)); }
info() { printf '       %s\n' "$*"; }
titre(){ printf '\n\033[1;34m%s\033[0m\n' "$*"; }

PORT="${GATEWAY_PORT:-4000}"
CONF="${XDG_CONFIG_HOME:-$HOME/.config}/mini-gateway"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}/mini-gateway"
CLE=""

titre "1. Ollama"
if command -v ollama >/dev/null 2>&1; then
  ok "binaire present : $(ollama --version 2>/dev/null | head -1)"
else
  ko "ollama non installe (interruption pendant l'etape 1/5)"
fi
if systemctl list-unit-files 2>/dev/null | grep -q '^ollama.service'; then
  ETAT=$(systemctl is-active ollama 2>/dev/null)
  [[ "$ETAT" == "active" ]] && ok "service systemd ollama : active" \
                            || ko "service systemd ollama : ${ETAT:-inconnu} (sudo systemctl start ollama)"
else
  ko "service ollama absent"
fi
if curl -sf http://127.0.0.1:11434/api/tags >/dev/null 2>&1; then
  ok "API Ollama repond sur 11434"
else
  ko "API Ollama injoignable"
fi
TAILLE=$(sudo du -sh /usr/local/lib/ollama 2>/dev/null | cut -f1)
[[ -n "$TAILLE" ]] && info "bibliotheques : ${TAILLE}"

titre "2. Modeles"
if command -v ollama >/dev/null 2>&1; then
  MODELES=$(ollama list 2>/dev/null | awk 'NR>1{print $1}')
  if [[ -n "$MODELES" ]]; then
    echo "$MODELES" | sed 's/^/       - /'
    echo "$MODELES" | grep -q '^deepseek-r1:1.5b$'  && ok "deepseek-r1:1.5b present" || ko "deepseek-r1:1.5b manquant"
    echo "$MODELES" | grep -q '^nomic-embed-text'   && ok "nomic-embed-text present" || ko "nomic-embed-text manquant"
  else
    ko "aucun modele telecharge"
  fi
fi

titre "3. Passerelle Python"
if [[ -x "$DATA/venv/bin/python" ]]; then
  ok "venv : $DATA/venv"
  if "$DATA/venv/bin/python" -c "import fastapi, uvicorn, httpx" 2>/dev/null; then
    ok "dependances installees (fastapi, uvicorn, httpx)"
  else
    ko "dependances manquantes ($DATA/venv/bin/pip install -r .../requirements.txt)"
  fi
else
  ko "venv absent : $DATA/venv"
fi

titre "4. Cle API"
if [[ -f "$CONF/env" ]]; then
  # shellcheck disable=SC1091
  set -a; source "$CONF/env" 2>/dev/null; set +a
  CLE="${GATEWAY_API_KEY:-}"
  if [[ "$CLE" == sk-* ]]; then
    ok "cle presente : ${CLE:0:12}..."
  else
    ko "GATEWAY_API_KEY absente ou invalide dans $CONF/env"
  fi
else
  ko "fichier de configuration absent : $CONF/env"
fi

titre "5. Service mini-gateway"
if systemctl --user list-unit-files 2>/dev/null | grep -q 'mini-gateway.service'; then
  ETAT=$(systemctl --user is-active mini-gateway 2>/dev/null)
  if [[ "$ETAT" == "active" ]]; then
    ok "service utilisateur : active"
  else
    ko "service utilisateur : ${ETAT:-inconnu} (systemctl --user start mini-gateway)"
    systemctl --user status mini-gateway --no-pager -n 3 2>/dev/null | tail -4 | sed 's/^/       /'
  fi
else
  ko "service mini-gateway non installe"
fi

titre "6. Reponse HTTP"
CODE=$(curl -s -o /dev/null -w '%{http_code}' "http://127.0.0.1:${PORT}/health/liveliness" 2>/dev/null)
[[ "$CODE" == "200" ]] && ok "GET /health/liveliness -> 200" || ko "GET /health/liveliness -> ${CODE:-pas de reponse}"
if [[ -n "$CLE" ]]; then
  CODE=$(curl -s -o /dev/null -w '%{http_code}' -H "Authorization: Bearer ${CLE}" "http://127.0.0.1:${PORT}/v1/models" 2>/dev/null)
  [[ "$CODE" == "200" ]] && ok "GET /v1/models avec cle -> 200" || ko "GET /v1/models -> ${CODE}"
fi

titre "7. Disque"
df -h / | tail -1 | sed 's/^/       /'

titre "Verdict"
if [[ "$KO" -eq 0 ]]; then
  printf '\033[1;32m  Tout est installe et fonctionne.\033[0m\n'
  echo "  Base URL : http://localhost:${PORT}/v1"
  echo "  API Key  : ${CLE:0:12}... (fichier ${CONF}/env)"
else
  printf '\033[1;33m  %s point(s) a corriger.\033[0m\n' "$KO"
  echo "  Reprise : bash ~/cap-mentor-llm/local-llm/mini-gateway/install.sh"
  echo "  (le script reprend ou il s'est arrete, sans re-telecharger)"
fi
echo
