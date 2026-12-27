#!/usr/bin/env bash
# ============================================================
#  bootstrap.sh — installe et demarre toute la palette en local
#  Usage :  ./scripts/bootstrap.sh            (profil standard)
#           ./scripts/bootstrap.sh light|heavy
# ============================================================
set -euo pipefail
cd "$(dirname "$0")/.."
# shellcheck source=_common.sh
source scripts/_common.sh

PROFIL="${1:-standard}"
bleu() { printf '\033[1;34m%s\033[0m\n' "$*"; }
ok()   { printf '\033[1;32m%s\033[0m\n' "$*"; }
ko()   { printf '\033[1;31m%s\033[0m\n' "$*" >&2; }

# ---------- 0. prerequis ----------
command -v docker >/dev/null 2>&1 || {
  ko "Docker n'est pas installe."
  echo "  Windows/macOS : https://www.docker.com/products/docker-desktop/"
  echo "  Ubuntu/Debian : curl -fsSL https://get.docker.com | sh"
  exit 1
}
docker compose version >/dev/null 2>&1 || { ko "Docker Compose v2 requis (commande 'docker compose')."; exit 1; }
docker info >/dev/null 2>&1 || { ko "Le demon Docker ne repond pas : demarre Docker Desktop."; exit 1; }

# ---------- 1. .env ----------
if [[ -f .env ]]; then
  ok ".env deja present, je le garde."
else
  bleu "1/5  Creation du .env et generation des secrets..."
  cp .env.example .env
  MASTER="sk-master-$(openssl rand -hex 24)"
  SALT="sk-salt-$(openssl rand -hex 24)"
  PGPASS="$(openssl rand -hex 16)"
  N8NKEY="$(openssl rand -hex 32)"
  FWPASS="$(openssl rand -hex 12)"
  TMP="$(mktemp)"
  sed -e "s|^LITELLM_MASTER_KEY=.*|LITELLM_MASTER_KEY=${MASTER}|" \
      -e "s|^LITELLM_SALT_KEY=.*|LITELLM_SALT_KEY=${SALT}|" \
      -e "s|^POSTGRES_PASSWORD=.*|POSTGRES_PASSWORD=${PGPASS}|" \
      -e "s|^N8N_ENCRYPTION_KEY=.*|N8N_ENCRYPTION_KEY=${N8NKEY}|" \
      -e "s|^FLOWISE_PASSWORD=.*|FLOWISE_PASSWORD=${FWPASS}|" \
      .env > "$TMP" && mv "$TMP" .env
  chmod 600 .env
  ok "   .env cree (chmod 600)."
fi

set -a; # shellcheck disable=SC1091
source .env; set +a
: "${LITELLM_MASTER_KEY:?LITELLM_MASTER_KEY absent du .env}"
PORT="${LITELLM_PORT:-4000}"

# ---------- 2. demarrage ----------
if [[ "${GPU_ACTIF}" -eq 1 ]]; then
  ok "   GPU NVIDIA detecte : override docker-compose.gpu.yml active"
else
  echo "   Pas de GPU NVIDIA : inference CPU (profil 'light' conseille si <12 Go de RAM)"
fi
bleu "2/5  Demarrage d'Ollama, Postgres et LiteLLM..."
docker compose up -d ollama postgres litellm

bleu "3/5  Attente que LiteLLM reponde (peut prendre 30-60 s)..."
for i in $(seq 1 60); do
  if curl -sf "http://127.0.0.1:${PORT}/health/liveliness" >/dev/null 2>&1; then
    ok "   LiteLLM est en ligne."; break
  fi
  [[ $i -eq 60 ]] && { ko "   LiteLLM ne repond pas. Regarde : docker compose logs litellm"; exit 1; }
  sleep 2
done

# ---------- 3. modeles ----------
bleu "4/5  Telechargement des modeles (profil: ${PROFIL})..."
./scripts/01-pull-models.sh "$PROFIL"

# ---------- 4. cle API ----------
bleu "5/5  Creation d'une cle API pour Flowise..."
./scripts/02-new-key.sh "${DEFAULT_KEY_ALIAS:-flowise-local}"

echo
ok "============================== TERMINE =============================="
echo "  URL OpenAI-compatible : http://localhost:${PORT}/v1"
echo "  Modeles disponibles   : mistral-small, mistral, mistral-nemo,"
echo "                          deepseek-r1, deepseek-r1-32b, deepseek-coder, embeddings"
echo "  Cle maitresse (admin) : ${LITELLM_MASTER_KEY}"
echo "  Cles applicatives     : voir le fichier api-keys.local.txt"
echo
echo "  Flowise : ./scripts/05-start-flowise.sh   -> http://localhost:${FLOWISE_PORT:-3000}"
echo "  n8n     : ./scripts/06-start-n8n.sh       -> http://localhost:${N8N_PORT:-5678}"
echo "  Tests   : ./scripts/03-test.sh"
echo "===================================================================="
