#!/usr/bin/env bash
set -euo pipefail
pilot_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ssh_config="/home/sean/.ssh/config"
scp -F "$ssh_config" "$pilot_dir/render.py" reroute-gpu:/home/ubuntu/video_generation/scripts/render_opening_pilot_v1.py
ssh -F "$ssh_config" -o BatchMode=yes -o ConnectTimeout=10 reroute-gpu 'bash -s' <<'REMOTE'
set -euo pipefail
render_dir=/home/ubuntu/video_generation/outputs/reroute-opening-pilot-v2
mkdir -p "$render_dir"
if test -f "$render_dir/state.json"; then
  existing_stage=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1])).get("stage","unknown"))' "$render_dir/state.json")
  if test "$existing_stage" = failed; then
    archive_dir="$render_dir/failed-$(date -u +%Y%m%dT%H%M%SZ)"
    mkdir -p "$archive_dir"
    mv "$render_dir/state.json" "$archive_dir/state.json"
    if test -f "$render_dir/render.log"; then mv "$render_dir/render.log" "$archive_dir/render.log"; fi
  else
  cat "$render_dir/state.json"
  printf '\nExisting attempt found. No duplicate launched.\n'
  exit 0
  fi
fi
nohup timeout 1200 flock -n "$render_dir/generation.lock" /home/ubuntu/video_generation/venv/bin/python -u /home/ubuntu/video_generation/scripts/render_opening_pilot_v1.py > "$render_dir/render.log" 2>&1 < /dev/null &
render_pid=$!
printf 'Submitted bounded GPU test; process %s.\n' "$render_pid"
printf 'Status: %s/state.json\nLog: %s/render.log\n' "$render_dir" "$render_dir"
REMOTE
