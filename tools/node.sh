#!/usr/bin/env bash
# Runs npm inside node:22-alpine with world/ as the working directory:
# tools/node.sh install | test | run build | exec -- <cmd>
set -euo pipefail
cd "$(dirname "$0")/.."
exec docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD":/w -w /w/world node:22-alpine npm "$@"
