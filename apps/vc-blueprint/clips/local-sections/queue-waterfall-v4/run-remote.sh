#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
remote_host="${REROUTE_RENDER_HOST:-reroute-gpu}"
scp -F "$HOME/.ssh/config" "$here/update.tar.gz" "$remote_host:reroute-queue-v4-update.tar.gz"
ssh -F "$HOME/.ssh/config" "$remote_host" 'cd "$HOME/reroute-v3-render"; tar -xzf "$HOME/reroute-queue-v4-update.tar.gz"; nohup timeout 45m bash clips/local-sections/queue-waterfall-v4/worker.sh > clips/local-sections/queue-waterfall-v4/render.log 2>&1 < /dev/null & echo "Submitted remote v4 worker PID $!"'
printf '\nStatus: bash %q status\n' "$here/remote.sh"
