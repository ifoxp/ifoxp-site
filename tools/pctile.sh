#!/usr/bin/env bash
# Contact sheet of local screenshots, tiled on the PC: tools/pctile.sh <out.png> <cols> <img>...
set -euo pipefail
cd "$(dirname "$0")/.."
host="${ART_NODE:-pc-render}"; out="$1"; cols="$2"; shift 2
ssh "$host" 'rm -rf ~/shots/tile && mkdir -p ~/shots/tile'
scp -q tools/tile.mjs "$@" "$host:shots/tile/"
names=(); for f in "$@"; do names+=("tile/$(basename "$f")"); done
ssh "$host" "cd ~/shots && PATH=\$HOME/node/bin:\$PATH node tile/tile.mjs tile/sheet.png $cols ${names[*]}"
scp -q "$host:shots/tile/sheet.png" "$out"
