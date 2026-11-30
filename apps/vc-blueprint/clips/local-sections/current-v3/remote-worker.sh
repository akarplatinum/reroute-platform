#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../../.."
project_dir="$PWD"
out="$project_dir/clips/local-sections/current-v3"
exec 9>"$out/worker.lock"
flock -n 9 || { echo 'A v3 worker is already running.'; exit 3; }
trap 'printf "failed\n" > "$out/remote-state.txt"' ERR
printf 'preflight\n' > "$out/remote-state.txt"
command -v ffmpeg >/dev/null
command -v ffprobe >/dev/null
ffmpeg -hide_banner -filters 2>/dev/null | awk '/ ass /{found=1}END{exit !found}'
test -f /usr/share/fonts/truetype/dejavu/DejaVuSans.ttf
python3 -m venv "$project_dir/.render-venv"
"$project_dir/.render-venv/bin/pip" install 'Pillow>=10,<13' 'numpy>=1.26,<3' 'CairoSVG>=2.7,<3'
python_bin="$project_dir/.render-venv/bin/python"
printf 'rendering\n' > "$out/remote-state.txt"
"$python_bin" "$out/scenes.py" outsource counterfeit pricewar invidica brand retail
printf 'assembling\n' > "$out/remote-state.txt"
"$python_bin" "$out/assemble.py"
printf 'verifying\n' > "$out/remote-state.txt"
ffmpeg -v error -nostdin -i "$out/reroute-v3.mp4" -f null -
ffprobe -v error -count_frames -show_entries stream=codec_type,width,height,r_frame_rate,nb_read_frames,duration -of json "$out/reroute-v3.mp4" > "$out/ffprobe.json"
"$python_bin" - "$out" <<'PY'
import sys,json,pathlib,hashlib,datetime
p=pathlib.Path(sys.argv[1]);data=json.loads((p/'ffprobe.json').read_text());v=next(x for x in data['streams'] if x['codec_type']=='video');a=next(x for x in data['streams'] if x['codec_type']=='audio')
assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_read_frames']))==(1920,1080,'24/1',4320),v
assert abs(float(a['duration'])-180)<.15,a
(p/'verification.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),rendered_remotely=True,video=v,audio=a,full_decode='passed',sha256=hashlib.sha256((p/'reroute-v3.mp4').read_bytes()).hexdigest(),voiceover=False,provider_calls=0,training_job=False),indent=2))
PY
printf 'complete\n' > "$out/remote-state.txt"
