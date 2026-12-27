#!/usr/bin/env bash
# ============================================================
#  ubuntu-8go.sh — installation calibrée pour un PC
#  Core i3 / 8 Go de RAM / sans GPU (Ubuntu)
#
#  Ce que ça fait :
#   1. Ollama natif + modèles légers (mistral:7b, deepseek-r1:1.5b,
#      nomic-embed-text) + LiteLLM en service systemd
#   2. Réglages RAM (swap 8 Go, 1 seul modèle chargé, cache KV quantifié)
#   3. Config LiteLLM dédiée 8 Go (litellm/config.8go.yaml)
#   4. Tests de bout en bout
#
#  Volontairement SANS Docker : sur 8 Go, Docker + Postgres + Flowise
#  + n8n + un modèle, l'OOM killer tue le conteneur.
# ============================================================
set -euo pipefail
cd "$(dirname "$0")/.."

bleu() { printf '\033[1;34m%s\033[0m\n' "$*"; }
ok()   { printf '\033[1;32m%s\033[0m\n' "$*"; }
jaune(){ printf '\033[1;33m%s\033[0m\n' "$*"; }

RAM_GO=$(awk '/MemTotal/{printf "%d", $2/1024/1024}' /proc/meminfo)
echo "Machine detectee : $(awk -F': ' '/model name/{print $2; exit}' /proc/cpuinfo)"
echo "RAM              : ${RAM_GO} Go"
[[ "$RAM_GO" -ge 14 ]] && jaune "Plus de 14 Go : la version Docker (./scripts/ubuntu-docker.sh) est plus confortable."
echo

# ---------- 1. installation ----------
bleu "1/3  Ollama + modeles legers + LiteLLM (service systemd)"
LITELLM_CONFIG=litellm/config.8go.yaml ./scripts/ubuntu-native.sh light

# ---------- 2. reglages RAM ----------
bleu "2/3  Reglages pour 8 Go (swap, cache, modele unique)"
./scripts/tune-lowram.sh

# ---------- 3. tests ----------
bleu "3/3  Tests de la chaine"
./scripts/03-test.sh || jaune "Un test a echoue : voir ci-dessus (souvent le premier chargement d'un modele)."

echo
ok "================= PRET (profil 8 Go) ================="
echo "  Base URL / Base Path : http://localhost:4000/v1"
echo "  API Key              : $(cat .last-key 2>/dev/null || echo 'voir .env.natif')"
echo
echo "  Modeles utilisables :"
echo "    deepseek-r1       -> 1.5B, rapide   (tests Flowise / n8n)"
echo "    deepseek-coder    -> 1.3B, code"
echo "    mistral           -> 7B, lent mais meilleur en redaction"
echo "    deepseek-r1-7b    -> 7B raisonnement"
echo "    embeddings        -> nomic-embed-text (RAG)"
echo
echo "  Flowise : npx flowise start     (http://localhost:3000)"
echo "  n8n     : npx n8n               (http://localhost:5678)"
echo "  -> lance l'un OU l'autre, pas les deux en meme temps sur 8 Go."
echo "====================================================="
