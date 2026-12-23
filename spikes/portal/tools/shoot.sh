#!/usr/bin/env bash
# Screenshot a portal variant: spikes/portal/tools/shoot.sh <variant-dir, e.g. spikes/portal/a> <out-dir (absolute)> [steps.json (absolute)]
# Serves the whole ifoxp-site repo folder, so a page may load ../shared/ or ../media/. WebGL/WebGPU run on SwiftShader (slow, no GPU).
set -euo pipefail
WT=/home/ifoxp/my-projects/ifoxp-site
out="$2"; mkdir -p "$out"
steps=""; vol=""
if [ -n "${3:-}" ]; then vol="-v $3:/steps.json:ro"; steps=/steps.json; fi
exec docker run --rm --cpus=3 --memory=1500m --memory-swap=1500m -u "$(id -u):$(id -g)" -e HOME=/tmp -v "$WT":/w:ro -v "$out":/out \
  -v "$WT/spikes/portal/tools/node_modules":/pw:ro -v "$WT/spikes/portal/tools":/t:ro $vol \
  mcr.microsoft.com/playwright:v1.64.0-noble node /t/shoot.mjs "$1" /out $steps
