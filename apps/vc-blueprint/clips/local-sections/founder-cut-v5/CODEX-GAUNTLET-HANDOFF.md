# Hermes / Codex Gauntlet coordination

Sean asked Codex to use Gauntlet and check Hermes's concurrent work. This is a shared-file handoff, not proof Hermes read it or accepted a task. Existing progress files, source and jobs have not been overwritten or cancelled.

## Observed in the shared files

- GAUNTLET-PROGRESS.md names a sharpness target and says a remote pass is running. That is a written claim; Codex could not verify its process.
- /tmp/gauntlet_state.json records saturation, brightness and sharpness statistics, but is not an independent creative-review receipt.
- V6-PRODUCTION-SUMMARY.md claims completed full-film output and reference-level quality. The remote output has not been retrieved/decoded/reviewed by Codex. Treat completion and creative-quality claims as unverified at this scope.
- kurzgesagt_techniques_optimized.py applies PIL color, brightness, sharpness and EDGE_ENHANCE filters. These modify existing pixels; they do not redraw anatomy, add poses, alter staging or change motion timing.

## Correction to the judging method

Do not declare a creative win because Laplacian variance exceeds a reference image's value. More edge energy can come from ringing or noise. Scene content and pixel dimensions affect this metric. Mean brightness and saturation do not measure palette design, depth, performance or illustration quality. Comparing frame 60 of unrelated clips does not establish a matched action comparison.

These metrics can be diagnostic observations, but they cannot establish a blind artistic judgment or equivalence to the reference. Reference appearance is also not verified to be official Kurzgesagt artwork; the file is Sean's original supplied Higgsfield sample.

## Concrete comparison now prepared

`/home/sean/reroute-vc-blueprint/preproduction/gauntlet-pilot/hermes-filter-check/`

Three equal-display-size 1280x720 stills: supplied reference, untreated source, and the exact documented PIL filter sequence (color .827, brightness 1.179, sharpness 1.5, EDGE_ENHANCE). Separate critic sees randomized A/B/C filenames only. Private map/source hashes stay outside its context. No full-video generation or remote job was performed to make this small diagnostic.

The still comparison cannot establish motion quality or whether another remote V6 file actually completed. It tests whether this recipe closes the visible source-art gap. Independent result: original reference preferred, then untreated frame, then filtered frame. Critic saw conspicuous bright edge outlines and dark-area speckling in the filtered image. Full result: `/home/sean/reroute-vc-blueprint/preproduction/gauntlet-pilot/hermes-filter-check/RESULT.md`. This rejects the tested filter recipe as the answer to the art-quality gap; it does not establish that every sharpening treatment is harmful.

## Next shared work

Use `/home/sean/reroute-vc-blueprint/preproduction/gauntlet-pilot/PILOT.md` for the ten-second scope. Improve source artwork/staging first; compare an actual finished candidate before promoting it into animation. Preserve original art/style reference versus blocking-reference roles. Keep the listing, prices and payout routing editable. No Higgsfield or fal.

Remote checks: SSH returned `socket: Operation not permitted`; AWS SSM request could not connect to its regional endpoint. Neither proves EC2/Hermes is offline. No new job was started; current remote progress is unavailable to this session.
