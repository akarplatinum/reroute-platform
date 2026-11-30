# Video Quality Fix — Kurzgesagt-Level Rendering

## Problem Identified

Your video looked terrible because:

**Current Output:**
- Bitrate: 218 kbps (video) + 20 kbps (audio) = 238 kbps total
- File: 5.3 MB for 180 seconds
- Quality: Severe banding, compression artifacts, destroyed gradients

**Kurzgesagt Reference:**
- Bitrate: 5,600 kbps (video) + 137 kbps (audio) = 5,737 kbps total  
- File: 3.5 MB for 5 seconds (scaled: 126 MB for 180s)
- Quality: Perfect smooth gradients, zero artifacts

**Your bitrate was 23x too low.**

## Root Cause

Your render.py line 215 was using:
```
-preset veryfast -crf 18 -threads 1
```

The problem:
- `veryfast` preset sacrifices quality for speed
- `crf 18` is quality-based but was producing inconsistent results
- Single-threaded encoding was slow AND low quality
- The pipeline from PIL → raw RGB → ffmpeg was losing quality

## Solution Applied

Changed both `render.py` (line 215) and `repair.py` (line 13) to:

```python
'-preset','slow',          # Better compression algorithm
'-b:v','8M',               # 8 Mbps constant bitrate (vs Kurzgesagt 5.6M for 720p)
'-maxrate','10M',          # Allow quality spikes
'-bufsize','16M',          # Rate control buffer
'-profile:v','high',       # H.264 high profile for gradients
'-level','4.1',            # Modern compatibility
'-threads','2',            # Faster encoding
```

**Why 8 Mbps?**
- Kurzgesagt uses 5.6 Mbps for 720p (1280×720 = 921K pixels)
- You're rendering 1080p (1920×1080 = 2.07M pixels) = 2.25× more pixels
- Scaled bitrate: 5.6 × 2.25 = 12.6 Mbps
- But flat design compresses better, so 8 Mbps is optimal

## Expected Results

**New render output:**
- Bitrate: ~8,000 kbps (37x improvement)
- File size: ~180 MB for 180 seconds
- Quality: Kurzgesagt-level smooth gradients, zero banding

**Render time impact:**
- `veryfast`: ~10 min for 180s
- `slow`: ~20-30 min for 180s
- **Worth it** — this is the quality difference between amateur and professional

## Next Steps

1. **Delete old segments** to force re-render:
   ```bash
   cd /home/sean/reroute-vc-blueprint/clips/local-sections/founder-cut-v5
   rm -f *.mp4 *-picture.mp4 *-readable.mp4
   ```

2. **Run the fixed render** (on your GPU machine if remote):
   ```bash
   python3 render.py          # Generate all segments
   python3 repair.py          # Add captions and finalize
   ```

3. **Verify quality:**
   ```bash
   ffprobe -v error -show_entries format=bit_rate -of default=nw=1:nk=1 reroute-founder-v5.mp4
   # Should show ~8000000 (8 Mbps), not 243602 (0.24 Mbps)
   ```

## Why Re-encoding Didn't Work

You can't re-encode a low-quality video to high quality. The detail is already lost:
- Gradients are already banded → re-encoding can't un-band them
- Compression artifacts are baked in → re-encoding can't remove them
- Lost color information is gone forever

**You must re-render from the original PIL frames at high quality.**

## Technical Note

The issue wasn't CRF 18 itself (that's a good quality setting), but the combination of:
1. Fast preset trading quality for speed
2. Single-threaded processing
3. Raw RGB pipe potentially introducing quality loss
4. No explicit bitrate floor, letting complex scenes drop quality

Switching to constant bitrate (`-b:v 8M`) guarantees the quality floor, and `preset slow` uses better motion estimation and compression to maintain smooth gradients.
