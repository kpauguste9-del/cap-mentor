#!/usr/bin/env bash
# ============================================================
#  _common.sh — helper partage par les scripts
#  - se place a la racine du projet
#  - charge .env
#  - detecte un GPU NVIDIA et selectionne l'override docker
#  A sourcer : source "$(dirname "$0")/_common.sh"
# ============================================================
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_DIR"

if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

GPU_ACTIF=0
if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi -L >/dev/null 2>&1; then
  GPU_ACTIF=1
  export COMPOSE_FILE="docker-compose.yml:docker-compose.gpu.yml"
else
  export COMPOSE_FILE="docker-compose.yml"
fi
export GPU_ACTIF PROJECT_DIR
