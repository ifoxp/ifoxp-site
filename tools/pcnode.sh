#!/usr/bin/env bash
# Runs npm for world/ on the owner's PC instead of this server (tests and the
# build are faster there and keep this server quiet): syncs world/, content/
# and the baked scenes over, installs dependencies when the lockfile changed,
# runs npm there and, after a build, brings world/dist back.
# Usage: tools/pcnode.sh test | run build | ...   (ART_NODE overrides the host)
set -euo pipefail
cd "$(dirname "$0")/.."
host="${ART_NODE:-pc-render}"
ssh "$host" 'mkdir -p ~/site/world ~/site/content ~/site/art/out'
rsync -a --delete --exclude node_modules --exclude dist --exclude public/scenes --exclude public/detect-gpu world/ "$host:site/world/"
rsync -a --delete content/ "$host:site/content/"
rsync -a --delete --include '*.glb' --exclude '*' art/out/ "$host:site/art/out/"
rsync -a art/palette.json "$host:site/art/palette.json"
ssh "$host" 'cd ~/site/world && export PATH=$HOME/node/bin:$PATH &&
  if ! cmp -s package-lock.json node_modules/.lock-copy 2>/dev/null; then
    npm ci --no-audit --no-fund --loglevel=error && cp package-lock.json node_modules/.lock-copy
  fi' >&2
status=0
ssh "$host" "cd ~/site/world && PATH=\$HOME/node/bin:\$PATH npm $(printf '%q ' "$@")" || status=$?
if [ "${1:-}" = run ] && [ "${2:-}" = build ] && [ "$status" = 0 ]; then
  rsync -a --delete "$host:site/world/dist/" world/dist/
fi
exit "$status"
