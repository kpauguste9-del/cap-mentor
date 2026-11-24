#!/usr/bin/env bash
# ============================================================================
# Installe Laravel Sail (PostgreSQL + Redis en conteneurs) dans le dépôt.
# À lancer APRÈS scripts/bootstrap-laravel.sh.
#
# Tous les `docker run` passent par -u "$(id -u):$(id -g)" : les fichiers
# créés appartiennent à l'utilisateur, jamais à root.
# ============================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

say() { printf '\n\033[1m%s\033[0m\n' "$*"; }
cs()  { docker run --rm -u "$(id -u):$(id -g)" -e COMPOSER_HOME=/tmp/composer \
         -v "$ROOT":/app -w /app composer:2 "$@"; }

[[ -f artisan ]] || { echo "ERREUR : artisan absent. Lance bootstrap-laravel.sh." >&2; exit 1; }
[[ -f docker-compose.yml ]] && { echo "Sail semble déjà installé (docker-compose.yml présent)."; exit 0; }

say "1/3 Installation de laravel/sail"
cs composer require laravel/sail --dev --no-interaction

say "2/3 Génération du docker-compose (pgsql + redis)"
cs php artisan sail:install --with=pgsql,redis --no-interaction

say "3/3 pgvector"
mkdir -p docker/pgsql
cat > docker/pgsql/Dockerfile <<'DOCKER'
# PostgreSQL 17 + pgvector pour Cap Mentor (recherche vectorielle, skill db-pgvector)
FROM pgvector/pgvector:pg17
DOCKER
python3 - <<'PY'
import re, pathlib
p = pathlib.Path('docker-compose.yml')
s = p.read_text()
# remplace l'image pgsql par un build local
s2 = re.sub(r'(pgsql:\n(?:.*\n)*?\s+)image:\s*\S+',
            r'\1build:\n      context: ./docker/pgsql', s, count=1)
if s2 == s:
    print("  ⚠️  docker-compose.yml : bloc pgsql non reconnu, édite 'image:' à la main")
else:
    p.write_text(s2); print("  ✅ docker-compose.yml : pgsql utilise ./docker/pgsql")
PY

say "Terminé"
cat <<'EOF'
Prochaines étapes :

  ./vendor/bin/sail up -d
  ./vendor/bin/sail artisan migrate
  ./vendor/bin/sail pest

Puis vérifier pgvector :

  ./vendor/bin/sail psql -U sail -d laravel -c "CREATE EXTENSION IF NOT EXISTS vector;"

Si `git status` devient incohérent après coup :
  bash scripts/reparer-proprietaire.sh
EOF
