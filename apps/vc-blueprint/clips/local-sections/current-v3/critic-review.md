# Independent motion review — v3 scene draft

Reviewed 2026-11-16. Scope: newly drawn scenes, not the assembled film or final sound mix. I regenerated eight frames using `scenes.py` at independently chosen times; evidence is `critic-sheet.jpg` and `critic-*.png`. No source was modified. The present result remains a local animation draft, not demonstrated parity with Higgsfield or a finished studio explainer.

## 1. Physical fulfillment: repair contact and occlusion

**Highest priority.** Retail local8.9s (planned film159.9s), `critic-label.png`: the shipping label covers the middle of the forearm while the upper arm remains visible to its right. The hand/product contact works earlier, but the label frame reads as a severed/disconnected arm. At local10.8s (161.8s), `critic-handoff.png`, the bag is ahead of the courier rather than attached to a hand. Background opening shoppers also remain, obscuring who is fulfilling this order.

**Fix:** After a successful scan, visibly withdraw the arm and bottle before printing. Then let the printer feed the label unobstructed. In the handoff, derive bag position from the worker’s hand until the transfer instant, then from the courier’s hand. Use the familiar facade without its unrelated passers-by. A held transfer pose is better than a bag drifting between people.

## 2. Price war: synchronize the moving graph and numeric state

**Priority.** Pricewar local3.3s (planned film75.3s), `critic-loss-cross.png`: the graph is moving from$32 toward$29 while the offer panel still reports$32 and+$2. The formulas in source confirm that the panel advances only after interpolation reaches1. This inconsistency lasts roughly half a second at each reprice; it weakens the negative-contribution reveal.

**Fix:** Derive displayed price and contribution from the same interpolated value as the graph endpoint, or make each reprice a discrete step with a matched number switch. Keep the fixed$35MSRP and$30assumed contribution break-even. The end-state arithmetic is correct:26−20−10=−4. Keep the illustration caveat; do not portray the tactic as measured behavior across all resellers.

## 3. Grandmother: stage the email struggle as a tiny action

**Priority for storytelling.** Founder local12 and18s (planned111 and117s), `critic-grandma.png` and `critic-grandma-order.png`: the glasses and lavender cardigan read, and the open eyes avoid the earlier literal-blindness confusion. But the bird, envelope and “Where did it go?” remain essentially a static panel; the order banner is the only consequence. It explains the anecdote in text rather than playing it.

**Fix:** A short cursor/wing approach to the email icon, an unsuccessful click, a held puzzled look, then a clearly interrupting order notification. Let the eyes turn to the order, then cut to the brand outside the capability. Preserve the founder-provided line and warmth; do not add an invented sales amount, mocking age gag, extra payout, or visual-impairment trope.

## What to keep

- Graph separates fixed MSRP, offer price and assumed unit contribution.
- Invidica share diagram avoids invented historical percentages.
- Grandma glasses/cardigan distinguish the character without making her a separate art style.
- Same product and same store connect marketplace work to the future retail fulfillment role.
- Future vision is clearly labeled.

## Limits

No final-film score or shipping verdict: I have not inspected the assembled180s render, transitions, captions, frame count, or measured/listened to the final effects mix. The three issues above are directly visible in independently regenerated scene frames and source timing.
