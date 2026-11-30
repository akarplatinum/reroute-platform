# ReRoute reference study and training decision

Preserve our current birds, palette, product UI and red/white robot. Study reference craft while developing ReRoute's own design. No bulk videos downloaded, weights trained or provider credits spent in this revision.

## What helps this film now

The current film is rendered by Python/Pillow/CairoSVG with editable vector rigs and FFmpeg assembly. There is no learned video model in this rendering path. Fine-tuning weights cannot directly improve its gestures, text layout or cuts. Those require changes to assets, rigs, timing and editing.

Use a small curated reference board with source links and timecodes. Study one skill at a time: establishing a setting, a look before a cut, anticipation before a portal, contact when picking a product, timing a visual joke, and a quiet reading hold. Apply observations to original ReRoute shots. Keep reference video separate from storyboard/blocking images so blocking cannot accidentally become the art reference again.

Kurzgesagt describes research, writing, illustration, flat 2D animation with 3D elements and composed sound. Its process video describes roughly 1,200 hours per video. The production pipeline matters; collecting finished videos does not automatically teach directing judgment.

Sources: https://kurzgesagt.org/what-we-do?visit=videos and https://www.youtube.com/watch?v=uFk0mgljtns

## Where training could help later

LoRA adapts a generative model by training a smaller set of parameters. It can be useful for a recurring character or visual treatment; it does not supply editing, exact UI typography, accounting accuracy or reliable hand contacts. Hugging Face documents model-specific video LoRA training, including CogVideoX. Technical feasibility does not establish the desired quality or our AWS cost.

Sources: https://huggingface.co/docs/diffusers/training/lora and https://github.com/huggingface/diffusers/blob/main/examples/cogvideo/README.md

Before an experiment: identify the actual base model, license, supported recipe, GPU memory requirement and target inference workload. Curate original approved ReRoute art/animation and other material cleared for the intended use. Separate held-out shots and character poses. Exclude known bad frames. Bulk compressed third-party videos are not the recommended first dataset.

Run identical held-out ReRoute shot prompts against the base model and adapter, with fixed sampling settings and multiple seeds. Record GPU time and accepted-shot rate. Evaluate character consistency, coherent motion, contacts, editable composition, and usable seconds per GPU hour. Improvement must survive unseen shots; memorization is not success. No training job or bulk download is part of this film revision.

Keep essential UI and financial charts as deterministic overlays. A successful generative model could animate controlled scenes around them.

## Quality comparison

Compare craft through annotated human review: character identity, causal continuity, eye lines, attached hands/props, readable text, holds, motivated transitions and synchronized effects. Do not claim an objective percentage of another studio's quality. Compression metrics assess matching content's encoding fidelity, not how well a different story is directed.

The useful infrastructure now is an asset registry, reusable character rigs, timed shot specifications, repeatable rendering and independent contact-sheet review. This revision uses those locally; it does not claim a trained video system or parity with a staffed studio.
