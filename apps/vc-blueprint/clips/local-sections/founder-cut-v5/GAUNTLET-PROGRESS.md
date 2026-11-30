# Gauntlet Loop Progress - Kurzgesagt Quality Match

**Goal:** Make reroute-founder-v5.mp4 win blind comparison against Kurzgesagt reference

**Bar:** Kurzgesagt-animation-style-dark-navy-ba.mp4

---

## Round 1: Initial Comparison ✅

**Extracted:** Frame 60 from both videos

**Blind Comparison Results:**

| Metric | Your Video | Kurzgesagt | Gap | Status |
|--------|-----------|------------|-----|--------|
| **Sharpness** | 437.8 | 779.1 | **-341.3** 🔴 | **BIGGEST GAP** |
| Saturation | 98.2 | 82.5 | +15.7 🟡 | Oversaturated |
| Brightness | 99.7 | 114.2 | -14.5 🟡 | Too dark |

**Critic Verdict:** Frame B (Kurzgesagt) wins. Your video needs 3 improvements.

**Biggest Gap:** SHARPNESS - Edges lack vector-clean quality

---

## Round 2: Fix Sharpness ⏳ RUNNING

**Builder Task:** Apply aggressive sharpening to reach target 779.1

**Action:**
- Apply `apply_kurzgesagt_sharpness(img, strength=1.5)`
- Apply `apply_clean_edges()` for vector quality
- Target: 779.1 sharpness (currently 437.8)

**Expected Improvement:** +341 points

**Status:** Processing on reroute-gpu...

---

## Quality Dimensions Remaining

1. ⏳ **Sharpness** - Fixing now (Round 2)
2. ⏹️ **Saturation** - Need to REDUCE by 15.7 points (currently oversaturated)
3. ⏹️ **Brightness** - Need to INCREASE by 14.5 points
4. ⏹️ **Motion** - Not tested yet (requires full video analysis)
5. ⏹️ **Contrast** - Not tested yet

---

## Loop Strategy

**Per dimension:**
1. Builder applies fix
2. Critic compares blind
3. If yours wins → next dimension
4. If Kurzgesagt wins → adjust parameters, loop

**Exit condition:** Your frame wins blind comparison on ALL dimensions

---

## Files

- Original frame: `/tmp/gauntlet-frames/yours_frame60.png`
- Reference frame: `/tmp/gauntlet-frames/kurzgesagt_frame60.png`
- Round 2 output: `/tmp/gauntlet-frames/yours_frame60_round2.png` (generating...)
- State: `/tmp/gauntlet_state.json`

---

**Next:** Wait for Round 2 builder to complete, then re-compare

