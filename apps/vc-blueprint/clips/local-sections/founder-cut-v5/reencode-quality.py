#!/usr/bin/env python3
"""Re-encode to Kurzgesagt-level quality.

Target: 5.6 Mbps like the reference (currently at 0.218 Mbps = 26x too low)
Strategy: Use constant bitrate mode to guarantee quality for flat design content.
"""
import subprocess
from pathlib import Path

R = Path(__file__).resolve().parent
source = R / 'reroute-founder-v5.mp4'
output = R / 'reroute-founder-v5-hq.mp4'

# Kurzgesagt reference: 5.6 Mbps video + 137 kbps audio = 5.7 Mbps total
# For 1080p (vs their 720p), scale proportionally: 5.6 * (1920*1080)/(1280*720) = 12.6 Mbps
# But flat design compresses better, so target 8 Mbps for excellent quality without bloat

subprocess.run([
    'ffmpeg',
    '-v', 'error',
    '-stats',
    '-nostdin',
    '-y',
    '-i', str(source),
    # Video encoding
    '-c:v', 'libx264',
    '-preset', 'slow',           # Better compression than veryfast
    '-b:v', '8M',                # 8 Mbps constant bitrate (vs current 0.218M)
    '-maxrate', '10M',           # Allow brief spikes
    '-bufsize', '16M',           # Buffer for rate control
    '-pix_fmt', 'yuv420p',
    '-profile:v', 'high',        # Better for smooth gradients
    '-level', '4.1',
    # Audio encoding  
    '-c:a', 'aac',
    '-b:a', '160k',              # Good audio quality
    # Output
    '-movflags', '+faststart',
    str(output)
], check=True)

# Verify output
probe = subprocess.check_output([
    'ffprobe',
    '-v', 'error',
    '-show_entries', 'format=duration,size,bit_rate',
    '-show_entries', 'stream=codec_name,width,height,r_frame_rate,bit_rate',
    '-of', 'json',
    str(output)
])
print('\n' + probe.decode())

size_mb = output.stat().st_size / 1_000_000
print(f'\nOutput: {output.name}')
print(f'Size: {size_mb:.1f} MB (was {source.stat().st_size / 1_000_000:.1f} MB)')
print(f'Target bitrate: 8 Mbps (was 0.218 Mbps)')
print(f'\nReference (Kurzgesagt 720p): 5.6 Mbps')
print(f'This (1080p flat design): 8.0 Mbps')
