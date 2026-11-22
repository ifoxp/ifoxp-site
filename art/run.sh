#!/usr/bin/env bash
# Runs a Blender script headless: art/run.sh <script.py> [-- args...]
#
# When the owner's PC render node answers (ssh host pc-render, RTX 5070),
# the art folder is copied there, Blender bakes on the GPU, and art/out comes
# back. Otherwise Blender runs here in Docker, on CPU, capped so a bake does
# not starve the server's other services. ART_NODE=local forces the server.
set -euo pipefail
cd "$(dirname "$0")/.."
IMAGE=ifoxp-art:5.0.1
NODE="${ART_NODE:-pc-render}"

if [ "${1:-}" = "--version-check" ]; then
  docker image inspect "$IMAGE" >/dev/null 2>&1 || docker build -q -t "$IMAGE" art >/dev/null
  exec docker run --rm "$IMAGE" blender --version
fi
script="$1"; shift

# after Blender: quantize positions (KHR_mesh_quantization, decoder-free; uvs are
# left alone: a remapped uv would need KHR_texture_transform, which our shader
# ignores), then pack uvs and colours (tools/pack.mjs). Already-quantized files are skipped.
pack() {
  ls art/out/*.glb >/dev/null 2>&1 || return 0
  # pack first: gltf-transform writes interleaved vertex buffers, which pack.mjs leaves alone
  docker run --rm -u "$(id -u):$(id -g)" -v "$PWD":/w -w /w node:22-alpine node tools/pack.mjs art/out/*.glb >&2
  for f in art/out/*.glb; do
    grep -q KHR_mesh_quantization "$f" && continue
    docker run --rm -u "$(id -u):$(id -g)" -e HOME=/tmp -e npm_config_cache=/tmp/npm -v "$PWD":/w -w /w node:22-alpine \
      npx -y @gltf-transform/cli@4.1.0 quantize "$f" "$f" --pattern POSITION >/dev/null 2>&1 \
      || echo "art: quantize failed for $f" >&2
  done
}

if [ "$NODE" != "local" ] && ssh -o ConnectTimeout=3 -o BatchMode=yes "$NODE" true 2>/dev/null; then
  echo "art: baking on $NODE (GPU)" >&2
  ssh "$NODE" 'blender --version | head -1' | grep -q '^Blender 5\.0\.1' \
    || { echo "art: $NODE does not have Blender 5.0.1" >&2; exit 1; }
  # a clean copy every time: no stale modules from an earlier run, no stale output
  ssh "$NODE" 'rm -rf ~/ifoxp/art && mkdir -p ~/ifoxp/art/out'
  tar -C art --exclude=out --exclude='__pycache__' -cf - . | ssh "$NODE" 'tar -C ~/ifoxp/art -xf -'
  status=0
  remote_args=$(printf '%q ' "$script" "$@")
  ssh "$NODE" "cd ~/ifoxp/art && ART_DEVICE=CUDA ART_BAKE_DEVICE=CUDA blender -b --factory-startup -noaudio -P $remote_args" || status=$?
  mkdir -p art/out
  ssh "$NODE" 'tar -C ~/ifoxp/art/out -cf - .' | tar -C art/out -xf -
  [ "$status" -eq 0 ] && pack
  exit $status
fi

echo "art: baking on this server (CPU)" >&2
docker image inspect "$IMAGE" >/dev/null 2>&1 || docker build -q -t "$IMAGE" art >/dev/null
docker run --rm --cpus=8 -u "$(id -u):$(id -g)" -e HOME=/tmp -v "$PWD":/w -w /w/art "$IMAGE" nice -n 15 \
  blender -b --factory-startup -noaudio -P "$script" "$@"
pack
