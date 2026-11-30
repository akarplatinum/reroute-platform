# KURZGESAGT STYLE GAP ANALYSIS - Round 1 vs Real

## What We Got Wrong (Round 1)

### ❌ LIMB DESIGN
**Real Kurzgesagt:**
- Wings are **overlapping circles** (0.5-0.6x body width)
- **Chunky, bulbous** shapes
- Wings INTEGRATE into body (unified silhouette)
- **NO LEGS VISIBLE** - body goes straight to ground

**Our Round 1:**
- Semi-circular limbs that stick out
- Legs are visible as separate cylinders
- Limbs feel like "attachments" not "part of the body"
- Too thin, not chunky enough

### ❌ BODY CONSTRUCTION
**Real Kurzgesagt:**
- Main body = **65-70% of total character**
- Body is nearly perfect circle
- Head is 0.6-0.7x body diameter
- **Two-tone split** (front/back different colors)
- Only **4-5 shapes total** per character

**Our Round 1:**
- Body proportions roughly correct (66%)
- But limbs add too many extra shapes
- No two-tone body split
- More like 8+ shapes per character

### ❌ WING/ARM ATTACHMENT
**Real Kurzgesagt:**
- Wings are **overlapping circles positioned at 45° angles**
- Create unified, rounded silhouette
- Wings feel like "bulges" on the body

**Our Round 1:**
- Semi-circles that attach at body edge
- Feel like separate pieces
- Don't overlap or integrate

### ❌ NO LEGS!
**Real Kurzgesagt:**
- Characters have **NO VISIBLE LEGS**
- Body is continuous bulbous shape to ground
- Completely smooth bottom silhouette

**Our Round 1:**
- Visible leg cylinders
- Breaks the blob aesthetic
- Makes characters look like "stick figures with round bodies"

### ❌ EYES
**Real Kurzgesagt:**
- Large white circles with small black pupils
- Eyes are prominent feature
- Positioned high on head, close together

**Our Round 1:**
- Small dots (2.8px radius)
- Too minimal - eyes need to be larger
- Correct position but wrong scale

---

## EXACT FIX NEEDED

### Character Construction Formula

```python
# CORRECT Kurzgesagt character = 4-5 shapes:

1. Main body circle (largest, 65-70% of total)
   - Position: Center base
   - Diameter: 100% reference

2. Head circle (smaller)
   - Position: Top of body, overlapping
   - Diameter: 60-70% of body

3. Left wing (oval/ellipse)
   - Position: Overlapping body at -45° angle
   - Size: 50-60% body width, chunky
   - MUST overlap body, not attach at edge

4. Right wing (oval/ellipse)
   - Position: Overlapping body at +45° angle
   - Size: 50-60% body width, chunky
   - MUST overlap body, not attach at edge

5. Eyes (2 large white circles + 2 small pupils)
   - Position: High on head, close together
   - White circle: 20-25% of head diameter
   - Pupil: 20-30% of white circle

NO LEGS. NO VISIBLE LIMBS BELOW BODY. NO BEAK (for humans).
```

---

## Code Changes Needed in kurzgesagt_characters.py

### Current Problems:

```python
# Line 69: Legs as semi-circles (WRONG - should have NO legs)
for side in (-1, 1):
    s += semi(side*31, -28, 28, 90+side*step*15, body)

# Line 70-72: Arms as semi-circles (WRONG - should be overlapping ovals)
s += semi(-64, -112, 29, 180+q*55, body)
s += semi(64, -112, 29, -q*85, body)

# Line 78: Eyes too small (2.8px - WRONG, should be 20-25% of head)
s += f'<circle data-part="eye" cx="{ex+gaze}" cy="{eye_y}" r="2.8" fill="{OUTLINE}"/>'
```

### Required Fixes:

```python
# 1. REMOVE LEGS ENTIRELY
# Delete lines 68-69

# 2. REPLACE ARM SEMI-CIRCLES WITH OVERLAPPING OVALS
# Change to ellipse shapes at 45° angles that overlap body

def ellipse(cx, cy, rx, ry, rotation, fill):
    return (f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" '
            f'transform="rotate({rotation} {cx} {cy})" fill="{fill}" {stroke}/>')

# Left wing (overlapping body)
s += ellipse(-50, -101, 35, 22, -30, body)  # chunky oval, 45° angle

# Right wing (overlapping body)  
s += ellipse(50, -101, 35, 22, 30, body)    # chunky oval, 45° angle

# 3. MAKE EYES MUCH LARGER
# Eye white should be ~5-6px radius (20-25% of head diameter 24.75)
eye_white_radius = head_diameter * 0.22  # ~5.4px for 24.75 head
pupil_radius = eye_white_radius * 0.25   # ~1.4px

s += f'<circle cx="{ex+gaze}" cy="{eye_y}" r="{eye_white_radius}" fill="white" {stroke}/>'
s += f'<circle cx="{ex+gaze}" cy="{eye_y}" r="{pupil_radius}" fill="{OUTLINE}"/>'

# 4. ADD TWO-TONE BODY SPLIT (optional but authentic)
# Split body circle into two semi-circles with different colors
body_front, body_back = ROLES[self.role]  # already have two colors
# Draw back half first, then front half overlapping
s += f'<circle cx="0" cy="-101.25" r="74.25" fill="{body_back}" {stroke}/>'
s += f'<path d="M0 -175.5 A74.25 74.25 0 0 1 0 -27 Z" fill="{body_front}" {stroke}/>'
```

---

## The Core Problem

**Round 1 made "geometric stick figures"**
**Kurzgesagt uses "overlapping circles creating organic blobs"**

The difference:
- Stick figures = body + separate limbs
- Kurzgesagt = body + overlapping bulges that ARE limbs

---

## Next Steps

Give Codex this specific feedback:
1. Remove all leg rendering
2. Replace semi-circle arms with overlapping ellipses at ±45°
3. Increase eye size to 20-25% of head diameter
4. Optional: Add two-tone body split

Then re-render test and compare again.
