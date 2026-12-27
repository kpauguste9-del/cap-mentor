#!/usr/bin/env bash
# ============================================================
#  ubuntu-docker.sh — prepare Ubuntu puis lance toute la palette
#  Installe Docker Engine (depot officiel) + compose plugin,
#  le toolkit NVIDIA si un GPU est present, puis bootstrap.sh.
#
#  Usage :  ./scripts/ubuntu-docker.sh [light|standard|heavy]
# ============================================================
set -euo pipefail
cd "$(dirname "$0")/.."

PROFIL="${1:-standard}"
bleu() { printf '\033[1;34m%s\033[0m\n' "$*"; }
ok()   { printf '\033[1;32m%s\033[0m\n' "$*"; }
jaune(){ printf '\033[1;33m%s\033[0m\n' "$*"; }
ko()   { printf '\033[1;31m%s\033[0m\n' "$*" >&2; }

# ---------- 0. verification de l'OS ----------
if [[ -r /etc/os-release ]]; then
  # shellcheck disable=SC1091
  . /etc/os-release
  echo "Systeme detecte : ${PRETTY_NAME:-inconnu}"
  [[ "${ID:-}" == "ubuntu" ]] || jaune "Ce script vise Ubuntu ; sur ${ID:-?} adapte les URL du depot Docker."
fi
command -v sudo >/dev/null 2>&1 || { ko "sudo est requis."; exit 1; }

# ---------- 1. Docker Engine ----------
bleu "1/4  Docker Engine"
if command -v docker >/dev/null 2>&1; then
  ok "   deja installe : $(docker --version)"
else
  sudo apt-get update -qq
  sudo apt-get install -y -qq ca-certificates curl gnupg
  sudo install -m 0755 -d /etc/apt/keyrings
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
    | sudo gpg --dearmor --yes -o /etc/apt/keyrings/docker.gpg
  sudo chmod a+r /etc/apt/keyrings/docker.gpg
  echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo "$VERSION_CODENAME") stable" \
    | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
  sudo apt-get update -qq
  sudo apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  ok "   Docker installe : $(docker --version)"
fi
sudo systemctl enable --now docker >/dev/null 2>&1 || true

# acces sans sudo
if ! docker info >/dev/null 2>&1; then
  sudo usermod -aG docker "$USER"
  jaune "   Ton utilisateur a ete ajoute au groupe 'docker'."
  jaune "   Deconnecte-toi / reconnecte-toi (ou lance 'newgrp docker'), puis relance :"
  jaune "     ./scripts/ubuntu-docker.sh ${PROFIL}"
  exit 0
fi
ok "   acces a Docker OK (sans sudo)"
docker compose version >/dev/null 2>&1 || { ko "   plugin 'docker compose' absent"; exit 1; }

# ---------- 2. GPU NVIDIA ----------
bleu "2/4  GPU"
if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi -L >/dev/null 2>&1; then
  ok "   GPU detecte : $(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)"
  if ! command -v nvidia-ctk >/dev/null 2>&1; then
    bleu "   Installation du NVIDIA Container Toolkit..."
    curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey \
      | sudo gpg --dearmor --yes -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
    curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list \
      | sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' \
      | sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list >/dev/null
    sudo apt-get update -qq
    sudo apt-get install -y -qq nvidia-container-toolkit
    sudo nvidia-ctk runtime configure --runtime=docker
    sudo systemctl restart docker
  fi
  ok "   toolkit NVIDIA pret (override GPU active automatiquement)"
else
  jaune "   Pas de pilote NVIDIA actif -> Ollama tournera sur CPU."
  if lspci 2>/dev/null | grep -qi nvidia; then
    jaune "   Une carte NVIDIA est presente. Pour l'activer :"
    jaune "     sudo ubuntu-drivers install && sudo reboot"
    jaune "   puis relance ce script."
  fi
  jaune "   Sans GPU, utilise le profil 'light' (mistral:7b) : ./scripts/ubuntu-docker.sh light"
fi

# ---------- 3. memoire disponible ----------
bleu "3/4  Ressources"
RAM_GO=$(awk '/MemTotal/{printf "%d", $2/1024/1024}' /proc/meminfo)
echo "   RAM : ${RAM_GO} Go   |   CPU : $(nproc) threads"
[[ "$PROFIL" == "standard" && "$RAM_GO" -lt 12 ]] && {
  jaune "   Moins de 12 Go de RAM : je bascule sur le profil 'light'."
  PROFIL="light"
}

# ---------- 4. bootstrap ----------
bleu "4/4  Installation des modeles et de la passerelle (profil: ${PROFIL})"
exec ./scripts/bootstrap.sh "$PROFIL"
