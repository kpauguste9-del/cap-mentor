#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 2 || ! -f $1 || $2 != *.pdf ]]; then
    printf 'Usage : bash docker/texlive/compiler.sh source.tex sortie.pdf\n' >&2
    exit 2
fi

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
mkdir -p "$root/storage/app/private"
work="$(mktemp -d "$root/storage/app/private/tex.XXXXXXXX")"
trap 'rm -rf -- "$work"' EXIT
cp -- "$1" "$work/fiche.tex"

timeout 90s docker run --rm --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,size=64m,mode=1777 \
    --cap-drop ALL --security-opt no-new-privileges --pids-limit 64 --memory 768m \
    --user "$(id -u):$(id -g)" --env TEXMFCACHE=/tmp --env TEXMFVAR=/tmp --env openout_any=a \
    --mount "type=bind,source=$work,target=/fiche" cap-mentor-texlive fiche.tex

test -s "$work/fiche.pdf"
cp -- "$work/fiche.pdf" "$2"
