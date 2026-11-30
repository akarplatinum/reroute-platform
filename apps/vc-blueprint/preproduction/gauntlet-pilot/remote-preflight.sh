#!/usr/bin/env bash
set -euo pipefail
# Read-only. No install, download, instance mutation or model execution.
ssh -F /home/sean/.ssh/config -o BatchMode=yes -o ConnectTimeout=8 reroute-gpu '
date -u
for tool in python3 ffmpeg ffprobe blender nvidia-smi ollama; do
  command -v "$tool" || true
done
if command -v nvidia-smi >/dev/null 2>&1; then
  nvidia-smi --query-gpu=name,memory.total,memory.free --format=csv,noheader
fi
df -h / /home/ubuntu
for root in /home/ubuntu/ComfyUI /home/ubuntu/comfyui /home/ubuntu/video_generation; do
  if [ -d "$root" ]; then
    echo "INSPECTED_MODEL_ROOT=$root"
    find "$root" -maxdepth 4 -type f \( -name "*.safetensors" -o -name "*.gguf" -o -name "*.ckpt" \) -print -quit
  fi
done
'
