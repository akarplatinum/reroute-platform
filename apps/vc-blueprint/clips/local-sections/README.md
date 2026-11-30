# ReRoute local three-minute visual draft

Open `index.html`. Ten independently reviewable clips are also assembled as `reroute-opening-local-3min.mp4`: 34s + four 24s clips + five 10s clips = 180s. Earlier assets and original first opening are preserved.

Source: section01/renderer, section02/renderer, `next_three.py` for03–05, `final_batch.py` for06–10. `section-01-market-context/render.py` builds the revised opening. The current flat-vector bird rig is reused; old storyboard raster art is not a style reference.

All work is local: CairoSVG, Pillow, NumPy and single-thread FFmpeg. No network/provider calls. Cached original vector layers and sprites reduce repeated rendering work while output stays 1280×720 at24fps.

Tests: `verify_next_three.py`, `verify_final_batch.py`; per-section verification.json plus opening-verification.json record frame/duration/decode checks. Browser playback and timed-note interaction need manual review.

Each review page has localStorage timed notes and JSON export. There is no upload or backend. Use the separate notes key for each section.

Captions and local effects are included; final voiceover is not. Product actions and figures are illustrative, label is non-shipping sample, retail network is future vision. Verified traction and a booking URL are still needed before investor release.
