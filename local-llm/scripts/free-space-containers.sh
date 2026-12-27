#!/usr/bin/env bash
# ============================================================
#  free-space-containers.sh — recupere l'espace des images de
#  conteneurs (Docker / containerd) et des vieux snaps.
#
#  Par defaut, ne supprime QUE :
#    - conteneurs arretés
#    - images non utilisees par un conteneur existant
#    - cache de build
#    - anciennes revisions de snap (desactivees)
#
#  Les VOLUMES (donnees de bases, uploads...) ne sont supprimes
#  que si tu ajoutes --volumes.
#
#  Usage : ./scripts/free-space-containers.sh [--volumes] [--oui]
# ============================================================
set -uo pipefail

VOLUMES=0; OUI=0
for arg in "$@"; do
  case "$arg" in
    --volumes) VOLUMES=1 ;;
    --oui|-y)  OUI=1 ;;
    *) echo "Option inconnue : $arg"; exit 2 ;;
  esac
done

bleu() { printf '\033[1;34m%s\033[0m\n' "$*"; }
ok()   { printf '\033[1;32m%s\033[0m\n' "$*"; }
jaune(){ printf '\033[1;33m%s\033[0m\n' "$*"; }
LIBRE() { df --output=avail / | tail -1; }
GO()    { echo "$(( $1 / 1024 / 1024 ))"; }
DEMANDER() {
  [[ "$OUI" -eq 1 ]] && return 0
  read -rp "$1 [o/N] " r
  [[ "$r" =~ ^[oOyY]$ ]]
}

AVANT=$(LIBRE)
echo "Espace libre au depart : $(GO "$AVANT") Go"
echo

# ---------- 1. diagnostic conteneurs ----------
bleu "1/3  Diagnostic"
if [[ -d /var/lib/containerd ]]; then
  echo "   /var/lib/containerd : $(sudo du -sh /var/lib/containerd 2>/dev/null | cut -f1)"
fi
if [[ -d /var/lib/docker ]]; then
  echo "   /var/lib/docker     : $(sudo du -sh /var/lib/docker 2>/dev/null | cut -f1)"
fi
if command -v docker >/dev/null 2>&1; then
  echo "   pilote de stockage  : $(docker info 2>/dev/null | awk -F': ' '/Storage Driver/{print $2; exit}')"
  echo
  docker system df 2>/dev/null | sed 's/^/   /'
fi
if command -v ctr >/dev/null 2>&1; then
  ESPACES=$(sudo ctr namespaces ls 2>/dev/null | awk '{print $1}' | tr '\n' ' ')
  echo "   namespaces containerd : ${ESPACES:-aucun}"
  case "$ESPACES" in
    *k8s.io*) jaune "   -> un cluster Kubernetes utilise containerd : le nettoyage se fait par le cluster (voir plus bas)" ;;
  esac
fi
echo

# ---------- 2. nettoyage Docker ----------
bleu "2/3  Images et conteneurs Docker"
if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  echo "   Sera supprime : conteneurs arretés + images non utilisees + cache de build."
  echo "   Conserve : conteneurs en cours d'execution, volumes, images qu'ils utilisent."
  [[ "$VOLUMES" -eq 1 ]] && jaune "   ATTENTION --volumes : les volumes (donnees de bases) seront aussi supprimes."
  if DEMANDER "   Continuer ?"; then
    # ORDRE IMPORTANT : les images d'abord. Un conteneur arrete protege son
    # image ; si on supprime les conteneurs avant, "image prune -a" emporte
    # aussi les images de ton stack (sail, pgsql, flowise...).
    docker builder prune -a -f 2>&1 | tail -1 | sed 's/^/   /'
    docker image prune -a -f  2>&1 | tail -1 | sed 's/^/   /'
    docker container prune -f 2>&1 | tail -1 | sed 's/^/   /'
    [[ "$VOLUMES" -eq 1 ]] && docker volume prune -f 2>&1 | tail -1 | sed 's/^/   /'
    ok "   fait"
  else
    jaune "   ignore"
  fi
  echo "   Espace apres : $(docker system df 2>/dev/null | awk 'NR==1 || /Images|Build Cache/')"
elif command -v ctr >/dev/null 2>&1; then
  jaune "   docker absent/inactif mais containerd present."
  jaune "   Si c'est Kubernetes (namespace k8s.io) :"
  echo "     microk8s : sudo microk8s disable && sudo microk8s reset --destroy-storage"
  echo "     k3s      : /usr/local/bin/k3s-uninstall.sh"
  jaune "   Si c'est du containerd nu (nerdctl) :"
  echo "     sudo nerdctl system prune -a --volumes"
  echo "     sudo ctr -n moby content prune references"
else
  jaune "   ni docker ni ctr : rien a faire ici"
fi
echo

# ---------- 3. snaps ----------
bleu "3/3  Snaps"
if command -v snap >/dev/null 2>&1; then
  echo "   /var/lib/snapd : $(sudo du -sh /var/lib/snapd 2>/dev/null | cut -f1)"
  sudo snap set system refresh.retain=2 2>/dev/null && ok "   refresh.retain=2 (ne garde que 2 versions)"
  ANCIENNES=$(snap list --all 2>/dev/null | awk '/disabled/{print $1" "$3}')
  if [[ -n "$ANCIENNES" ]]; then
    echo "   anciennes revisions a supprimer :"
    echo "$ANCIENNES" | sed 's/^/     /'
    if DEMANDER "   Les supprimer ?"; then
      echo "$ANCIENNES" | while read -r nom rev; do
        sudo snap remove "$nom" --revision="$rev" >/dev/null 2>&1 && echo "     supprime : $nom ($rev)"
      done
      ok "   fait"
    else
      jaune "   ignore"
    fi
  else
    ok "   aucune ancienne revision"
  fi
  echo
  echo "   Plus gros snaps installes (a desinstaller si inutilises) :"
  snap list 2>/dev/null | awk 'NR>1{print $1}' | while read -r s; do
    t=$(du -sh "/var/lib/snapd/snaps/${s}"_*.snap 2>/dev/null | sort -h | tail -1 | cut -f1)
    [[ -n "${t:-}" ]] && echo "$t $s"
  done | sort -h | tail -8 | sed 's/^/     /'
  echo "   -> desinstaller : sudo snap remove <nom> --purge"
else
  jaune "   snap absent"
fi

APRES=$(LIBRE)
echo
ok "=========================================="
echo "  Avant : $(GO "$AVANT") Go libres"
echo "  Apres : $(GO "$APRES") Go libres"
echo "  Gain  : $(( (APRES - AVANT) / 1024 / 1024 )) Go"
echo "=========================================="
df -h /
