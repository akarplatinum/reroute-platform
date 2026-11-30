# Founder cut v5 — independent authored-draft review

Evidence: revised `render.py`, `story.json`, dependency source, and the 13-scene `contact.jpg` supplied after remote preflight. This is a settled-frame/code review; the encoded film, transition strips, full-resolution text crops and audio were not available to this reviewer. No final-art or motion-verification claim is made.

Verdict: **fix captions, then continue draft verification**.

## Must fix

1. **50–58s, 124–130s, 135–140s, 177–180s — captions lose the sentence.** `frame()` wraps at 105 characters, then gives every resulting line equal time. The contact sheet visibly shows isolated “people’s products.”, “sellers.”, “sales.” and “directly.” while their preceding clauses have disappeared. There is no voiceover to retain the meaning. Display each complete caption in one or two lines throughout the scene, or split it into balanced, self-contained timed phrases. Two lines fit in the existing 86px footer with appropriate line spacing.

## Improvements to consider

2. **174–180s — closing has five reading demands in six seconds.** Logo/tagline, two-brand proof, 30-brand target, raise and CTA compete with the narrative caption. Keep the two-brand proof, target and raise; reduce or omit the repeated tagline/CTA, or provide a longer settled reading hold if the edit allows it.
3. **130–140s — founder realization is brief.** The reused founder sequence changes to the brand realization only after its input exceeds 20; the current `11 + .95*t` mapping reaches that during the final half-second. If that realization is essential before the product cut, bring it forward or carry its meaning into the first product frame.

## Findings to preserve

- Sean’s black afro and Benjamin’s brown afro are distinguishable in the supplied sheet.
- Invidica financing, named funds and sales routed are attributed to historical Invidica results, with no ReRoute-revenue substitution.
- The close labels the $5M raise and next 30/18-month target; retail is labeled future vision and product UI is labeled simulated.
- The supplied settled frames show coherent native vector artwork and no obvious large composition overflow at contact-sheet resolution.
- The revised source fixes the product timeline offset, rewind snapback, repeated shelf comparison, signup cursor position, offer-price continuity and visible hair-specification label identified during static review.
- No provider generation, training or voiceover call appears in the render path.

## Verification still required

Review actual encoded frames around scene boundaries, full-resolution founder/closing copy, and sound timing before delivery. A settled-frame sheet cannot establish continuity or sound quality.

## Repair review — resolved and outstanding

Reviewed `repair.py`, the revised grandmother mapping and revised beat times without starting any render jobs. **No remaining source-level blocker identified.**

- **Resolved:** the repair replaces the entire footer with each complete caption, displayed together across at most two lines. A text-only check confirms all 13 captions fit within two 108-character lines. The 25px type and 7px line spacing fit the 86px footer.
- **Resolved:** the grandmother realization now receives approximately four seconds, beginning at local scene time 6s.
- **Resolved:** the closing receives eight seconds (172–180s). The helpful-reseller/chart scene gives up two seconds; all 13 beats remain contiguous and total exactly 180s.
- **Outstanding:** inspect the final repaired encode and its verification receipt. The coordinator reported that the first encode passed 1920×1080, 24fps, 4,320 frames and full decode; that is not yet evidence of the repaired file. Full motion, caption appearance and audio acceptance remain Sean’s authored-draft preview.
