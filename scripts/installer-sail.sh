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
# Remplacement ligne par ligne du bloc `pgsql:` de docker-compose.yml.
# Pas de regex : l'indentation d'un YAML doit etre preservee a l'identique.
import pathlib, sys

path = pathlib.Path('docker-compose.yml')
lines = path.read_text().splitlines(keepends=True)

out, in_pgsql, done = [], False, False
for line in lines:
    stripped = line.strip()

    # entree dans le service pgsql (indentation 4, non commente)
    if stripped == 'pgsql:' and line.startswith('    ') and not line.startswith('     '):
        in_pgsql = True
        out.append(line)
        continue

    # sortie du service : une autre cle a l'indentation 4
    if in_pgsql and line[:4] == '    ' and line[4:5] not in (' ', '\n', ''):
        in_pgsql = False

    if in_pgsql and not done and stripped.startswith('image:'):
        indent = line[:len(line) - len(line.lstrip())]
        out.append(f"{indent}build:\n{indent}    context: ./docker/pgsql\n")
        done = True
        continue

    out.append(line)

if not done:
    print("  ⚠️  bloc 'pgsql:' ou 'image:' introuvable.")
    print("      Edite docker-compose.yml a la main : remplace la ligne image: de")
    print("      pgsql par 'build: { context: ./docker/pgsql }'.")
    sys.exit(0)

path.write_text(''.join(out))
print("  ✅ docker-compose.yml : pgsql construit depuis ./docker/pgsql")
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
