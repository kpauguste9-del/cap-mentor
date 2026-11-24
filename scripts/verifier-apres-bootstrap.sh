#!/usr/bin/env bash
# ============================================================================
# Vérifie, APRÈS le bootstrap Laravel, que les documents du dépôt ont survécu.
# À lancer immédiatement après scripts/bootstrap-laravel.sh.
#
# Le risque : Laravel embarque son propre AGENTS.md et son README.md.
# Le `mv` du squelette à la racine peut écraser les nôtres.
# ============================================================================
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

say() { printf '\n\033[1m%s\033[0m\n' "$*"; }
KO=0

say "1. AGENTS.md est-il le nôtre ?"
if grep -q "Cap Mentor" AGENTS.md 2>/dev/null; then
  echo "  ✅ oui ($(wc -l < AGENTS.md) lignes)"
else
  echo "  ❌ NON — c'est celui de Laravel, ou il manque."
  KO=1
fi

say "2. Les documents du dépôt sont-ils là ?"
for f in AGENTS.md README.md docs/START-HERE.md docs/TIERS.md \
         docs/adr/0001-couche-vocale.md docs/adr/0002-fournisseurs-vocaux.md \
         docs/adr/0003-professeur-parle-francais.md codex-skills/README.md; do
  if [[ -f "$f" ]]; then echo "  ✅ $f"; else echo "  ❌ MANQUE : $f"; KO=1; fi
done

say "3. Le squelette Laravel est-il complet ?"
for f in artisan composer.json app routes config; do
  if [[ -e "$f" ]]; then echo "  ✅ $f"; else echo "  ❌ MANQUE : $f"; KO=1; fi
done

say "4. Résidus à nettoyer ?"
if [[ -d .laravel-bootstrap ]]; then
  echo "  ⚠️  .laravel-bootstrap/ existe encore : rm -rf .laravel-bootstrap"
else
  echo "  ✅ aucun résidu"
fi

say "5. Propriété des fichiers"
N="$(find . -path ./.git -prune -o ! -user "$USER" -print 2>/dev/null | wc -l | tr -d ' ')"
if [[ "$N" == "0" ]]; then echo "  ✅ tout appartient à $USER"
else echo "  ⚠️  $N fichiers n'appartiennent pas à $USER → bash scripts/reparer-proprietaire.sh"; fi

say "6. Versions"
printf '  Laravel : '; grep -m1 '"laravel/framework"' composer.json | sed 's/.*: *"//;s/".*//' || echo "?"
printf '  PHP requis : '; grep -m1 '"php"' composer.json | sed 's/.*: *"//;s/".*//' || echo "?"

say "Verdict"
if [[ "$KO" == "0" ]]; then
  echo "  ✅ Dépôt sain. Prochaine étape : bash scripts/installer-sail.sh"
else
  echo "  ❌ Problème(s) ci-dessus. Si AGENTS.md a été écrasé :"
  echo "       git checkout -- AGENTS.md"
  echo "     (le fichier est dans Git, rien n'est perdu)"
fi
