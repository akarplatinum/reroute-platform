#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
remote_host="${REROUTE_RENDER_HOST:-reroute-gpu}"
remote_dir='reroute-v3-render/clips/local-sections/current-v3'
scp -F "$HOME/.ssh/config" "$here/repair-audio.py" "$remote_host:$remote_dir/repair-audio.py"
ssh -F "$HOME/.ssh/config" -o BatchMode=yes "$remote_host" 'cd "$HOME/reroute-v3-render/clips/local-sections/current-v3"; flock -n worker.lock python3 repair-audio.py'
scp -F "$HOME/.ssh/config" "$remote_host:$remote_dir/reroute-v3.mp4" "$here/reroute-v3.mp4"
scp -F "$HOME/.ssh/config" "$remote_host:$remote_dir/verification.json" "$here/verification.json"
printf '\nVerified video downloaded to: %s/reroute-v3.mp4\n' "$here"
