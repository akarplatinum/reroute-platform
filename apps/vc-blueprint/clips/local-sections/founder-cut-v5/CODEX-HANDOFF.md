# HANDOFF TO CODEX: Kurzgesagt Character Redesign

## Context

**Goal:** Redesign ReRoute founder video characters from scratch in authentic Kurzgesagt style
- Keep: Script, voiceover, narrative, plot
- Replace: Character design, illustration style, composition

**Key Insight:** Cannot style-transfer existing frames (garbage in, garbage out). Must redesign characters/scenes from first principles using Kurzgesagt's design language.

---

## Kurzgesagt Character Design System (Extracted)

### Core Principles

**Character Anatomy:**
- Geometric simplicity: circles and semi-circles only
- Large round bodies: 60-70% of total height
- Small circular heads: 1/3 of body size
- Minimal facial features: Two dots for eyes, no mouth/nose
- Simplified limbs: Curved shapes, no fingers/toes
- "Chubby" proportions

**Visual Treatment:**
- FLAT color fills (no gradients)
- Single solid color per body part
- Minimal cel-shading: one darker tone on shadow side only
- No highlights, reflections, or shadows
- Uniform dark outlines: #1a1a1a, 2-3px weight
- Muted/desaturated color palette

**Color Palette (Extracted from Reference):**
```python
KURZGESAGT_PALETTE = {
    'burnt_orange': '#d97e3a',
    'sage_green': '#7a9b7f',
    'dusty_purple': '#6b5b7f',
    'warm_taupe': '#a89a7f',
    'coral_red': '#d97a5a',
    'mustard_yellow': '#c9a83a',
    'navy_dark': '#2a3a4a',  # backgrounds
    'navy_mid': '#1a2842'    # depth
}
```

---

## Current Video Structure

**Location:** `/home/sean/reroute-vc-blueprint/clips/local-sections/founder-cut-v5/`

**Files:**
- `render.py` - Main render script (244 lines)
- `data/` - Contains current character/scene definitions
- `reroute-founder-v5.mp4` - Current output (needs complete redesign)

**Scenes in video:**
1. Opening (problem setup)
2. Boardroom (villain scene)
3. Helpful (solution intro)
4. Classes (education/training)
5. Queue (operations)
6. War (conflict/challenge)

---

## Task for Codex

### Phase 1: Analyze Current Character Definitions

**Goal:** Understand how characters are currently defined in the codebase

**Tasks:**
1. Read `render.py` and find character definition system
2. Identify where character shapes/proportions are defined
3. Document current character anatomy (bird characters?)
4. Map which characters appear in which scenes
5. Create `CHARACTER-AUDIT.md` with findings

**Deliverable:** Clear understanding of current implementation

---

### Phase 2: Design Kurzgesagt Character System

**Goal:** Create new character definition system matching Kurzgesagt principles

**Tasks:**
1. Create `kurzgesagt_characters.py` module with:
   - Character class using geometric primitives (circles, semi-circles)
   - Proper proportions (60-70% body, 1/3 head size)
   - Flat color system (no gradients)
   - Minimal features (two-dot eyes)
   - Muted palette integration

2. Character types needed (from script):
   - Founder/hero character
   - Corporate villain characters
   - Helper/mentor character
   - Student/learner characters
   - Worker characters

3. Design specs for each:
   - Body shape (circle dimensions)
   - Head shape (circle size)
   - Limb style (simplified curves)
   - Color assignment (from palette)
   - Facial features (minimal dots)

**Deliverable:** `kurzgesagt_characters.py` with character classes

---

### Phase 3: Integrate New Character System

**Goal:** Replace old character definitions with Kurzgesagt system

