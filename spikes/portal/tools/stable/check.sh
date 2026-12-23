#!/usr/bin/env bash
# run the stability fingerprint for one or more page queries: check.sh <out.json (absolute)> '?gl=0' '?gl=0&data=data-test40' ...
set -euo pipefail
WT=/home/ifoxp/my-projects/ifoxp-site; out="$1"; shift; d=$(dirname "$out"); mkdir -p "$d"
exec docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp -v "$WT":/w:ro -v "$d":/out \
  -v "$WT/spikes/portal/tools/node_modules":/pw:ro -v "$WT/spikes/portal/tools":/t:ro \
  mcr.microsoft.com/playwright:v1.64.0-noble node /t/stable/check.mjs "/out/$(basename "$out")" "$@"
