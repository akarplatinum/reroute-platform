#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
project_dir="$PWD"
out="$project_dir/clips/local-sections/queue-waterfall-v4"
exec 9>"$out/worker.lock"
flock -n 9 || { echo 'V4 already running'; exit 3; }
trap 'echo failed > "$out/state.txt"' ERR
trap 'echo interrupted > "$out/state.txt"; exit 124' TERM INT
echo reference-audit > "$out/state.txt"
python3 "$out/reference-audit.py" > "$out/reference-audit.json"
test -x "$project_dir/.render-venv/bin/python"
test -f "$project_dir/clips/local-sections/current-v3/reroute-v3.mp4"
echo rendering > "$out/state.txt"
"$project_dir/.render-venv/bin/python" "$out/build.py"
echo complete > "$out/state.txt"
