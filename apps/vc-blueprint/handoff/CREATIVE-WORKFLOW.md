# ReRoute creative workflow and installed skills

Project-local skills are installed under `.agents/skills/`, with matching `.codex/skills/` links. The session mounts `/home/sean/.agents` and `/home/sean/.codex` read-only, so no global installation was possible. Agents working in this project can use these skills on the next turn through these paths and the project AGENTS.md index.

| Skill | Source / purpose | Scope here |
|---|---|---|
| humanizer | [blader/humanizer v3.1.0](https://github.com/blader/humanizer/tree/225a6f39ac85f76ee48dbad772ea4abe4ed6c9d8). Removes generic writing patterns while preserving supplied facts. | Apply to narration and investor-facing copy. Pinned to the no-invented-facts version; do not automatically update. |
| storyboard | [LangChain design-agent](https://github.com/langchain-ai/design-agent/tree/a389e53c6d16b8139c233d7c666cda1255e30cb1/skills/storyboard). Argument, beat changes, carries between shots, before/after poses. | Planning guidance. Its original workspace/tool paths need adaptation; use the ReRoute files and established local renderer. |
| motion-direction | [LangChain design-agent](https://github.com/langchain-ai/design-agent/tree/a389e53c6d16b8139c233d7c666cda1255e30cb1/skills/motion-direction). Staging, pacing, purposeful movement, reading holds and review. | Direction/craft guidance. This installation does not install HyperFrames or its host tools. |
| sound | [LangChain design-agent](https://github.com/langchain-ai/design-agent/tree/a389e53c6d16b8139c233d7c666cda1255e30cb1/skills/sound). Cue planning, synth family, mixing/mastering methods. | Local synth cue generator passed. Upstream Node master helper reported EPERM in this sandbox; the existing Python/FFmpeg audio route remains in use. Full upstream score wrapper also expects its workspace audio-lint helper. No paid provider calls. |
| remotion-best-practices | [Official Remotion skills](https://github.com/remotion-dev/skills/tree/3e20ac75161bc34468845df714701cc9bf6075f4/skills/remotion-best-practices). Timed UI, animation, media, captions, rendering and interactivity references. | Guidance for a future Remotion/interactive implementation. No Remotion runtime, paid license, or framework migration was installed or authorized by this step. |

The LangChain source is a newer project. Its guidance was chosen after reading the relevant skills and inspecting the bundled scripts, not from adoption counts alone. Humanizer and Remotion repository metadata were also reviewed. Exact revisions, archive hashes and installed file hashes are in `skill-review/installed-skills.json`; each skill has its own SOURCE.json. No unreviewed package install scripts ran.

The normal Python/network installer and discovery CLI could not resolve network hosts. Public pinned archives were fetched through the working curl route, then extracted, validated and copied with the official Codex installer helper functions. Unrelated repository symlinks were excluded. Existing skills were not overwritten.

## Current phase — script and storyboard

Sean explicitly set planning first, followed by a later “let’s go into production mode” handoff. Read `../preproduction/workflow.json`, `../preproduction/story.json` and `CURRENT-CREATIVE-DIRECTION.md`. Older render plans are not current execution instructions. No new production jobs or paid generation in planning mode. Heavy processing remains remote.

## Use on this film

1. Read `NARRATIVE-MAP-KEEP-CHANGE.md`, `SECTION-02-SMALL-CHANNEL-OUTSOURCE.md`, and the latest `SCRIPT-TIGHTENING-V3.md`. Founder anecdotes come from Sean; market figures retain their source/period/scope.
2. Use Humanizer for prose without losing the specific jokes or the grandmother/email detail. The anecdote shows the operating system could unlock sales; ReRoute’s user remains the brand.
3. Use storyboard’s intention/change/carrier fields. Each beat should develop a consequence. Preserve the approved one-listing/one-payout sequence.
4. Use motion-direction’s craft references to motivate movement, vary attention, and inspect transitions. Existing project style/constraints override its generic presets. Do not substitute mandatory all-left slides, random effects, or a different framework for character acting.
5. Use sound’s cue planning and density guidance. Sean deferred voiceover and requested effects only. Do not generate VO, music, or provider SFX just because upstream defaults suggest doing so.
6. Preserve prior approved/source cuts. V3 now has a verified180second remote render and repaired audio receipt; v4 queue/waterfall source is prepared but remote rendering is not established. Consult the current verification receipt rather than older draft statuses.

## Quality checks requested by Sean

Writing: remove repeated explanations, abstract sales language and inflated claims. Keep concrete actions and authentic details. Read the script as one causal argument. Every number remains sourced, measured or explicitly illustrative.

Picture: use `/home/sean/Kurzgesagt-animation-style-dark-navy-ba.mp4` as the style reference. Storyboards and blocking images describe composition only. Preserve character identities and the actual product listing. Animate contacts, decisions and consequences; use purposeful holds for reading, rather than idle wobble. Inspect intermediate frames, eyes, handoffs, crops, and the joins between scenes. Keep text editable and composited clearly.

Sound: align cues to actual actions, establish a consistent UI family, use silence before the glare/price collapse, preserve tails at edits, and keep the retail scan motif for the future-store callback. Do not make every action a synthetic beep. Measured loudness and true peak are technical evidence, not proof that the sound design feels natural. The current effects-only film need not be forced to an upstream -14LUFS music/VO target.

Review: describe visual evidence and unresolved creative weaknesses. A clean decode,1080p export or installed skill does not establish Higgsfield-level production quality.

Engineering brain: `/home/sean/reroute-engineering-brain/INDEX.md` supplies source-linked foundations, playbooks and dated experiment receipts. It does not replace current creative direction or permit background jobs.
