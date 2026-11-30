# Gauntlet Loop: Achieve Kurzgesagt Video Quality

## Goal
Make reroute-founder-v5.mp4 match the production quality of Kurzgesagt animations.

## The Bar
**Kurzgesagt-animation-style-dark-navy-ba.mp4** (5 seconds, 1280×720, your reference video)

This is the real thing. The critic will extract frames from both videos, put them side by side blind with labels stripped, and pick which one looks more professional.

## Quality Dimensions to Compare

Break this into pieces that can be judged independently:

1. **Color Quality** - Saturation, palette, vibrancy
2. **Edge Sharpness** - Vector-clean look vs soft/blurry
3. **Motion Quality** - Physics-based easing vs linear/robotic
4. **Contrast & Depth** - Cinematic feel vs flat
5. **Overall Polish** - Professional finish vs amateur

## The Gauntlet Prompt

```
Build an enhanced version of reroute-founder-v5.mp4 that matches Kurzgesagt production quality.

The bar is Kurzgesagt-animation-style-dark-navy-ba.mp4. Extract frames from both videos, compare them side by side blind with labels stripped, and say which looks more professional.

You already have the tools:
- Physics engine at ~/physics-animation-pipeline/character_physics.py (natural motion)
- Technique module at /tmp/kurzgesagt_techniques.py (color, sharpness, contrast)
- Source render at /home/sean/reroute-vc-blueprint/clips/local-sections/founder-cut-v5/

Break this into the smallest pieces that can be judged independently: color saturation, edge sharpness, motion easing, contrast levels, and overall polish. For each piece, run a builder that applies one technique adjustment, then run a separate critic with fresh context. The critic extracts matching frames from both videos, strips labels, compares blind, says which is better, and names the single biggest remaining gap.

The critic should be harsh. If ours does not win the comparison, adjust parameters and loop.

Keep looping on each dimension until the critic picks ours blind. Do not stop before that.

Show progress with before/after frame comparisons as work evolves.
```

---

## How This Works

### Round 1: Color Saturation
**Builder:** Apply color grading with strength=0.7
**Critic:** Extract frame 60 from both videos, compare blind
**Result:** "Kurzgesagt frame is more vibrant. Gap: Your saturation at 70 vs their 84"
**Loop:** Increase strength to 0.9, re-render

### Round 2: Sharpness
**Builder:** Apply sharpening with strength=0.8
**Critic:** Compare edge quality on character sprites
**Result:** "Kurzgesagt has cleaner vector edges. Gap: Your sharpness 550 vs their 692"
**Loop:** Increase sharpness to target 692

### Round 3: Motion
**Builder:** Integrate physics engine for Scene 4
**Critic:** Compare motion between frames 45-60
**Result:** "Kurzgesagt has natural easing. Gap: You're still linear in this scene"
**Loop:** Add physics to that scene

... Continue until all dimensions win blind comparison

---

## Why This is Better Than LoRA

**LoRA approach:**
- Download 20 videos (blocked by YouTube)
- Train for 48 hours
- $50-60 cost
- Black box transformation
- Non-deterministic

**Gauntlet approach:**
- Use 1 reference video (already have it)
- Iterative comparison in minutes
- $0 cost
- Transparent parameter tuning
- Deterministic & controllable

---

## Output

**Final deliverable:**
- `reroute-founder-v6-gauntlet.mp4` that wins blind comparison against Kurzgesagt reference
- Documented parameter values that won each dimension
- Reusable configuration for future videos

---

## Ready to Run

The gauntlet prompt is above. Would you like me to:

1. **Run it now** - Start the builder/critic loop
2. **Quick test first** - Run one round on a single scene
3. **Manual approach** - Give you the parameters to adjust yourself

Which do you want?
