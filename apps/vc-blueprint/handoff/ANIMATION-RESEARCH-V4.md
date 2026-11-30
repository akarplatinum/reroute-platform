# Animation research → ReRoute integration · November16

## Diagnosis

Sean's feedback: long waits without enough character acting, a consistently inert arm, repeated margin explanation, and a disconnected financial graphic. The repair should change staging and motion, not merely increase resolution or add idle wobble.

## Findings applied

1. **Pose-to-pose acting, anticipation and overlap.** Toon Boom's principles distinguish anticipation, action timing, and follow-through. The revised queue has a receiving gesture, staggered portal landings, a glance toward the arriving rival, narrowed-eye confrontation, a repricing gesture, and a negative result. Each gesture has its own time; no continuous generic wing waving is added.
   - https://helpcentre.toonboom.com/hc/en-ca/articles/57087608774931-About-the-12-Principles-of-Animation
   - https://learn.toonboom.com/modules/animation-principles
2. **Connected limb targets.** Blender documents inverse kinematics as a way to control a connected chain. We use that principle in the existing 2D rig: a two-link shoulder/elbow/wrist solver with reachable targets and fixed segment lengths. This does not install Blender or promise a new rigging platform. Human scene rebuilds use this solver; bird wings remain editable vector poses with anchored shoulders.
   - https://docs.blender.org/manual/en/5.0/animation/armatures/posing/bone_constraints/inverse_kinematics/introduction.html
3. **An actual waterfall.** Datawrapper defines floating changes between an initial value and final total, with subtotals where needed. New bars are sale26 → minus10 assumed channel costs →16 seller payout → minus20 inventory acquisition → minus4 contribution. The16 payout is a subtotal, not an additional deduction. Inventory payment happened upstream; negative contribution is not negative settlement. All figures are illustrative, before overhead and taxes.
   - https://www.datawrapper.de/docs/how-to-create-a-waterfall-chart
4. **Continuity beats repeated explanations.** The birds stay beneath the same catalog entry as the upper listing area becomes the waterfall. One cash shower represents one original settlement. Other arrivals do not trigger duplicate payouts. Price changes begin with undercutting offers; the chart does not reset to35 after the listing has already reached32. The actual26-dollar waterfall has one reading hold, then the same SKU's35-dollar shelf/26-dollar online comparison motivates the retail consequence.

## Implementation

`clips/local-sections/queue-waterfall-v4/sequence.py`:20s continuous original vector scene, clear counterpart labels, editable composited type, original effects only. Not a generation prompt. `rigging.py`: connected two-link arms. `build.py`: integrates the new scene and regenerates human scenes on the server, removing the repeated40s listing/price/margin passage. Full candidate160s. Existing guru/class/theft story, founder anecdote, central ReRoute robot and retail vision remain.

All full renders run remotely. Prepared source and static SVG boards are not proof of a rendered or visually approved film. No training job, third-party video download or paid generation was started.

## YouTube scraper audit

Observed laptop state: no `yt-dlp` executable on PATH; older `extract_training_frames.py` operates on an existing local video. `lora_training_data/images` contains50files. The separate approved purple-reseller manifest reports8images,6basefamilies and `dataset_staged_not_trained`; it is not evidence of a successful model. The `muse_prefetch_and_download.py` production script fetches creative-review images, not YouTube videos. Older training plans propose batches of videos and costs, but those are proposals, not download receipts or measured training results.

No running scraper or completed bulk YouTube library was established by this scoped audit. Remote state remains unavailable from this sandbox. The remote update runs a read-only scoped reference inventory and exposes its receipt in status. It checks download-tool versions and candidate library records; it does not read cookies/history or automatically start downloads.

For a future reference pipeline, yt-dlp supports download archives for deduplication, output metadata and constrained downloads. Current YouTube extraction may require additional runtime/token support. A downloader being installed is not proof of successful extraction. Do not assume Chromium login makes a headless AWS downloader authenticated, or ship browser cookies as ordinary media assets.

- https://github.com/yt-dlp/yt-dlp
- https://github.com/yt-dlp/yt-dlp/wiki/Extractors

Keep references for timing/composition study separate from a training dataset. Prefer approved ReRoute artwork for adaptation. More third-party frames do not fix the deterministic renderer's limb geometry or timing.

## Current limits

This candidate implements the specific queue/economics and human-arm corrections. It reuses other footage and does not establish studio-level animation quality. Pose timing, contacts and joins still require remote-render inspection. Native full-video generation is not validated here. Firecrawl search failed DNS in this session; official documentation was researched through the working web tool instead.
