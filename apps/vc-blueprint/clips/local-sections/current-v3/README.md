# V3 remote production handoff

The three-minute revision is prepared, not rendered. Local render was stopped when Sean requested remote work. SSH socket creation and AWS API connectivity failed from the current sandbox. No remote job has been submitted.

Run on Sean’s normal terminal:

```bash
bash /home/sean/reroute-vc-blueprint/clips/local-sections/current-v3/run-remote.sh
```

Uses the configured reroute-gpu alias. No instance launch, paid generation or model training. Server preflight checks FFmpeg with ASS, fonts, Python and free space; isolated venv installs Pillow, NumPy and CairoSVG. Render has a 45-minute process bound and a single-worker lock. This is a CPU/vector rendering workload, even when run on a GPU host. No automatic EC2 shutdown, since server ownership/workloads have not been verified.

Status:

```bash
bash /home/sean/reroute-vc-blueprint/clips/local-sections/current-v3/status-remote.sh
```

Remote output: ~/reroute-v3-render/clips/local-sections/current-v3/reroute-v3.mp4. Success requires 4320 frames at 1920x1080/24fps, audio duration near180s and clean full decode. verification.json is created only after those pass. Retrieve only the completed MP4 and verification receipt, not the entire dataset or server.

Training is separate: see handoff/REFERENCE-STUDY-AND-TRAINING.md. No bulk third-party video dataset has been downloaded. No final new film or successful model training is claimed.

Cleanup removed20 exact duplicate media copies (32,716,663 bytes); old paths resolve via symlinks. Unique source files and completed2:44 baseline remain.
