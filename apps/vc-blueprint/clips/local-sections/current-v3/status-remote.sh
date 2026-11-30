#!/usr/bin/env bash
set -euo pipefail
remote_host="${REROUTE_RENDER_HOST:-reroute-gpu}"
ssh -F "$HOME/.ssh/config" -o BatchMode=yes -o ConnectTimeout=10 "$remote_host" 'cd "$HOME/reroute-v3-render/clips/local-sections/current-v3"; cat remote-state.txt; tail -8 remote-worker.log; if test -f verification.json; then cat verification.json; fi'
