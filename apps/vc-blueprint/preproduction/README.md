# Script/storyboard working area

Current phase: script and storyboard. Sean will explicitly switch to production mode after the direction and animation plan are agreed.

Open `index.html` to review. Header/subheader, narration, per-section notes and dropdowns save in browser storage when available. Export JSON for durable handoff; browser changes do not automatically overwrite canonical files or authorize jobs.

Canonical editable content: `story.json`. `workflow.json` records the phase. `reference-roles.json` separates the original visual reference from composition sketches. All boards are composition only, never final style conditioning.

After changing canonical story data, publish with:

```bash
python3 preproduction/publish.py
python3 preproduction/publish_review.py
```

Do not rerun `seed-direction-v1.py` over edits: it preserves the initial authored draft and would overwrite curated content/mode. Prior films and V3/V4 revisions remain historical evidence; they are not the current approved production plan.

Read `MCP-PRODUCTION-ROUTING.md` for the later Higgsfield Studio/MCP handoff. No media upload, paid generation, render worker, training, narration or publication was started to make these planning documents. Static SVG sketches and HTML are authored documents, not generated finished assets.

The current timing is176seconds, not a locked recording. The script contains draft narration only; audio remains deferred. Production quality is established by a reviewed short pilot after the explicit handoff, not by these boards or source validation.
