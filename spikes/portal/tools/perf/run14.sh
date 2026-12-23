#!/usr/bin/env bash
# sync the page to the PC and run the round-14 checks: run14.sh <label> [query] [throttle]; frame shots land in pc-render:~/perf/<label>/
set -e
cd /home/ifoxp/my-projects/ifoxp-site
ssh pc-render 'rm -rf ~/perf/site && mkdir -p ~/perf/site/spikes/portal'
tar -cf - spikes/portal/c/index.html spikes/portal/c/css spikes/portal/c/js spikes/portal/data | ssh pc-render 'tar -C ~/perf/site -xf -'
scp -q "$(dirname "$0")/perf14.mjs" pc-render:perf/perf14.mjs
ssh pc-render "cd ~/perf && rm -rf '$1' && export PATH=\$HOME/node/bin:\$PATH && export PROF=${PROF:-} && timeout 300 node perf14.mjs '$1' '${2:-}' '${3:-1}'"
