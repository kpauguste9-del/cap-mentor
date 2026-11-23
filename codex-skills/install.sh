#!/usr/bin/env bash
# Installe le pack de skills Cap Mentor dans ~/.agents/skills/
# Usage : bash codex-skills/install.sh [--dry-run]
set -euo pipefail

DRY=""
[[ "${1:-}" == "--dry-run" ]] && DRY="1"

SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DST="${HOME}/.agents/skills"

SKILLS=(simulation-tiers turn-arbiter pedagogical-rubric voice-stack simulation-engine)

echo "Source : $SRC"
echo "Cible  : $DST"
echo

if [[ -n "$DRY" ]]; then
  echo "[dry-run] Actions qui seraient effectuées :"
  for s in "${SKILLS[@]}"; do
    echo "  - copie $s/ -> $DST/$s/"
  done
  exit 0
fi

mkdir -p "$DST"

for s in "${SKILLS[@]}"; do
  if [[ ! -f "$SRC/$s/SKILL.md" ]]; then
    echo "ERREUR : $SRC/$s/SKILL.md introuvable — abandon." >&2
    exit 1
  fi
  rm -rf "${DST:?}/$s"
  cp -R "$SRC/$s" "$DST/$s"
  echo "  ✓ $s"
done

echo
echo "Installé dans $DST"
echo
echo "Prochaines étapes :"
echo "  1. codex --enable skills       (ou [features] skills = true dans ~/.codex/config.toml)"
echo "  2. redémarrer Codex"
echo "  3. en session : /skills        (les 5 skills doivent apparaître)"
echo
echo "Désinstaller : rm -rf $DST/{${SKILLS[*]}}"
