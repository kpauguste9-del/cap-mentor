#!/usr/bin/env bash
# ============================================================
#  free-space-safe.sh — libere de l'espace SANS toucher aux
#  fichiers personnels (documents, projets, photos, modeles).
#
#  Ne supprime que : journald, cache apt, paquets orphelins,
#  anciennes revisions de snap, caches pip/npm/vignettes.
#  La corbeille est proposee avec confirmation.
#
#  Usage : ./scripts/free-space-safe.sh
# ============================================================
set -uo pipefail

bleu() { printf '\033[1;34m%s\033[0m\n' "$*"; }
ok()   { printf '\033[1;32m%s\033[0m\n' "$*"; }
jaune(){ printf '\033[1;33m%s\033[0m\n' "$*"; }

LIBRE() { df --output=avail / | tail -1; }
GO()    { echo "$(( $1 / 1024 / 1024 ))"; }

AVANT=$(LIBRE)
echo "Espace libre au depart : $(GO "$AVANT") Go"
echo
sudo -v || { echo "sudo requis."; exit 1; }

bleu "1/5  Journal systemd (garde 200 Mo)"
sudo journalctl --vacuum-size=200M 2>&1 | tail -2

bleu "2/5  Cache APT + paquets orphelins"
sudo apt-get clean -y
sudo DEBIAN_FRONTEND=noninteractive apt-get autoremove --purge -y 2>&1 | tail -3

bleu "3/5  Anciennes revisions de snap"
sudo snap set system refresh.retain=2 2>/dev/null || jaune "   (snap absent)"
if command -v snap >/dev/null 2>&1; then
  snap list --all 2>/dev/null | awk '/disabled/{print $1" "$3}' | while read -r nom rev; do
    [[ -z "${nom:-}" ]] && continue
    echo "   -> $nom (revision $rev)"
    sudo snap remove "$nom" --revision="$rev" >/dev/null 2>&1 || true
  done
fi

bleu "4/5  Caches utilisateur (pip, npm, vignettes)"
du -sh "$HOME/.cache/pip" "$HOME/.npm/_cacache" "$HOME/.cache/thumbnails" 2>/dev/null | sed 's/^/   /'
rm -rf "$HOME/.cache/pip" "$HOME/.npm/_cacache" "$HOME/.cache/thumbnails"
ok "   supprimes"

bleu "5/5  Corbeille"
if [[ -d "$HOME/.local/share/Trash/files" ]] && [[ -n "$(ls -A "$HOME/.local/share/Trash/files" 2>/dev/null)" ]]; then
  echo "   taille : $(du -sh "$HOME/.local/share/Trash" 2>/dev/null | cut -f1)"
  read -rp "   vider la corbeille ? [o/N] " reponse
  if [[ "$reponse" =~ ^[oOyY]$ ]]; then
    rm -rf "${HOME:?}/.local/share/Trash/files/"* "${HOME:?}/.local/share/Trash/info/"* 2>/dev/null
    ok "   corbeille videe"
  else
    jaune "   conservee"
  fi
else
  ok "   deja vide"
fi

APRES=$(LIBRE)
echo
ok "=========================================="
echo "  Avant : $(GO "$AVANT") Go libres"
echo "  Apres : $(GO "$APRES") Go libres"
echo "  Gain  : $(( (APRES - AVANT) / 1024 / 1024 )) Go"
echo "=========================================="
df -h /

cat <<'SUITE'

Il reste a decider manuellement (rien n'est supprime ici) :

  1. ~/Telechargements (9,7 Go) : trier, ou deplacer sur un disque externe
       du -xh --max-depth=1 ~/Telechargements | sort -h | tail -15

  2. anaconda3 (6 Go) : si tu ne t'en sers pas
       conda clean --all -y          # gagne 2-3 Go, garde conda
     ou desinstallation complete
       rm -rf ~/anaconda3            # puis retire le bloc conda de ~/.bashrc

  3. .config (5,6 Go) : identifier le coupable avant de supprimer
       du -xh --max-depth=1 ~/.config | sort -h | tail -15

  4. /var (24 Go) : identifier le coupable
       sudo du -xh --max-depth=1 /var | sort -h | tail -10
     Si c'est /var/lib/docker : docker system prune -a --volumes -f
     Si c'est /var/lib/libvirt/images : ce sont des machines virtuelles

  5. .elan (6,1 Go) : toolchains Lean
       ~/.elan/bin/elan toolchain list
       ~/.elan/bin/elan toolchain uninstall <nom-obsolete>

NE SUPPRIME PAS : /usr, /etc, /opt sans savoir a quoi ca sert,
                 ~/.ssh, ~/.gnupg, ni les fichiers de /boot.
SUITE
