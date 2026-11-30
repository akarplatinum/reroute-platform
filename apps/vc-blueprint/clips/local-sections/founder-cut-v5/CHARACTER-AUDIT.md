# Character audit

Baseline: `render.py` as supplied, before the geometric redesign. Existing MP4s are historical outputs and remain untouched.

## Rendering system

The 244-line driver assembles 13 beats from `story.json`, not the six scenes summarized in CODEX-HANDOFF.md. Characters are Python-generated SVG fragments, rasterized with CairoSVG, resized/composited with Pillow, and encoded by FFmpeg at 1920×1080, 24 fps. Draft captions and procedural effects have independent timelines; no narration is generated.

`data/` contains ECOMSA source HTML, quarterly observations/provenance, a chart builder, preview SVG and README. It contains no character definitions. Preserve the 26-year dollar-growth correction in `helpful()`.

## Old anatomy and ownership

- `../isolated-performance-v6/render_listing.py`, reached through section-01 and `next_three`, owns the bird rig: ovoid silhouette, breast patches, crests, beaks, elaborate eyes and fixed wings.
- `../listing-performance/render.py` wraps that rig in `bird_art`, adding expressions/brows, cached `actor` sprites and portraits. Its art coordinates fit roughly −120,−235 to 120,25.
- `../queue-waterfall-v4/sequence.py` rewrites SVG strings in `posed_bird` to add independently posed wings. It depends on exact old path strings and palette tuples; replacing only the driver’s `drawbird` would miss this cast.
- `../section-02/render.py` calls its own imported `a.rig.bird` directly on a 1280×720 SVG stage. This is the classes instructor/student route.
- `../opening-motion/render.py` defines people using long limbs, a small head, hair, ears, nose/mouth, shirt gradients and jointed hands. `../queue-waterfall-v4/rigging.py` replaces their arms with two-link constraints. These are separate from birds.
- Driver `founder()` bolts hair circles/ellipse onto bird art. V3 `grandma()` injects cardigan and glasses using old SVG string replacements. Both need replacement; neither is an independent geometric character system.

## Scene map

| Beat | Baseline character route |
|---|---|
| opening | O clouds/exterior/interior/boardroom; human sprites |
| boardroom | V.outsource; O people and reseller bird |
| helpful | C.frame_svg reseller, then sourced chart |
| classes | C.frame_svg: seller/software setup, mentor video, learner and three arrivals |
| queue | Q.frame_svg four sellers, single payout, teleport arrivals |
| war | Q.frame_svg opposing seller glare and price collapse |
| theft | O person, driver bird, L listing sellers |
| history | driver founder Sean |
| invidica | driver Sean/Benjamin and L sellers |
| grandma | V.founder, V.grandma and O people |
| product | simulated product UI; no primary character |
| future | V.retail and O worker/customer |
| closing | typography; no characters |

## Redesign contract

Use one shared geometric SVG class and explicit adapters for the distinct SVG/Pillow entry points. Body diameter is 66% of nominal standing height; head diameter is one third of body diameter (the handoff’s more precise definition). Separate circular head, circular torso, paired semicircular limbs, two dot eyes; no old wings, hair overlays, beaks, nose, mouth, shading or gradients. Roles and labeled context preserve identities. Flat muted colors and #1a1a1a outlines, 2.5 output pixels. Opposing gaze remains directional; glare tilts the two eyes without adding facial features.

Keep existing scene timing, captions, reseller payout, price data, product simulation and sound cues. Classes validation is a silent bounded preview, not a new approved full film. Technical encode checks do not establish visual equivalence or user acceptance.

## Implementation and review

`kurzgesagt_characters.py` supplies role-based `Character`, legacy bird/posed-bird adapters and one installation function. Integration changes only the V5 driver and module-local references; historical scene files on disk remain intact. The driver scopes the legacy `render` import alias so it can also be imported from the preview script.

The delivered five-second classes preview covers scene seconds 6–11 at the original 24 fps. The new head initially intersected the instructor-video header; the classroom adapter reduces that instructor from .88 to .80 scale. Feet now meet the torso rather than floating below it. Outlines compensate for the classroom's 1280→1920 scale. The opening gradient sky is replaced by solid navy; character fills contain no gradients. Existing environmental props/UI retain their authored flat colors and narrative functions.

The supplied reference frame was inspected. Its birds include beaks, breast patches and merged head/body silhouettes; the explicit handoff instead requests separate circular heads, circular bodies and only dot eyes. This implementation follows that requested geometry. It is a candidate for review, with no claim of blind-comparison equivalence or creative acceptance.

Validation: `python3 -m unittest test_kurzgesagt_characters -v` checks all role geometries and renders a representative frame from each of the 13 beats. `python3 test_kurzgesagt_render.py --duration 5` creates the silent bounded preview and runs a full decode check. Full-film output and source story/audio timing are preserved.