**Tasks:**
1. Modify `render.py` to use new character system
2. Update scene functions to use geometric characters
3. Remove any gradients/shading (flatten to solid colors)
4. Apply uniform outline style (2-3px, #1a1a1a)
5. Ensure backgrounds are flat navy (#2a3a4a)

**Deliverable:** Updated render pipeline using Kurzgesagt characters

---

### Phase 4: Test Render Single Scene

**Goal:** Verify new system works before full render

**Tasks:**
1. Create `test_kurzgesagt_render.py`
2. Render just the "classes" scene (5-10 seconds)
3. Output test video: `kurzgesagt-style-test.mp4`
4. Verify:
   - Characters are geometric/simple
   - Flat colors (no gradients)
   - Uniform outlines
   - Muted palette
   - Dark navy backgrounds

**Deliverable:** Test video for validation

---

## Design References

**Available Files:**
- `/home/sean/Kurzgesagt-animation-style-dark-navy-ba.mp4` - Reference video
- `/tmp/kurzgesagt_reference_frame.png` - Extracted reference frame
- `/tmp/your_original_frame.png` - Current style (to replace)

**Documentation:**
- `GAUNTLET-STYLE-RECREATION.md` - Full style analysis
- Vision analysis of reference frame (in conversation history)

---

## Quality Bar: Gauntlet Loop

**After test render, we will:**
1. Extract frame from test video
2. Compare blindly to real Kurzgesagt frame
3. Ask: "Which is from a real Kurzgesagt video?"
4. If distinguishable → iterate on design elements
5. Repeat until blind comparison passes

**Victory condition:** Cannot reliably distinguish test render from real Kurzgesagt

---

## Technical Constraints

**Must preserve:**
- Timing/pacing of scenes
- Audio/voiceover sync
- Scene transitions
- Narrative structure

**Can change:**
- Character shapes/proportions
- Color palette
- Shading/lighting approach
- Background design
- Overall visual style

---

## Working Directory

**Base:** `/home/sean/reroute-vc-blueprint/clips/local-sections/founder-cut-v5/`

**Expected new files:**
- `kurzgesagt_characters.py` - New character system
- `CHARACTER-AUDIT.md` - Analysis of current system
- `test_kurzgesagt_render.py` - Test script
- `kurzgesagt-style-test.mp4` - Test output

**Modified files:**
- `render.py` - Integration of new character system

---

## Codex Execution

```bash
cd /home/sean/reroute-vc-blueprint/clips/local-sections/founder-cut-v5
codex exec --sandbox workspace-write "
Phase 1: Analyze current character definitions in render.py and data/.
Create CHARACTER-AUDIT.md documenting current character system.

Phase 2: Create kurzgesagt_characters.py implementing Kurzgesagt design system:
- Geometric characters (circles, semi-circles)
- Proper proportions (60-70% body, 1/3 head)
- Flat colors from muted palette
- Minimal features (two dots for eyes)
- No gradients or shading

Phase 3: Integrate new character system into render.py.
Replace existing character definitions with Kurzgesagt-style characters.

Phase 4: Create test_kurzgesagt_render.py to render 'classes' scene.
Generate kurzgesagt-style-test.mp4 for validation.

Commit work with message: 'feat: Kurzgesagt character redesign system'
"
```

---

## Success Criteria

**Phase 1 Complete:**
- [ ] `CHARACTER-AUDIT.md` exists and documents current system

**Phase 2 Complete:**
- [ ] `kurzgesagt_characters.py` exists
- [ ] Character classes use geometric primitives
- [ ] Proper proportions implemented
- [ ] Muted color palette applied
- [ ] No gradients/shading

**Phase 3 Complete:**
- [ ] `render.py` uses new character system
- [ ] Old character code removed/replaced
- [ ] Flat color rendering verified
- [ ] Uniform outlines applied

**Phase 4 Complete:**
- [ ] Test video renders without errors
- [ ] Characters visible and geometric
- [ ] Visual inspection shows Kurzgesagt-like aesthetic
- [ ] Ready for gauntlet loop comparison

---

## Notes for Codex

**This is a REDESIGN, not a style transfer.**
- Don't try to transform existing frames
- Build new character system from Kurzgesagt principles
- Garbage in, garbage out - start fresh

**Key references:**
- Vision analysis in conversation identified exact design principles
- Reference video shows actual Kurzgesagt implementation
- Goal is blind comparison victory (can't tell ours from theirs)

**After your work:**
- Hermes will run gauntlet loop validation
- If gaps identified, will iterate with your help
- May need 2-3 rounds to nail the style

---

## Ready to Start?

Codex should begin with Phase 1 (character audit), then proceed through all phases, committing work at the end.

Expected time: 1-2 hours for full implementation.
