#!/usr/bin/env bash
# sync the page to the PC and run one measurement: run.sh <label> [query] [throttle]
set -e
cd /home/ifoxp/my-projects/ifoxp-site
ssh pc-render 'rm -rf ~/perf/site && mkdir -p ~/perf/site/spikes/portal'
tar -cf - spikes/portal/c/index.html spikes/portal/c/css spikes/portal/c/js spikes/portal/data | ssh pc-render 'tar -C ~/perf/site -xf -'
scp -q "$(dirname "$0")/perf.mjs" pc-render:perf/perf.mjs
ssh pc-render "cd ~/perf && export PROF=${PROF:-} PATH=\$HOME/node/bin:\$PATH && timeout 240 node perf.mjs '$1' '${2:-}' '${3:-1}'"
