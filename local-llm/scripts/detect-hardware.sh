#!/usr/bin/env bash
# ============================================================
#  detect-hardware.sh — que peut encaisser cette machine ?
#  Affiche RAM, CPU, GPU, disque puis recommande un profil.
# ============================================================
set -uo pipefail
vert() { printf '\033[1;32m%s\033[0m\n' "$*"; }
bleu() { printf '\033[1;34m%s\033[0m\n' "$*"; }

RAM_GO=$(awk '/MemTotal/{printf "%d", $2/1024/1024}' /proc/meminfo)
CPU_MODELE=$(awk -F': ' '/model name/{print $2; exit}' /proc/cpuinfo)
CPU_THREADS=$(nproc)

VRAM_GO=0
GPU_NOM="aucun"
if command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi -L >/dev/null 2>&1; then
  GPU_NOM=$(nvidia-smi --query-gpu=name --format=csv,noheader | head -1)
  VRAM_MO=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -1)
  VRAM_GO=$(awk -v m="$VRAM_MO" 'BEGIN{printf "%d", m/1024}')
elif command -v rocm-smi >/dev/null 2>&1; then
  GPU_NOM="AMD (ROCm)"; VRAM_GO=0
fi

DISQUE_LIBRE=$(df -h . | awk 'NR==2{print $4}')

bleu "================ MATERIEL ================"
printf '  CPU        : %s (%s threads)\n' "${CPU_MODELE:-?}" "$CPU_THREADS"
printf '  RAM        : %s Go\n' "$RAM_GO"
printf '  GPU        : %s\n' "$GPU_NOM"
[[ "$VRAM_GO" -gt 0 ]] && printf '  VRAM       : %s Go\n' "$VRAM_GO"
printf '  Disque libre (dossier courant) : %s\n' "$DISQUE_LIBRE"
echo

bleu "================ RECOMMANDATION ================"
PROFIL="light"
if [[ "$VRAM_GO" -ge 20 ]]; then
  PROFIL="heavy"
elif [[ "$VRAM_GO" -ge 8 ]]; then
  PROFIL="standard"
elif [[ "$RAM_GO" -ge 24 ]]; then
  PROFIL="standard"
elif [[ "$RAM_GO" -ge 14 ]]; then
  PROFIL="standard (le plus lent)"
fi

case "$PROFIL" in
  light)    MODELES="mistral:7b (≈4,5 Go) — rapide meme en CPU" ;;
  standard) MODELES="mistral-small:24b + deepseek-r1:8b (≈20 Go)" ;;
  heavy)    MODELES="mistral-small:24b + deepseek-r1:32b (≈35 Go)" ;;
esac

vert "  Profil conseille : ${PROFIL}"
echo "  Modeles          : ${MODELES}"
echo
echo "  A faire ensuite :"
if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  echo "    ./scripts/bootstrap.sh ${PROFIL%% *}"
else
  echo "    ./scripts/ubuntu-docker.sh ${PROFIL%% *}     # avec Docker"
  echo "    ./scripts/ubuntu-native.sh ${PROFIL%% *}     # sans Docker"
fi
echo
echo "  Repères de taille (Q4) : 7B ≈ 4,5 Go | 8B ≈ 5 Go | 12B ≈ 7,5 Go"
echo "  24B ≈ 14 Go | 32B ≈ 20 Go | 70B ≈ 40 Go"
