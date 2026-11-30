#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
remote_host="${REROUTE_RENDER_HOST:-reroute-gpu}"
ssh -F "$HOME/.ssh/config" -o BatchMode=yes -o ConnectTimeout=10 "$remote_host" 'command -v python3; command -v ffmpeg; df -h "$HOME"'
scp -F "$HOME/.ssh/config" "$here/remote-render-package.tar.gz" "$remote_host:reroute-v3-render-package.tar.gz"
ssh -F "$HOME/.ssh/config" "$remote_host" 'mkdir -p "$HOME/reroute-v3-render"; tar -xzf "$HOME/reroute-v3-render-package.tar.gz" -C "$HOME/reroute-v3-render"; cd "$HOME/reroute-v3-render"; nohup timeout 45m bash clips/local-sections/current-v3/remote-worker.sh > clips/local-sections/current-v3/remote-worker.log 2>&1 < /dev/null & echo "Submitted remote worker PID $!"'
printf '\nStatus: bash %q status\n' "$here/status-remote.sh"
