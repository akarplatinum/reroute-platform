# Why the earlier quality was poor — and the production correction

## Evidence from this project

The original reference is `/home/sean/Kurzgesagt-animation-style-dark-navy-ba.mp4`, not the rough storyboard. Its contact sheet is `reference-contact.png`.

The original has populated shelf environments, varied poses and a pronounced camera pullback that reveals progressively more sellers. That changing scale and visual density is absent from v3. V3 was a near-static comparison slide: four recolored copies, scale-to-appear entries, fixed faces with small pupil offsets, and an isolated hop. Its authoring code flattened the character's wing, torso and legs into one PNG before animating. Only eyes, tags and whole-image scale/position were independently animated. No output resolution, GPU size or upscaler could recover acting that the scene never contained.

V3 also omitted the original standoff edit and distinct masked/counterfeit characters. A clean shape is only a drawing check. The previous bounded QA was not evidence of visual parity; presenting it near the user's requested quality threshold was too generous.

## Research: primary-source findings

1. Higgsfield's Seedance guide distinguishes image style references, video motion references, and character references. It recommends a short test, specific action/camera direction, full-clip inspection, changing one variable at a time and increasing resolution after composition works. It also describes saved Elements for consistency across generations. This supports separating character design, choreography and final generation rather than feeding a rough storyboard as the art source.
   https://higgsfield.ai/creator-hub/help-center/ai-models/how-do-i-use-seedance

2. Higgsfield's current model help identifies Seedance for connected character scenes, motion-control workflows for transferring movement, and editable vectors for scalable brand graphics. These are alternative production capabilities; model availability and cost in Sean's account have not been verified during this revision. No inference that a Studio workspace by itself guarantees quality.
   https://higgsfield.ai/enterprise-help-center/platform/ai-models

3. Blender's official Grease Pencil documentation distinguishes whole-object motion from point deformation, frame-by-frame drawings and inherited armature/hook animation. V3 used almost exclusively the first category. Real articulated motion requires separable parts and authored poses. Blender is a possible editor; installing it alone does not supply good art or timing. The official text was retrieved via Firecrawl and saved under `.firecrawl/reroute-animation-principles.json`.
   https://docs.blender.org/manual/en/latest/grease_pencil/animation/introduction.html

## Changes implemented in v4

- Restore a ten-second listing-to-seller-world-to-standoff edit.
- Establish an actual fictional product detail page and seller offer; a bottle thumbnail is the product, not a character or a box standing in for a listing.
- Restore five sellers with helpful quail, derpy chicken, additional ordinary reseller, balaclava bird and distinct counterfeit seller.
- Separate vector body, feet, wing, face, beak, crest, mask and accessories; render at native 1920×1080.
- Add anticipation, articulated wing rotation, landing recovery, staggered arrivals, source labels, opposing gazes, timed closeup cuts, diagonal showdown and return-wide.
- Add original stereo transaction/arrival/cut/release sound effects. No temporary robotic voiceover.
- Keep exact typography and prices composited rather than generated.
- Preserve the previous revision for comparison. No paid generation submitted.

## What still determines final quality

This remains an authored 2D motion-graphics revision. It does not inherit the source video's finished character art or animation merely because it uses similar colors. Judge the complete exported sequence at normal speed. Do not call this a matched-quality final based on a frame sheet or successful encode.

For the full three-minute opener: approve a production character/style sheet, build separate shot layouts, time narration first, use short reference-conditioned generation only when needed, and composite exact UI/economics independently. Reuse the same separable art for the interactive web listing/payout experience. Model fine-tuning and further hardware spend are not justified by the current evidence: the observed bottleneck is asset craft, staging and performance.

4. Rive's official comparison documents bones, meshes, weights and IK, with runtime interaction and data-driven state machines. This is a sensible later path for the reusable webpage characters. It does not automatically create the polished character art, and this revision has not created a .riv file or set up Rive.
   https://rive.app/rive-vs-spine

