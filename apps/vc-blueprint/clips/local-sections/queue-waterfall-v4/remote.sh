#!/usr/bin/env bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
remote_host="${REROUTE_RENDER_HOST:-reroute-gpu}"
case "${1:-status}" in
 status)
 ssh -F "$HOME/.ssh/config" "$remote_host" 'cd "$HOME/reroute-v3-render/clips/local-sections/queue-waterfall-v4"; cat state.txt; tail -10 render.log; test ! -f reference-audit.json || cat reference-audit.json' ;;
 download)
 ssh -F "$HOME/.ssh/config" "$remote_host" 'test "$(cat "$HOME/reroute-v3-render/clips/local-sections/queue-waterfall-v4/state.txt")" = complete'
 for name in reroute-v4.mp4 queue-waterfall.mp4 verification.json reference-audit.json; do
 scp -F "$HOME/.ssh/config" "$remote_host:reroute-v3-render/clips/local-sections/queue-waterfall-v4/$name" "$here/$name"
 done ;;
 *) echo 'Use status or download'; exit 2 ;;
esac
