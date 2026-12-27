#!/usr/bin/env bash
# ============================================================
#  tune-lowram.sh — reglages pour machine a RAM limitee (8 Go)
#   1. swap de secours (evite le "Killed" de l'OOM killer)
#   2. swappiness bas (le modele reste en RAM)
#   3. Ollama : 1 seul modele charge, keep_alive court,
#      flash attention + cache KV quantifie (moins de RAM)
#
#  Usage : ./scripts/tune-lowram.sh [--no-swap]
# ============================================================
set -euo pipefail
cd "$(dirname "$0")/.."
# shellcheck source=_common.sh
source scripts/_common.sh

NO_SWAP=0
[[ "${1:-}" == "--no-swap" ]] && NO_SWAP=1

bleu() { printf '\033[1;34m%s\033[0m\n' "$*"; }
ok()   { printf '\033[1;32m%s\033[0m\n' "$*"; }
jaune(){ printf '\033[1;33m%s\033[0m\n' "$*"; }
ko()   { printf '\033[1;31m%s\033[0m\n' "$*" >&2; }

RAM_GO=$(awk '/MemTotal/{printf "%d", $2/1024/1024}' /proc/meminfo)
DISPO_GO=$(awk '/MemAvailable/{printf "%.1f", $2/1024/1024}' /proc/meminfo)
have_systemd() { command -v systemctl >/dev/null 2>&1 && [[ -d /run/systemd/system ]]; }
has_sudo()     { command -v sudo >/dev/null 2>&1; }

echo "RAM totale : ${RAM_GO} Go | disponible : ${DISPO_GO} Go"
echo

# ---------- 1. swap ----------
bleu "1/3  Memoire d'echange (swap)"
SWAP_ACTUEL=0
if command -v swapon >/dev/null 2>&1; then
  SWAP_ACTUEL=$(swapon --show=NAME --noheadings 2>/dev/null | wc -l || echo 0)
fi
if [[ "$SWAP_ACTUEL" -gt 0 ]]; then
  ok "   swap deja actif :"
  swapon --show | sed 's/^/     /'
elif [[ "$NO_SWAP" -eq 1 ]]; then
  jaune "   --no-swap : ignore."
elif ! has_sudo; then
  jaune "   sudo absent : cree le swap a la main si besoin (voir README)."
elif [[ "$RAM_GO" -ge 16 ]]; then
  ok "   ${RAM_GO} Go de RAM : pas de swap necessaire."
else
  jaune "   Creation d'un swapfile de 8 Go (peut prendre 1-2 min)..."
  sudo fallocate -l 8G /swapfile 2>/dev/null || sudo dd if=/dev/zero of=/swapfile bs=1M count=8192 status=none
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile >/dev/null
  sudo swapon /swapfile
  grep -q '^/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
  ok "   8 Go de swap actives (permanent : ligne ajoutee a /etc/fstab)."
fi

# swappiness bas : on ne veut pas swapper le modele pendant l'inference
if has_sudo && have_systemd; then
  echo 'vm.swappiness=10' | sudo tee /etc/sysctl.d/99-local-llm.conf >/dev/null
  sudo sysctl -q -p /etc/sysctl.d/99-local-llm.conf
  ok "   vm.swappiness=10"
fi

# ---------- 2. Ollama ----------
bleu "2/3  Reglages Ollama (1 modele a la fois, peu de cache)"
REGLAGES=(
  "OLLAMA_KEEP_ALIVE=5m"
  "OLLAMA_MAX_LOADED_MODELS=1"
  "OLLAMA_NUM_PARALLEL=1"
  "OLLAMA_FLASH_ATTENTION=1"
  "OLLAMA_KV_CACHE_TYPE=q8_0"
)

if have_systemd && systemctl list-unit-files 2>/dev/null | grep -q '^ollama.service'; then
  DROPIN=/etc/systemd/system/ollama.service.d/lowram.conf
  if has_sudo; then
    sudo mkdir -p "$(dirname "$DROPIN")"
    { echo "# genere par scripts/tune-lowram.sh (machine ${RAM_GO} Go)"; echo "[Service]"; } | sudo tee "$DROPIN" >/dev/null
    for r in "${REGLAGES[@]}"; do echo "Environment=\"${r}\"" | sudo tee -a "$DROPIN" >/dev/null; done
    sudo systemctl daemon-reload
    sudo systemctl restart ollama
    ok "   service systemd 'ollama' regle et redemarre"
    for i in $(seq 1 20); do curl -sf http://127.0.0.1:11434/api/tags >/dev/null 2>&1 && break; sleep 1; done
  else
    jaune "   sudo requis pour regler le service ollama. A faire a la main :"
    echo "     sudo systemctl edit ollama   # puis ajoute les lignes Environment=... du tableau ci-dessous"
  fi

elif command -v docker >/dev/null 2>&1 && docker ps --format '{{.Names}}' 2>/dev/null | grep -qx 'ollama'; then
  # mode Docker : on ecrit dans .env (docker compose relit les variables)
  [[ -f .env ]] || cp .env.example .env
  for r in "${REGLAGES[@]}"; do
    cle="${r%%=*}"; val="${r#*=}"
    if grep -q "^${cle}=" .env; then
      sed -i.tmp "s|^${cle}=.*|${cle}=${val}|" .env && rm -f .env.tmp
    else
      echo "${cle}=${val}" >> .env
    fi
  done
  docker compose up -d ollama >/dev/null
  ok "   conteneur ollama recree avec les reglages (dans .env)"
else
  jaune "   Ollama non detecte (ni service systemd, ni conteneur) : lance l'installation d'abord."
fi

echo "   Reglages appliques :"
for r in "${REGLAGES[@]}"; do echo "     - ${r}"; done

# ---------- 3. conseils ----------
bleu "3/3  A savoir sur une machine 8 Go"
cat <<'CONSEILS'
   - Effet memoire : les 5 reglages ci-dessus evitent qu'Ollama charge deux
     modeles en parallele (la cause n°1 de "Killed" / PC qui rame).
   - Un seul gros process a la fois : Flowise (Node ~800 Mo) OU n8n (~400 Mo),
     pas les deux + un modele 7B. Le 1.5B, lui, passe partout.
   - Choisis deepseek-r1 (=1.5B) pour les tests d'automatisation, et
     mistral (=7B) pour les generations ou tu peux attendre.
   - Ferme Chrome pendant une generation 7B : 1 onglet = 300 Mo.
CONSEILS

ok "Termine. Teste avec : ./scripts/03-test.sh"
