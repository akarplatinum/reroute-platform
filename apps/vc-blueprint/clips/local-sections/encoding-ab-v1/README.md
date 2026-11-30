# Encoding comparison / same source

Ten-second source generated once into lossless FFV1 RGB, then encoded with three settings. No provider calls or artwork changes.

| Export | Bytes | Video kbps | SSIM after common YUV420 conversion |
|---|---:|---:|---:|
| A_veryfast_crf18 | 233654 | 184.0 | 0.997749 |
| B_slow_8Mbps | 1367940 | 1091.4 | 0.998981 |
| C_slow_crf18 | 277650 | 219.2 | 0.998493 |

B uses5.85x A file bytes in this clip; achieved~1.09Mbps despite an8Mbps target. That target is not strict CBR. Slow/CRF18 is the control separating the preset from bitrate-target changes.

The higher-rate encode improves the global fidelity metric. These scores do not establish a meaningful perceptual improvement, fix anatomy, or prove zero banding. Native frames already contain the character designs and motion. Full-size A/B/C exports are available locally; the half-size split-screen is only a convenient playback overview. Do not use the reduced/re-encoded overview as pixel-level proof.

Lossless master remains remote; no full-film rerender started.
