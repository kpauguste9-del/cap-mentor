#!/usr/bin/env bash
# ============================================================================
# Répare les fichiers appartenant à root, créés par un `docker run` lancé en
# root dans le dépôt (le cas classique : `composer:2`).
#
# Symptôme : `rm: impossible de supprimer '...': Permission non accordée`
# partout, et `git status` montre des fichiers modifiés que personne n'a
# touchés.
#
# Usage : bash scripts/reparer-proprietaire.sh
# ============================================================================
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

say() { printf '\n\033[1m%s\033[0m\n' "$*"; }

say "Dépôt : $ROOT"
say "Utilisateur cible : $USER (uid $(id -u))"

# --- Inventaire des fichiers qui n'appartiennent pas à l'utilisateur --------
say "Fichiers appartenant à root (échantillon)"
if sudo -n true 2>/dev/null || true; then :; fi
COUNT="$(find . -path ./.git -prune -o ! -user "$USER" -print 2>/dev/null | wc -l | tr -d ' ')"
echo "  $COUNT éléments concernés"

if [[ "$COUNT" == "0" ]]; then
  say "Rien à réparer : tous les fichiers t'appartiennent déjà."
  exit 0
fi

# --- Quarantaine des fichiers critiques du dépôt ---------------------------
say "Sauvegarde des documents du dépôt avant toute écriture"
SAVE="$(mktemp -d)"
for f in AGENTS.md README.md .gitignore; do
  [[ -f "$f" ]] && cp -a "$f" "$SAVE/" || true
done
echo "  sauvegarde : $SAVE"

# --- Réparation ------------------------------------------------------------
say "Restauration de la propriété (sudo requis)"
sudo chown -R "$USER":"$(id -gn)" "$ROOT"
echo "  chown terminé"

# --- Nettoyage du squelette résiduel --------------------------------------
if [[ -d .laravel-bootstrap ]]; then
  say "Suppression du dossier temporaire .laravel-bootstrap"
  rm -rf .laravel-bootstrap
  echo "  supprimé"
fi

# --- Restauration des documents (au cas où) -------------------------------
for f in AGENTS.md README.md .gitignore; do
  if [[ -f "$SAVE/$f" ]]; then
    diff -q "$f" "$SAVE/$f" >/dev/null 2>&1 || {
      echo "  restauration de $f (modifié pendant le chown)"
      cp -a "$SAVE/$f" "$f"
    }
  fi
done
rm -rf "$SAVE"

# --- Vérification ----------------------------------------------------------
say "Vérification"
if [[ -f artisan && -f composer.json ]]; then
  echo "  ✅ Laravel est bien installé à la racine (artisan + composer.json)"
else
  echo "  ⚠️  Laravel incomplet : artisan ou composer.json manque."
  echo "     Relance : bash scripts/bootstrap-laravel.sh"
fi

say "Prochaine étape"
echo "  git status          # doit montrer les fichiers Laravel, pas d'erreur"
echo "  puis installer Sail (voir docs/ENVIRONNEMENT.md §3.2)"
