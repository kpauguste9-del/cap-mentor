#!/usr/bin/env bash
# ============================================================
#  disk-report.sh — ou est passe l'espace disque ? (lecture seule)
#  Ne supprime RIEN : affiche des pistes chiffrees.
# ============================================================
set -uo pipefail
bleu() { printf '\033[1;34m%s\033[0m\n' "$*"; }
jaune(){ printf '\033[1;33m%s\033[0m\n' "$*"; }

bleu "=== Occupation globale ==="
df -h / /home 2>/dev/null | awk 'NR==1 || !seen[$0]++'

bleu "=== Plus gros dossiers a la racine (profondeur 1) ==="
sudo du -xh --max-depth=1 / 2>/dev/null | sort -h | tail -12

bleu "=== Plus gros dossiers dans \$HOME (profondeur 1) ==="
du -xh --max-depth=1 "$HOME" 2>/dev/null | sort -h | tail -12

bleu "=== Fichiers > 1 Go ==="
sudo find / -xdev -type f -size +1G 2>/dev/null -printf '%s\t%p\n' \
  | sort -rn | head -15 | awk -F'\t' '{printf "%6.1f Go  %s\n", $1/1073741824, $2}'

bleu "=== Pistes de nettoyage (gains typiques) ==="
JOURNAL=$(journalctl --disk-usage 2>/dev/null | grep -o '[0-9.]*[GM]' | head -1)
echo "  journal systemd        : ${JOURNAL:-?}   -> sudo journalctl --vacuum-size=200M"
CACHE_APT=$(sudo du -sh /var/cache/apt 2>/dev/null | cut -f1)
echo "  cache apt              : ${CACHE_APT:-?}   -> sudo apt clean"
DOCKER=$(sudo du -sh /var/lib/docker 2>/dev/null | cut -f1)
echo "  docker                 : ${DOCKER:-absent}   -> docker system prune -a --volumes"
NPM=$(du -sh "$HOME/.npm" 2>/dev/null | cut -f1)
echo "  cache npm              : ${NPM:-absent}   -> rm -rf ~/.npm/_cacache"
PIP=$(du -sh "$HOME/.cache/pip" 2>/dev/null | cut -f1)
echo "  cache pip              : ${PIP:-absent}   -> rm -rf ~/.cache/pip"
SNAP=$(du -sh /var/lib/snapd/snaps 2>/dev/null | cut -f1)
echo "  snaps                  : ${SNAP:-absent}   -> sudo snap set system refresh.retain=2"
CORBEILLE=$(du -sh "$HOME/.local/share/Trash" 2>/dev/null | cut -f1)
echo "  corbeille              : ${CORBEILLE:-vide}"
OLDMOD=$(du -sh "$HOME/.ollama/models" 2>/dev/null | cut -f1)
echo "  modeles Ollama         : ${OLDMOD:-absent}   -> ollama list / ollama rm <modele>"

echo
jaune "Rappel : il faut ~3 Go libres pour Ollama + 2 petits modeles + la passerelle."
jaune "Pour explorer visuellement : sudo apt install ncdu && ncdu /"
