#!/usr/bin/env bash
# ============================================================
#  free-space-browser.sh — vide les CACHES de Chrome / Edge / VS Code
#
#  Ne supprime QUE des caches regenerables :
#    - Cache, Code Cache, GPUCache, Media Cache
#    - Service Worker/CacheStorage
#    - CachedExtensionVSIXs, CachedData (VS Code)
#
#  Conserve : mots de passe, favoris, historique, onglets, sessions,
#             extensions installees, reglages.
#
#  Refuse de s'executer si Chrome/Edge/Code tournent encore.
#  Usage : ./scripts/free-space-browser.sh
# ============================================================
set -uo pipefail

bleu() { printf '\033[1;34m%s\033[0m\n' "$*"; }
ok()   { printf '\033[1;32m%s\033[0m\n' "$*"; }
jaune(){ printf '\033[1;33m%s\033[0m\n' "$*"; }
LIBRE() { df --output=avail / | tail -1; }
GO()    { echo "$(( $1 / 1024 / 1024 ))"; }

# ---------- 0. processus ouverts ----------
FERMER=()
pgrep -x chrome        >/dev/null 2>&1 && FERMER+=("Google Chrome")
pgrep -x microsoft-edge>/dev/null 2>&1 && FERMER+=("Microsoft Edge")
pgrep -x code          >/dev/null 2>&1 && FERMER+=("VS Code")
if [[ ${#FERMER[@]} -gt 0 ]]; then
  echo "Ces applications tournent : ${FERMER[*]}"
  echo "Ferme-les completement (pas juste la fenetre), puis relance ce script."
  exit 1
fi

AVANT=$(LIBRE)
echo "Espace libre au depart : $(GO "$AVANT") Go"
echo

# ---------- 1. Chrome ----------
bleu "1/3  Google Chrome"
CHROME="$HOME/.config/google-chrome"
if [[ -d "$CHROME" ]]; then
  du -sh "$CHROME" 2>/dev/null | sed 's/^/   avant : /'
  # tous les profils (Default, Profile 1, 2...)
  while IFS= read -r profil; do
    for cache in "Cache" "Code Cache" "GPUCache" "Media Cache" "Service Worker/CacheStorage" "DawnGraphiteCache" "DawnWebGPUCache"; do
      rm -rf "${profil:?}/${cache}" 2>/dev/null
    done
  done < <(find "$CHROME" -maxdepth 1 -type d \( -name "Default" -o -name "Profile *" -o -name "Guest Profile" \))
  ok "   caches vides ($(du -sh "$CHROME" 2>/dev/null | cut -f1) restants)"
else
  jaune "   absent"
fi

# ---------- 2. Edge ----------
bleu "2/3  Microsoft Edge"
EDGE="$HOME/.config/microsoft-edge"
if [[ -d "$EDGE" ]]; then
  du -sh "$EDGE" 2>/dev/null | sed 's/^/   avant : /'
  while IFS= read -r profil; do
    for cache in "Cache" "Code Cache" "GPUCache" "Media Cache" "Service Worker/CacheStorage"; do
      rm -rf "${profil:?}/${cache}" 2>/dev/null
    done
  done < <(find "$EDGE" -maxdepth 1 -type d \( -name "Default" -o -name "Profile *" \))
  ok "   caches vides ($(du -sh "$EDGE" 2>/dev/null | cut -f1) restants)"
else
  jaune "   absent"
fi

# ---------- 3. VS Code ----------
bleu "3/3  VS Code"
CODE="$HOME/.config/Code"
if [[ -d "$CODE" ]]; then
  du -sh "$CODE" 2>/dev/null | sed 's/^/   avant : /'
  rm -rf "$CODE/Cache" "$CODE/CachedData" "$CODE/CachedExtensionVSIXs" \
         "$CODE/Code Cache" "$CODE/GPUCache" \
         "$CODE/Service Worker/CacheStorage" "$CODE/User/workspaceStorage"/*/state.vscdb.backup 2>/dev/null
  ok "   caches vides ($(du -sh "$CODE" 2>/dev/null | cut -f1) restants)"
  echo "   (tes extensions et reglages sont intacts)"
else
  jaune "   absent"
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

Rappel : les caches se reconstruisent, mais ils restent plus petits
que l'accumulation de mois de navigation.

Pour les Telechargements (9,7 Go), doublons probables :
   ls -lht ~/Telechargements | head -20
   du -sh ~/Telechargements/* | sort -h | tail -10

Les dossiers avec "(1)" dans le nom sont souvent des doublons :
   Antigravity(1)             548M
   OneDrive_2026-01-06 (1)     37M

Le reste (VideoDownloader 1,4G, workspace-... 1,2G,
Cap_Mentor_pilote_vocal 1,1G, RO 566M) : a deplacer sur cle USB
ou a archiver, pas a supprimer sans verifier.
SUITE
