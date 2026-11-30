# Higgsfield Studio / MCP coordination

Current phase: script and storyboard. Read-only provider setup/capability inspection is allowed; no production job is authorized by this document. Sean will explicitly switch to production mode after the direction is agreed.

## How the research is used

Each storyboard section links engineering-brain principles. P11/P12 govern acting and contacts; P13 continuity; P16 waterfall arithmetic; P21 reference roles; P24 attempts versus accepted takes. Source scope and dated receipts remain attached. They inform decisions; they do not certify a new output's quality.

## Execution surface must be named honestly

Record whether a shot uses Cinema Studio, a direct generation model, a motion-control workflow, authored animation or the compositor. Do not call a generic generation request “Studio” merely because it uses Higgsfield. Published website features do not establish that a specific feature is exposed through the currently connected MCP.

Last readiness check: the connected balance tool returned970credits/Plus, and the remote media sandbox ran a successful preflight. That is dated evidence, not a reserved production budget or proof of future availability. Refresh before spending. Current sandbox has FFmpeg/ffprobe/Node/Pillow/NumPy; no Torch/Blender/CairoSVG was found, GPU access was unverified. No new installation or training is approved now.

## During planning

- Read `get_preset_instructions` and `get_workflow_instructions` as needed; catalog reads create no film.
- Inspect `models_explore` with an unfiltered list before selecting a model; then inspect exact input roles and parameters. This need not happen before the story's purpose is defined.
- Prepare shot descriptions and separate identity/style/location/motion/layout inputs. Do not upload blocking sketches as style conditioning.
- If quoting a concrete direct video request, `generate_video` supports **params.get_cost=true**. This returns a quote without submitting a job. A quote does not establish input validity or adequate balance. No quote-only call is required just to draft a story.

## After an explicit production-mode handoff

1. Identify the exact reviewed storyboard version and changed/approved sections. Confirm the selected visual identity, product UI, reference roles and pilot acceptance standard.
2. Resolve the actual Higgsfield workflow and model. For generative acting, inspect the selected model's support for identity/video references, duration and audio. For requested finished-file assembly load `video-montage`; for native editable graphics/layout work load `video-editing`. Do not automatically activate an ad/faceless-video workflow that conflicts with this product demo or effects-only direction.
3. Resolve or create the proper working destination only within the user's chosen project scope. Check existing preferences and project metadata; never invent IDs.
4. Upload only approved inputs through `media_upload` → successful PUT → `media_confirm` (or supported URL import). In generation `medias[].value` is a confirmed media/job ID; each `role` must match the chosen model's schema.
5. Obtain the actual cost-only result for the exact pilot settings. Record its cost, quote time, reference IDs, prompt version, any adjustments and approved budget. Production mode is not unlimited authorization to spend the account balance. Respect any supported request-level cost controls; do not invent an unsupported `max_credits` parameter.
6. Produce one short motion pilot and persist returned job IDs. Poll with `jobs_wait` (within tool timeout limits). An ambiguous submission is reconciled before a retry, never blindly resubmitted.
7. Review actual motion against the reference and the approved poses. Maintain count, identity, eye lines, hand/prop contacts, readable text and one payout. Keep rejected takes and reasons. A technical completed state is not creative acceptance.
8. Composite exact text, prices, waterfall totals, captions and UI. Use the remote sandbox/worker; export durable outputs before relying on ephemeral storage. No heavy laptop render.
9. After the pilot is accepted, expand using the same identity/reference and shot conventions. Preserve per-shot/version receipts and the cumulative budget.
10. Run stream/decode checks and creative review, then export a review file. Public publication or external messaging are separate actions, not automatic consequences of production mode.

## Per-shot production record

Shot ID; storyboard version; execution surface; model/version; prompt version; identity/style/location/motion/layout references; confirmed input IDs; duration/resolution/audio; quoted credits; approved budget; provider job ID; status; result files; observed charge if available; acceptance/rejection reason; revision links.

No model training is a dependency for the first film. A later training pilot needs its own model-specific plan, hardware fit, data/evaluation evidence and scope. Voiceover is currently draft text only; generating it requires Sean's later direction.

## Planning-time model/cost inspection

CinemaStudio4.0 was found in the unfiltered paginated catalog and its schema inspected: omni_reference supports video_references and separate image/start/end/audio roles. Studio3.0 inspected roles were image/start/endimage; do not silently substitute it for a video-reference workflow. A cost-only10s/1080p/audio-offStudio4.0 request returned160credits; no media inputs were uploaded or validated, no job submitted. See pilot-cost-quote.json. Fullfilm cost remains unquoted.