5. A useful newer option: Rive now documents a Linux-compatible CLI that builds .riv assets from text RML and can verify/render headlessly without a sign-in to begin. This could make the reusable interactive character pipeline agent-maintainable. This is researched capability, not an installed or tested dependency here.
   https://rive.app/agents

## V5 follow-through

The V4 review correctly rejected it as still too presentation-like. V5 removes all persistent internal-world titles and role labels, uses four main sellers consistently in the wide and standoff, moves the camera from an original-seller close view to a reveal of the three arrivals, supports staggered foot positions on a platform top, reduces head highlights, simplifies expressions into distinct reactions, and enlarges the confrontation portraits. Exact match to the source remains unproven.

A separate model experiment was initiated against the actual original video's frame at 0.7s: Wan2.2 TI2V-5B, pinned weights, isolated library target, CPU offloading, no new GPU instance. At research time the existing GPU reported NVIDIA A10G / 23,028 MiB with no allocation. The old working Diffusers installation was 0.30.0; Wan needs newer pipeline support, so existing packages are being preserved. The official Diffusers weights inventory is approximately 34.2 GB and fits the observed 51 GiB free with headroom. Setup/import/dependency validation is not a successful render. Do not report the model test as complete before a decoded artifact exists.

Primary technical sources: https://github.com/Wan-Video/Wan2.2 and https://huggingface.co/Wan-AI/Wan2.2-TI2V-5B-Diffusers . Repository revision recorded in setup script: b8fff7315c768468a5333511427288870b2e9635.

### Model test compatibility finding

The first real inference attempt exposed a concrete upstream incompatibility: Diffusers 0.35.1's tiled Wan encoder passed RGB tensors to the 5B model's patchified 12-channel encoder. Its non-tiled path performed patchification, while the tiled path skipped it. The official 0.36.0 source moves patchification before tiling and includes the matching unpatchification handling in tiled decode. The isolated test stack was upgraded to that release; no model weights were edited and the existing working environment remains unchanged. This is a pipeline compatibility fix, not a claim of improved video aesthetics.

Sources: https://raw.githubusercontent.com/huggingface/diffusers/v0.35.1/src/diffusers/models/autoencoders/autoencoder_kl_wan.py and https://raw.githubusercontent.com/huggingface/diffusers/v0.36.0/src/diffusers/models/autoencoders/autoencoder_kl_wan.py .

The fixed library then exposed a second version seam: its ordinary-attention call passes `enable_gqa=False`, a keyword absent in the existing Torch 2.4.1 build. For this bounded test, a per-process adapter strips only that false no-op and explicitly rejects real grouped-query attention. A native CUDA probe verifies identical results with the adapter. This does not modify model weights or global Torch. A production setup should use a fully matched, pinned Torch/Diffusers environment rather than retain the compatibility shim indefinitely.

## Actual model results

Test 1 completed: 33 frames, native 1280×704 at 24fps (1.375 seconds), 35 steps, 285.7 seconds, peak Torch allocation 14.78 GiB with CPU offloading. Appearance stayed close to the supplied frame; new motion was modest. The locally decoded MP4 matches its remote SHA-256. This establishes operational inference and appearance preservation, not new-scene production quality.

Test 2 held the input, seed, duration and generation settings fixed and changed only the positive action prompt. It completed in 274.3 seconds at the same reported memory peak. Asking the center green bird for a head turn produced an anatomical substitution: its forward wing becomes a long beak-like form, while the torso and legs change. Creative QA rejected this result; it was not inserted into the edited demo. The input is a crowded frame with the target already airborne, so this is evidence about this conditioning setup, not a universal judgment about the model.

The immediate production requirement is a clean, isolated character and explicit turn/acting poses. Another weight-training run is not justified by these tests. Keep reference-conditioned generation for inspected shot-level performances; retain exact typography, listing state, payouts and graphs in compositing. Use only finished visual assets as final-generation references. Rough boards remain timing/specification aids.

See the V5 review for the revised 10-second edited clip, native GPU benchmark, rejected-test contact sheets and editable SVG assets. No Higgsfield credits were consumed. Actual AWS billing/credit draw remains unmeasured.
