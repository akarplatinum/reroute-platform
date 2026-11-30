# ReRoute VC Demo Blueprint

A local nine-page sketch and annotation workspace for Sean → Hermes → Astra/Higgsfield → build agents. No installation or external assets required. No existing ReRoute demo was modified or deployed.

## Open

Open **ReRoute-VC-Demo-Blueprint.html** directly in your browser. It contains all drawings, styles and scripts in one file. No server is required. For a read-only printable pack, open **ReRoute-VC-Demo-Sketchbook.html** and use Print → Save as PDF.

Or start the local server:

```bash
cd /home/sean/reroute-vc-blueprint
node dev-server.cjs
```

Visit **http://127.0.0.1:4187**. The server listens only on localhost. To use another port, set BLUEPRINT_PORT before starting. Notes are tied to the browser origin/port.

## Annotate

- Choose a chapter on the left.
- Click an ID pin on a header, subheader, video stand-in or component.
- Write notes in the notebook on the right (below the sketch on mobile).
- Use category, priority, status and video-treatment dropdowns.
- Proposed header/subheader copy updates the sketch; component copy is exported as builder instructions.
- Notes save automatically to this browser. Export JSON as a portable backup.
- Export handoff creates a Markdown brief with all page/component/video requirements and your notes.
- More → Print all sketches / PDF includes all nine page sketches plus note space for every component.

Importing JSON merges by stable ID: incoming notes replace matching notes, other notes remain. It does not execute supplied text or HTML. There is no shared backend or cloud synchronization.

## Files

- index.html / style.css — workspace and responsive print layout
- content.js — page, component, character, model and video definitions
- scenes.js — original SVG drawings and interactive page sketches
- app.js — notes, navigation, demo state, persistence, downloads and printing
- handoff.js — portable handoff and validated notes import
- ReRoute-VC-Demo-Handoff.md — baseline production handoff (export again to include your notes)
- ReRoute-VC-Demo-Sketchbook.html — baseline printable sketchbook (browser Print → Save as PDF)
- docs/PRODUCTION.md — prompts and handoff workflow
- docs/DESIGN.md / docs/PLAN.md — scope and implementation record

Videos, booking, actual traction and capability verification are production inputs. All interactive examples are simulated. Revenue/cost examples are assumptions, not actual platform fee schedules or measured results.

## Checks

```bash
npm test
node --check app.js
node --check scenes.js
```

Browser QA uses existing Playwright/Chromium outside this folder; no runtime dependency is added to the deliverable.

## Astra creative review

Open **ReRoute-Astra-Creative-Review.html** for individual video storyboard review and the two effect previews. All eight scripts start as Draft. Notes and approvals are local; Export includes them for the next sketch pass. See docs/CREATIVE-README.md. No Higgsfield credits were spent.

## Current revision: original story restored

The active creative review now has Welcome, Marketplace landscape, Scene storyboards and Character guide tabs. The alternate X-ray is removed. The opening is165seconds/18shots, and the complete pack includes60 shot sketches plus compound subframes. See docs/CREATIVE-README.md and ReRoute-Original-Storyboard-Pack.zip.
