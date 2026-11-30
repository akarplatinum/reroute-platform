# Proposed story.json Updates

## Scene Timing Changes

```json
// Update these "end" values in story.json beats array:

O01: 14 (unchanged)
O02: 17 (+2s)  // was 29, now 31s cumulative
O03: 43 (+2s)  // was 41, now 43s cumulative  
O04: 64 (+3s)  // was 59, now 64s cumulative
O05: 77 (+3s)  // was 72, now 77s cumulative
O06: 101 (+4s) // was 92, now 101s cumulative
O07: 127 (+2s) // was 116, now 127s cumulative
O08: 163 (+6s) // was 146, now 163s cumulative
O09: 183 (0s)  // was 166, now 183s cumulative
O10: 193 (0s)  // was 176, now 193s cumulative (new total)
```

---

## O02 Animation Direction Update

**Current:**
```
"animation_direction": "Show NOW then a clearly labeled rewind; do not use modern percentages as historical data. The checklist develops in one unrolling action, ending in a laptop handoff with visible contact."
```

**Proposed:**
```
"animation_direction": "Show NOW then a clearly labeled rewind; do not use modern percentages as historical data. The checklist develops in one unrolling action and continues pooling on the floor. HOLD 2s on the absurd length before the quail appears. Quail peeks at checklist, does a head-tilt double-take, shrugs, then accepts with a window knock and laptop handoff."
```

**New sound field:**
```
"sound": "Click, falling paper with extended tail (continues 1s after visual stops), brief silence (comedy pause), two knocks and laptop contact."
```

---

## O04 Animation Direction Update

**Current:**
```
"animation_direction": "The guru overperforms while the student tries to follow. Use head turns, wing gestures, anticipation and a distinct click. One physical response at a time; the class joke is not a static thumbnail."
```

**Proposed:**
```
"animation_direction": "Guru overperforms: exaggerated pointing, brief luxury car/mansion smash-cut in background, back to tool demo. Student reaction sequence: skeptical squint → leans closer → eye widens (classic cartoon take) → furious clicking. Show 3-4 failed clicks on 'LOADING...' button before portal forms. One physical response at a time; earn each beat."
```

**New sound field:**
```
"sound": "Play cue, desk/keyboard sounds, ka-CHING on signup button, frustrated clicking sounds, portal whoosh with digital glitch layer. Guru speech remains optional future audio, not generated now."
```

---

## O06 Microtiming Updates

**Add to existing microtiming array:**

```json
{
  "start": 6.8,
  "end": 8.2,
  "action": "ENHANCED STANDOFF: Extreme close-up on eyes, Western style. Each bird's pupils shift to look at other's price tag. One eye twitch. Cut wide: simultaneous reprice."
},
{
  "start": 14.2,
  "end": 20.2,
  "action": "EXTENDED: Waterfall builds $26−$10=$16; $16−$20=−$4. Original quail's eyes follow the math, slight head shake at −$4, looks at other sellers with resignation, physical 'oof' recoil, then slumps."
},
{
  "start": 20.2,
  "end": 24.0,
  "action": "Same product: $35 shelf versus $26 online. Brand executive at shelf does slow head turn to camera (Office-style documentary break). Hold on executive's reaction."
}
```

**Update animation_direction to reference emotional arc:**
```
"animation_direction": "Emotional journey for original quail: 0–2.6s happy after first payout → 6.8–8.2s confusion/alarm → 10.2–14.2s determined to compete → 14.2–20.2s realization of loss → 20.2–24s defeated slump. Stagger rival arrivals; reciprocal glares with extreme close-up standoff. Track math: $35→$25 payout, then $26−$10 channel=$16; $16−$20 inventory=−$4. Original seller's eyes follow waterfall calculations. Keep $26 offer active during retail comparison."
```

---

## O07 Animation Direction Update

**Current:**
```
"animation_direction": "Reveal founder roles in narration order without dated milestones. Give the grandmother a brief pause at the inbox and a confident response to the order. Match the card position across the cut into a separate brand workflow."
```

**Proposed:**
```
"animation_direction": "Reveal founder roles in narration order without dated milestones. Grandmother moment: inbox shows hundreds of unread emails. She squints, clicks wrong folders, accidentally finds Amazon order in spam preview. Visible '!' reaction, clicks through 2-3 wrong windows to reach actual order. THEN: confident, competent order processing (the contrast is the point—tools are the friction, not the user). Match order card position across cut into separate brand workflow."
```

---

## O08 Animation Direction Major Rewrite

**Current:**
```
"animation_direction": "The robot types only while creating a visible note/object. UI tabs expose Tasks, Shipments, Documents and Records without losing the central assistant. Show proposed/approved/submitted states precisely; do not show warehouse receipt when only a shipment draft exists. Keep account ownership unmistakable."
```

