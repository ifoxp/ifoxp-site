#!/usr/bin/env bash
# Runs a screenshot script (art/out/*.mjs, written for the Playwright Docker
# image) on the owner's PC instead of this server: copies world/dist and the
# script over, rewrites the server paths, runs it there, brings the shots back.
# Usage: tools/pcshoot.sh <script.mjs> <out-dir>
set -euo pipefail
cd "$(dirname "$0")/.."
script="$1"; out="$2"; node_host="${ART_NODE:-pc-render}"
ssh "$node_host" 'rm -rf ~/shots/dist ~/shots/out && mkdir -p ~/shots/out'
tar -C world -cf - dist | ssh "$node_host" 'tar -C ~/shots -xf -'
sed -e "s#/w/world/node_modules/playwright-core#/home/rnode/shots/node_modules/playwright-core#" \
    -e "s#'/w/world/dist'#'/home/rnode/shots/dist'#" \
    -e "s#executablePath: '[^']*', ##" \
    -e "s#\['--enable-unsafe-swiftshader', '--use-angle=swiftshader'\]#['--enable-unsafe-swiftshader', '--use-angle=swiftshader', '--disable-gpu-sandbox']#" \
    "$script" | ssh "$node_host" 'cat > ~/shots/run.mjs'
ssh "$node_host" "cd ~/shots && PATH=\$HOME/node/bin:\$PATH node run.mjs out" | grep -v toNonIndexed
mkdir -p "$out"
ssh "$node_host" 'tar -C ~/shots/out -cf - .' | tar -C "$out" -xf -
