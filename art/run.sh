#!/usr/bin/env bash
# Runs a Blender script headless: art/run.sh <script.py> [-- args...]
# The repository is mounted at /w; outputs belong to the calling user.
set -euo pipefail
cd "$(dirname "$0")/.."
IMAGE=ifoxp-art:5.0.1
docker image inspect "$IMAGE" >/dev/null 2>&1 || docker build -q -t "$IMAGE" art >/dev/null
if [ "${1:-}" = "--version-check" ]; then
  exec docker run --rm "$IMAGE" blender --version
fi
script="$1"; shift
exec docker run --rm --cpus=8 -u "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD":/w -w /w/art "$IMAGE" nice -n 15 \
  blender -b --factory-startup -noaudio -P "$script" "$@"