**Proposed:**
```
"animation_direction": "Three magic moments:

ENTRANCE (0–3s): Brand operator types 'What needs restocking?' Cursor blinks. 'O08 is thinking...' appears. O08 materializes behind operator's shoulder. Small head bob acknowledges question.

ANALYSIS (3–8s): O08's eyes glow/pulse while reading data. Demand charts and inventory levels appear as floating translucent panels around its head. Rapid eye movement tracks scrolling numbers. Final blink: numbers coalesce into 'Recommendation: Restock 240 units.'

CREATION (8–15s): O08 physically drags recommendation into Shipments tab with wing gesture. As it types, shipping label elements assemble in 3D space (Iron Man HUD style). Each document (label, packing list, customs) appears as completed card with satisfying motion. KEY MOMENT: O08 looks at camera (0.5s fourth-wall break) with subtle 'nailed it' micro-expression.

HANDOFF (15–20s): Assembled work slides into 'Approve' queue. Brand operator reviews (quick scroll/nod), clicks Approve. Watch multiple UI states cascade from yellow 'Proposed' → green 'Approved' → blue 'Submitted' in synchronized sequence. O08 gives small satisfied nod, settles into alert idle.

PROOF (20–30s): After approval, O08's eyes glow briefly. New notification appears: 'Shipment BOL-2847 submitted to FBA' without human input. Operator glances, smiles, returns to other work (doesn't need to monitor).

UI tabs expose Tasks, Shipments, Documents, Records throughout. All screen text must be readable and accurate—no AI gibberish. Keep account ownership unmistakable with 'ACCOUNT OWNER: THE BRAND' persistent label. O08 moves silently (advanced/eerie smooth). Particle effects show data flowing to O08. O08's posture shifts: attentive → working → presenting → satisfied."
```

**New sound field:**
```
"sound": "Distinct 'ping' for each completed task. Layered keyboard sounds (fast but not frantic). One satisfying completion chord when operator approves. UI state changes have subtle whoosh. O08 movement is SILENT (makes it feel advanced). Carry workspace ambience into scene."
```

**Add visual_effects field:**
```
"visual_effects": {
  "priority": "critical",
  "budget_allocation": "$60-70",
  "elements": [
    "O08 eye glow/pulse during analysis",
    "Floating translucent data panels (demand, inventory)",
    "3D HUD assembly for documents (label, forms)",
    "Particle flow from data sources to O08",
    "UI state cascade animation (yellow→green→blue)",
    "Subtle ambient glow on completed tasks"
  ],
  "style": "Clean, Apple-product-reveal aesthetic. Not busy or chaotic. Keep focus on O08's personality and competence."
}
```

---

## O09 Sound Update

**Current:**
```
"sound": "Return the original checkout scan motif, then pick, label printer and door/handoff."
```

**Proposed:**
```
"sound": "Return the original checkout scan motif (callback to O01), then pick, label printer, door/handoff. During network pullback: subtle ambient tech hum, one clean 'connection made' confirmation tone as routing lines light up."
```

---

## New Fields to Add

### For comedy beats, add:
```json
"comedy_timing": {
  "O02": "2s hold on pooled checklist before quail appears",
  "O04": "3-beat reaction: squint → lean → eye-widen → click",
  "O05": "Slow-motion mask pull (0.8s), snap to normal speed",
  "O06": "Western standoff: close-up → eye twitch → wide cut simultaneous action"
}
```

### For emotional beats, add:
```json
"emotional_arc": {
  "O06": "Quail journey: pride → alarm → determination → realization → defeat",
  "O07": "Grandmother: struggle is with tools, not capability",
  "O08": "O08 confidence: attentive → working → presenting → satisfied"
}
```

### For investor memorability, add:
```json
"memorability_targets": {
  "comedy": ["ski mask bird", "endless checklist", "Amazon course chicken"],
  "pain": ["$4 loss on every sale", "racing to the bottom"],
  "demo": ["O08 the robotic pigeon", "that assistant that just handled everything"],
  "urgency": ["$3M for retail fulfillment network"]
}
```

---

## Implementation Notes

1. **Duration changes cascade:** Each scene's new `end` value = previous scene's `end` + its own duration
2. **Preserve handoffs:** Extended scenes must maintain clean transitions to next scene
3. **Budget allocation:** story.json should track which enhancements are approved for production
4. **Test renders:** O08's 3s entrance + 5s analysis = 8s test clip before committing to full 36s scene

---

## Validation Checklist

Before production mode:
- [ ] All `end` timestamps updated correctly
- [ ] O08 animation direction includes all three magic moments
- [ ] O06 microtiming extended to 24s with emotional beats
- [ ] Comedy pauses explicitly called out in animation_direction
- [ ] Sound design includes strategic silence/pauses
- [ ] Visual effects budget allocated to O08 priority
- [ ] Handoff continuity preserved across extended scenes

---

**Next:** Copy approved sections into story.json, regenerate index.html for review, then enter production mode.
