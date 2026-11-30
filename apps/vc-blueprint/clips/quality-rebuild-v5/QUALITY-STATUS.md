# Latest quality status

## Delivered local revision

`listing-standoff-v5.mp4`: 10 seconds, native 1920×1080, 24fps, H.264, original 48kHz stereo Foley, no narration. The shot now establishes a product offer, a simplified payment, an internal marketplace shelf, three distinct arrivals, individual eye inserts, diagonal standoff and return wide. Four main identities are present consistently. `index.html` provides playback, the actual reference, v3 comparison, and local exportable review notes.

Full decode and sampled-color continuity checks passed. Visual assessment uses actual decoded frames. Normal-speed human playback/audio judgment has not been performed here. This is improved, unapproved motion graphics, not a claim of finished reference quality or a complete three-minute opening.

## Why v3 failed the target

It animated simplified whole-character PNGs with tiny eye movement, changing scale and a hop. The source has directed acting, populated environments and a purposeful pullback. Rendering cleanly at 720p could not make those missing production layers appear. The earlier bounded QA was too weak a threshold for the user's quality target.

## Separate model benchmark

An isolated Wan2.2 TI2V-5B benchmark completed on the already-existing GPU, conditioned on a frame extracted from the actual supplied reference. The remote original video SHA-256 was verified as `55adea3ae06befac7ed142713157e8920622712e1b47b2e39ec7fd3e8e40e27d`, identical to the laptop original. No storyboard or procedural rig is allowed as fallback input. See `wan-reference-input.json`, `wan_setup.py`, `wan_render.py` and remote `/home/ubuntu/video_generation/outputs/wan-reference-quality-v1` for provenance/status. The first output was downloaded with hash verification and decoded locally; the directed follow-up was rejected for anatomical drift.

The modern model stack is isolated from the original working environment. No new instance or Higgsfield generation was launched. No training or fine-tuning was performed. Actual AWS billed cost/credit draw has not been measured.

## Research

See `../quality-rebuild-v4/RESEARCH-AND-ROOT-CAUSE.md` for primary sources and production findings. Rive is a researched future option for reusable website character rigs; no .riv file or Rive environment has been created here.

The first Wan benchmark completed and decoded locally; source and result hashes are recorded in WAN-BENCHMARK-RESULT.json. A second single-variable direction test completed technically but failed anatomy QA and was rejected (WAN-DIRECTED-RESULT.json). Neither model test is a completed narrative shot. The delivered V5 clip uses the controlled renderer, not rejected footage.
