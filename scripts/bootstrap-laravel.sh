#!/usr/bin/env bash
# ============================================================================
# Installe le squelette Laravel dans CE dépôt, sans écraser les documents
# existants (AGENTS.md, docs/, codex-skills/, .codex/, .git/).
#
# Contrainte : `composer create-project` refuse un dossier non vide.
# Solution : on crée le squelette dans un sous-dossier, puis on remonte son
# contenu à la racine. Les fichiers du dépôt qui portent le même nom sont
# sauvegardés et restaurés (.gitignore, README.md).
#
# Prérequis : Docker (vérifié par le script). Ni PHP ni Composer sur la machine.
# Usage : bash scripts/bootstrap-laravel.sh [--dry-run]
# ============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
DRY=""; [[ "${1:-}" == "--dry-run" ]] && DRY="1"
TMP=".laravel-bootstrap"

say() { printf '\n\033[1m%s\033[0m\n' "$*"; }

# --- 0. Garde-fous ---------------------------------------------------------
if [[ -f composer.json ]]; then
  echo "composer.json existe déjà : le projet Laravel est installé. Rien à faire."
  exit 0
fi

if ! command -v docker >/dev/null 2>&1; then
  echo "ERREUR : docker introuvable. Voir docs/ENVIRONNEMENT.md." >&2; exit 1
fi

if ! docker info >/dev/null 2>&1; then
  echo "ERREUR : docker répond mal (droits ?). Essaie :" >&2
  echo "  sudo usermod -aG docker \$USER   puis déconnexion/reconnexion" >&2
  exit 1
fi

if [[ -n "$(git status --porcelain)" ]]; then
  echo "ATTENTION : l'arbre de travail n'est pas propre :" >&2
  git status --short >&2
  echo "Commite ou remets à zéro avant de continuer." >&2
  exit 1
fi

# --- 0 bis. Fichiers appartenant à root (docker lancé sans -u) -------------
ORPHANS="$(find . -path ./.git -prune -o ! -user "$USER" -print 2>/dev/null | head -1)"
if [[ -n "$ORPHANS" ]]; then
  echo "ERREUR : des fichiers n'appartiennent pas à $USER (créés par un" >&2
  echo "         conteneur lancé en root). Exemple : $ORPHANS" >&2
  echo "         Réparer d'abord :" >&2
  echo "           bash scripts/reparer-proprietaire.sh" >&2
  exit 1
fi

if [[ -n "$DRY" ]]; then
  say "[dry-run] Actions prévues"
  echo "  1. docker run composer:2 create-project laravel/laravel $TMP"
  echo "  2. remonter le contenu de $TMP/ à la racine"
  echo "  3. restaurer .gitignore et README.md du dépôt"
  echo "  4. supprimer $TMP/"
  exit 0
fi

# --- 1. Sauvegarde des fichiers du dépôt qui risquent d'être écrasés -------
SAVE="$(mktemp -d)"
# IMPORTANT : on ne supprime PAS $TMP à la sortie. Si le script échoue après
# la création du squelette, le travail (le téléchargement) doit être reprenable.
# Le nettoyage n'a lieu qu'après la remontée réussie.
trap 'rm -rf "$SAVE"; if [[ -d "$ROOT/$TMP" && -f "$ROOT/$TMP/artisan" && -f "$ROOT/artisan" ]]; then rm -rf "$ROOT/$TMP"; fi' EXIT
# Laravel 13 embarque son propre AGENTS.md : il ECRASERAIT le notre au mv.
# On sauvegarde donc tous les documents du depot que le squelette peut ecraser.
for f in .gitignore README.md AGENTS.md; do
  [[ -f "$f" ]] && cp -a "$f" "$SAVE/"
done
say "Sauvegarde temporaire : $SAVE"

# --- 2. Création du squelette via Docker -----------------------------------
if [[ -f "$TMP/artisan" && -f "$TMP/composer.json" ]]; then
  say "Squelette déjà présent dans $TMP/ : on reprend sans re-télécharger"
else
say "Création du squelette Laravel (téléchargement des images au premier run)"
docker run --rm \
  -u "$(id -u):$(id -g)" \
  -e COMPOSER_HOME=/tmp/composer \
  -v "$ROOT":/app -w /app composer:2 \
  create-project laravel/laravel "$TMP" --prefer-dist --ignore-platform-reqs
fi

# --- 3. Sécurité : aucun .git imbriqué ------------------------------------
rm -rf "$TMP/.git"

# --- 3 bis. Le squelette est-il complet ? ---------------------------------
if [[ ! -f "$TMP/artisan" || ! -f "$TMP/composer.json" ]]; then
  echo "ERREUR : $TMP/artisan ou composer.json manquant." >&2
  echo "         Le squelette n'est pas complet. Dossier conservé :" >&2
  echo "           $ROOT/$TMP" >&2
  echo "         Relance ce script : il reprendra sans re-télécharger." >&2
  exit 1
fi

# --- 4. Remontée du contenu à la racine -----------------------------------
say "Déplacement du squelette à la racine (mv, jamais rm)"
shopt -s dotglob nullglob
mv "$TMP"/* .
shopt -u dotglob nullglob
rm -rf "$TMP"

# --- 5. Restauration et fusion --------------------------------------------
if [[ -f "$SAVE/.gitignore" ]]; then
  # Le .gitignore de Cap Mentor REMPLACE celui de Laravel, il ne s'y ajoute pas.
  #
  # Pourquoi : le modèle Laravel 13 contient `/.codex`. Fusionner ligne à ligne
  # ferait entrer cette règle dans notre fichier versionné, qui masquerait
  # alors `.codex/config.toml`. Notre .gitignore reprend déjà les entrées
  # Laravel utiles, sans `/.codex`.
  #
  # Conséquence pour git : le fichier est réécrit à l'identique de la version
  # indexée, donc `git status` reste propre et `git pull` ne bloque plus.
  cp -a "$SAVE/.gitignore" .gitignore
  say ".gitignore de Cap Mentor restauré tel quel (le modèle Laravel est écarté)"
fi

if [[ -f "$SAVE/README.md" ]]; then
  cp -a "$SAVE/README.md" README.md
  say "README.md du dépôt restauré (le README Laravel est écarté)"
fi

if [[ -f "$SAVE/AGENTS.md" ]]; then
  cp -a "$SAVE/AGENTS.md" AGENTS.md
  say "AGENTS.md du dépôt restauré (Laravel 13 en embarque un : le nôtre prime)"
fi

# --- 6. Rapport ------------------------------------------------------------
say "Terminé. Versions réellement installées :"
printf '  Laravel : '
docker run --rm -u "$(id -u):$(id -g)" -e COMPOSER_HOME=/tmp/composer \
  -v "$ROOT":/app -w /app composer:2 \
  composer show laravel/framework 2>/dev/null | awk '/^versions/{print $NF; exit}' || echo "?"
printf '  PHP     : '
docker run --rm -u "$(id -u):$(id -g)" \
  -v "$ROOT":/app -w /app composer:2 php -v 2>/dev/null | head -1 || echo "?"

say "Prochaines étapes"
echo "  1. bash scripts/installer-sail.sh"
echo "  3. ajouter pgvector (voir docs/ENVIRONNEMENT.md §3.3)"
echo "  4. ./vendor/bin/sail up -d && ./vendor/bin/sail artisan migrate"
