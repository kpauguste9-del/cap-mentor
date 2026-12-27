#!/usr/bin/env bash
# ============================================================
#  snap-audit.sh — audit LECTURE SEULE des snaps
#  Affiche : taille de chaque snap, anciennes revisions,
#  et les commandes de suppression a copier (rien n'est execute).
# ============================================================
set -uo pipefail

bleu() { printf '\033[1;34m%s\033[0m\n' "$*"; }
ok()   { printf '\033[1;32m%s\033[0m\n' "$*"; }
jaune(){ printf '\033[1;33m%s\033[0m\n' "$*"; }

command -v snap >/dev/null 2>&1 || { jaune "snap n'est pas installe sur cette machine."; exit 0; }

DOSSIER="${SNAP_SNAPS_DIR:-/var/lib/snapd/snaps}"

taille_snap() {  # $1 = nom du snap -> taille de sa plus grosse revision
  sudo du -sm "$DOSSIER/$1"_*.snap 2>/dev/null | sort -n | tail -1 | cut -f1
}

# ---------- 1. taille par snap ----------
bleu "=== Taille des snaps installes (Mo, du plus gros au plus petit) ==="
while read -r nom; do
  [[ -z "$nom" ]] && continue
  m=$(taille_snap "$nom")
  [[ -z "${m:-}" ]] && continue
  printf '%6s Mo  %s\n' "$m" "$nom"
done < <(snap list 2>/dev/null | awk 'NR>1{print $1}' | sort -u) | sort -rn | head -20

TOTAL=$(sudo du -sm "$DOSSIER" 2>/dev/null | cut -f1)
echo "  ------------------------------------"
echo "  Total snaps sur disque : ${TOTAL:-?} Mo"
echo

# ---------- 2. anciennes revisions ----------
bleu "=== Anciennes revisions (desactivees, remplacables) ==="
ANCIENNES=$(snap list --all 2>/dev/null | awk '/disabled/{print $1" "$3}')
if [[ -n "$ANCIENNES" ]]; then
  GAIN=0
  while read -r nom rev; do
    [[ -z "${nom:-}" ]] && continue
    m=$(sudo du -sm "$DOSSIER/${nom}_${rev}.snap" 2>/dev/null | cut -f1)
    m=${m:-0}; GAIN=$((GAIN + m))
    printf '%6s Mo  %s (revision %s)\n' "$m" "$nom" "$rev"
  done <<< "$ANCIENNES"
  echo "  ------------------------------------"
  echo "  Gain total : ${GAIN} Mo"
  echo
  ok "A executer :"
  echo "  sudo snap set system refresh.retain=2"
  echo "  snap list --all | awk '/disabled/{print \$1, \$3}' | while read n r; do sudo snap remove \"\$n\" --revision=\"\$r\"; done"
else
  ok "Aucune ancienne revision : rien a gagner ici."
  jaune "Si tu vois pourtant des doublons dans $DOSSIER, lance ce script avec sudo."
fi
echo

# ---------- 3. candidats ----------
bleu "=== Candidats a la suppression (a valider par TOI) ==="
echo "Publisher tiers (ni Canonical, ni Mozilla, ni KDE) :"
snap list 2>/dev/null | awk 'NR>1 && $5 !~ /canonical|mozilla|kde/ {printf "  %-26s rev %-8s %s\n", $1, $3, $5}'
echo
echo "Bases heritees (souvent inutiles sur Ubuntu 24.04) :"
for b in core18 gnome-3-28-1804; do
  if snap list 2>/dev/null | awk '{print $1}' | grep -qx "$b"; then
    m=$(taille_snap "$b"); echo "  $b (${m:-?} Mo) -> sudo snap remove $b --purge"
  fi
done
echo
echo "Runtimes qui pesent lourd (verifie qu'aucune app ne les utilise) :"
for r in kf6-core24 qt515-core20 mesa-2404; do
  if snap list 2>/dev/null | awk '{print $1}' | grep -qx "$r"; then
    m=$(taille_snap "$r"); echo "  $r (${m:-?} Mo)"
  fi
done
echo
jaune "snapd refuse automatiquement de supprimer un snap dont une app depend :"
jaune "tu peux donc essayer sans risque, l'erreur te dira qui l'utilise."
echo
echo "Ordre conseille : supprimer d'abord l'APPLICATION, puis son runtime."
echo "Exemple (WhatsApp desktop) :"
echo "  sudo snap remove whatsie --purge"
echo "  sudo snap remove kf6-core24 --purge      # refusera si encore utilise"
echo "  sudo snap remove qt515-core20 --purge"
echo
df -h / | sed 's/^/  /'
