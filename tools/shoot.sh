#!/usr/bin/env bash
# Screenshots a built page at desktop and phone sizes:
# tools/shoot.sh <dist-dir> <out-dir> [query]
# WebGL runs on SwiftShader, the only renderer this GPU-less host has.
set -euo pipefail
cd "$(dirname "$0")/.."
exec docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD":/w -w /w \
  mcr.microsoft.com/playwright:v1.64.0-noble node tools/shoot.mjs "$@"
