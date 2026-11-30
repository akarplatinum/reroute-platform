# Independent review — queue / waterfall v4

2026-11-16. Reviewed `sequence.py`, `rigging.py`, `build.py`, and the reused caption/audio helpers in `current-v3/assemble.py`. Rasterized six existing SVG boards to `critic-sheet.jpg` and a full-size glare board to `critic-glare.png`. No video render, provider call, source edit, or remote operation was performed.

## 1. The late sequence still contains about eight seconds of completely frozen picture

**Must fix against the user's static-hold feedback.** `frame_svg(15.4) == frame_svg(19.4)` and `frame_svg(20.0) == frame_svg(23.95)` are both true. These are exact SVG equality checks, not a motion-estimation guess. After the waterfall builds, all four birds and the chart freeze; after the retail price comparison appears, everything freezes again. `q` is computed for the retail transition but is unused, so that comparison hard-cuts rather than develops.

**Practical fix:** keep a short, intentional reading hold on the completed accounting, then move that comparison into an actual retail consequence. For example, carry the$26 offer into a phone beside the$35 shelf tag; a store operator looks between them, then looks toward the brand. Alternatively shorten this24s passage and redistribute only the saved time to an actual action. Do not solve it with arbitrary idle wing flapping. Preserve the useful brief stillness during the glare.

## 2. The waterfall is mathematically right, but the selected seller's cost story is ambiguous

**Must fix before investor presentation.** `CAST` gives Fake Outlet the$32 offer, and only that fourth row is updated to the falling$29/$26 price. Its wing also makes the reprice gesture. The following waterfall then applies a$20 inventory acquisition cost and shows a$4 loss. That visually assigns the assumed legitimate acquisition economics to the counterfeit seller. Stolen or counterfeit stock need not have that cost structure, and the table does not identify which transaction is now being followed.

**Practical fix:** assign the below-cost reprice and highlighted offer to the legitimate Quick Flip seller; explicitly label the waterfall “Quick Flip · illustrative purchased inventory.” Other sellers can remain present. Or clearly introduce it as a separate ordinary-reseller scenario, but a continuous seller identity is stronger. This is a semantic accounting issue, not an arithmetic failure.

**What is correct:**26−10=16settlement;16−20=−4contribution before overhead and taxes. Deductions float between the correct running totals; the seller-payout subtotal is not deducted twice. The final retail comparison does not retroactively change wholesale proceeds.

## 3. Give the single cash shower an explicit marketplace origin

**High-value clarity fix.** At local1.5s, bills fall from the product/offer area onto Quail Supply. The$25payout labels help, but there is no marketplace settlement source or money-flow arrow. The picture could be read as the product itself producing money. The later inventory deduction says “purchased upstream” without showing who received that acquisition payment; the brand/money connection remains largely a caption.

**Practical fix:** one small “Marketplace settlement” chip at the bill origin, connected to the selected seller by a single purposeful direction marker. Keep the payout amount$25and the existing one-shower limit. In the waterfall, use a brief upstream context label such as “$20 inventory acquired before this sale”; if the brand is named as recipient, distinguish direct wholesale acquisition from distributor/retail sourcing. Do not invent an extra brand payout at settlement time.

## Wings, glare and human rig

- Full-size glare board: the two left birds face right and the two right birds face left; identities, ski mask and fake-seller mark read. No box stands in for a character.
- `posed_bird` produces valid SVG for all four cast IDs at a gesture/glare sample. Both added wing paths are present once. The near-wing shoulder is attached; the far wing is mostly occluded by the body. That is acceptable depth, but it will not read as a distinct second-arm gesture from these boards.
- `s[:-8]` and exact-string/regex insertion are brittle construction points. They currently match the source, but an upstream SVG group change could move a wing outside the body transform. Prefer explicit named rig hooks on a later rig cleanup; this is not a reason to redraw the cast now.
- `rigging.elbow` preserves reachable two-link endpoints. At full reach/scan the wrist remains exactly the requested(79,−117); no forced clamping shifts the currently sampled hand contact. `install` clears the cached human raster poses after replacing the art function. This is a real rig correction, not a demonstrated motion-quality result; inspect actual remote hand-contact frames after rendering.

## Integration checks

- `build.py` duration arithmetic is164s: old0–59, new24s, old99–180. New founder start83, brand108, desktop115, retail135, network147, close153. Shifted script boundaries agree.
- Both old listing and old economics segments are removed from the assembled timeline; the new sequence is not layered on top of them.
- New captions replace the bottom86px and cover the condensed24s passage. Source-specific captions elsewhere are preserved/replaced consistently by the final pass.
- Frame-count assertion expects3936at24fps and final audio164s; decode and SHA verification exist in the remote build. These are planned checks, not results from this review.
- `captions()` overwrites the sequence's own caption lane, so the final merged narration text needs review for reading speed and cause/effect alignment in the actual remote candidate.
- No full-film sound, transition, loudness, render-completion or shipping verdict is made here. This is a source/board review; final viewing remains necessary.

## Patched20s version — follow-up

Reviewed the subsequent source patch without running any video render. The waterfall now explicitly identifies Quail Supply's next sale with illustrative unit costs. The original legitimate Quail makes the repricing gesture, so the counterfeit-cost ambiguity is resolved. The scene is20s, film160s; assembly offsets and expected3840video frames agree.12SVG samples spanning arrivals, glare, repricing, waterfall and final transition parse successfully.

The long late freezes were replaced with a short accounting reading hold, Quail reaction, and staged retail comparison. That is a meaningful timing correction in source; the remote render still needs visual/audio inspection.

**One new causal blocker in this patch:** Quail alone reaches$26and is explicitly shown pausing its offer, but the subsequent retail panel still treats$26as an online alternative. The other listed sellers remain$34/$33/$32. Keep Quail active while it reconsiders, or show a rival matching$26before Quail pauses. A reaction does not require withdrawing the offer.

The suggestion to explicitly label the cash shower's marketplace origin remains a clarity improvement, not a render/code blocker. No claim of final motion quality, decoded duration, sound sync, loudness or successful remote completion is made by this source-only follow-up.


### Source correction after review
The offer-pause label was removed. It now reads minus4 contribution / seller reconsiders price; the26-dollar offer remains in the retail comparison. An explicit marketplace-settlement sender chip precedes the one bill shower. These last source changes have not been reviewed as rendered video.
