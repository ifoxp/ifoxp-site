#!/usr/bin/env bash
# Pins the map as it is now: every project's place (new ones included, as the next layer), the group and district names.
# Run it after adding projects and checking them on the map; commit data/pins.json with the data.
# usage: tools/stable/pins.sh            (writes spikes/portal/data/pins.json; the old one is kept as pins.prev.json)
set -euo pipefail
WT=/home/ifoxp/my-projects/ifoxp-site; D=$WT/spikes/portal/data; tmp=$(mktemp -d)
"$(dirname "$0")/check.sh" "$tmp/now.json" '?gl=0'
[ -f "$D/pins.json" ] && cp "$D/pins.json" "$D/pins.prev.json"
python3 - "$tmp/now.json" "$D/pins.json" <<'PY'
import json, sys
run = json.load(open(sys.argv[1]))['?gl=0']
if run['errors']: sys.exit('page errors: ' + '; '.join(run['errors']))
json.dump(run['pins'], open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
print('pinned', len(run['pins']['projects']), 'projects; new this time:', ', '.join(run['newIds']) or 'none')
PY
