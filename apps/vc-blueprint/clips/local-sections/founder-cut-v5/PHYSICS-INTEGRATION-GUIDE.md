# Physics Integration Guide for render.py
## Step-by-step: Adding Higgsfield-quality motion to your existing pipeline

---

## Quick Start: 3 Changes to Make Physics Work

### 1. Copy Physics Module
```bash
# On reroute-gpu (already done)
ls ~/physics-animation-pipeline/character_physics.py

# Copy to your render location
cp ~/physics-animation-pipeline/character_physics.py \
   ~/reroute-v3-render/clips/local-sections/founder-cut-v5/
```

### 2. Import in render.py
```python
# At top of render.py, after other imports
from character_physics import CharacterPhysics, PhysicsState, smooth_keyframes

# Initialize physics engine
physics = CharacterPhysics(gravity=980, damping=0.98)
```

### 3. Replace Linear Motion with Physics

**Before (Linear - what you have now):**
```python
def classes(t):
    # Instructor walks across linearly
    x = 300 + t * 600  # Linear interpolation
    y = 700
    drawbird(im, instructor_index, x, y, 1.0)
```

**After (Physics - Kurzgesagt quality):**
```python
def classes(t):
    # Define keyframes
    keyframes = [
        (0.0, (300, 700), (0, 0)),      # Start: left side, stationary
        (3.0, (900, 700), (200, 0)),    # End: center, moving right
    ]
    
    # Generate all physics frames once
    if not hasattr(classes, '_physics_cache'):
        classes._physics_cache = smooth_keyframes(keyframes, fps=24)
    
    # Get current frame
    frame_idx = int(t * 24)
    if frame_idx >= len(classes._physics_cache):
        frame_idx = len(classes._physics_cache) - 1
    
    state = classes._physics_cache[frame_idx]
    
    # Get physics-based squash/stretch
    sx, sy = physics.squash_stretch(state)
    
    # Draw with enhanced motion
    x, y = state.position
    drawbird(im, instructor_index, x, y, scale=1.0*sx)
```

---

## Scene-by-Scene Integration

### Scene 1: Opening (clouds → exterior → interior → boardroom)

**Current:** Static zoom, no character motion
**Enhancement:** Add camera drift (subtle secondary motion)

```python
def opening(t):
    if t < 2.2:
        # Add slight drift to zoom
        drift_x = np.sin(t * 2) * 5  # Small horizontal wobble
        drift_y = np.cos(t * 1.5) * 3  # Small vertical wobble
        im = zoom(O.clouds(t), E(t/2.2), center=(960 + drift_x, 540 + drift_y), amount=.18)
        return im
    # ... rest unchanged
```

---

### Scene 4: Classes (instructor + students)

**Current:** Characters pop in suddenly
**Enhancement:** Physics-based entrance with squash/stretch

```python
def classes(t):
    s = C.frame_svg(min(23.8, 10 + t * .87)).replace('LEARN TO SELL ONLINE!', 'HOW TO SELL ON AMAZON')
    im = generated_svg(s)
    
    # Physics-based cursor entrance
    if t > 13:
        # Define cursor physics
        cursor_keyframes = [
            (13.0, (850, 800), (0, -800)),  # Off-screen bottom, moving up fast
            (13.3, (850, 625), (0, 0)),     # Land at target position
        ]
        
        cursor_states = smooth_keyframes(cursor_keyframes, fps=24)
        frame_idx = min(int((t - 13) * 24), len(cursor_states) - 1)
        
        if frame_idx >= 0 and frame_idx < len(cursor_states):
            state = cursor_states[frame_idx]
            x, y = state.position
            
            # Squash on landing
            sx, sy = physics.squash_stretch(state)
            
            d = ImageDraw.Draw(im)
            # Draw cursor with squash/stretch
            w, h = 34, 20
            d.polygon([
                (x, y),
                (x + 8*sx, y + 34*sy),
                (x + 18*sx, y + 22*sy),
                (x + 34*sx, y + 20*sy)
            ], fill=PAPER)
    
    return im
```

---

### Scene 5: Queue (marketplace characters entering)

**Current:** Characters fade in
**Enhancement:** Bounce entrance with physics

```python
def queue(t):
    im = generated_svg(Q.frame_svg(t/20*9.2))
    
    # Add bouncing character entrances
    # Example: Bird enters from top
    if 2.0 < t < 4.0:
        entrance_keyframes = [
            (2.0, (400, -100), (0, 400)),   # Above screen, falling
            (3.5, (400, 600), (0, 0)),      # Landed
        ]
        
        states = smooth_keyframes(entrance_keyframes, fps=24)
        frame_idx = int((t - 2.0) * 24)
        
        if 0 <= frame_idx < len(states):
            state = states[frame_idx]
            
            # Bounce on ground
            state = physics.bounce(state, ground_y=600, restitution=0.5)
            
            x, y = state.position
            sx, sy = physics.squash_stretch(state)
            
            # Draw with physics
            drawbird(im, 0, x, y, scale=0.8*sx, face=1)
    
    return im
```

---

### Scene 10: Product (Muse-like interface)

**Current:** Static task list
**Enhancement:** Tasks drop in with physics

```python
def product(t):
    im = A.product(10 + t/22 * 19.9)
    d = ImageDraw.Draw(im)
    
    # ... existing header code ...
    
    # Physics-based task reveal
    tasks = ['Forecast demand', 'Plan shipment', 'Generate labels']
    task_y_positions = [400, 500, 600]
    
    for i, (task, y_target) in enumerate(zip(tasks, task_y_positions)):
        task_start_time = 5.0 + i * 0.5  # Stagger entrances
        
        if t > task_start_time:
            keyframes = [
                (task_start_time, (300, -50), (0, 600)),  # Above screen, dropping
                (task_start_time + 0.8, (300, y_target), (0, 0)),  # Land
            ]
            
            states = smooth_keyframes(keyframes, fps=24)
            frame_idx = int((t - task_start_time) * 24)
            
            if 0 <= frame_idx < len(states):
                state = states[frame_idx]
                state = physics.bounce(state, ground_y=y_target, restitution=0.3)
                
                x, y = state.position
                sx, sy = physics.squash_stretch(state)
                
                # Draw task with squash
                d.text((x, y), task, fill=PAPER, anchor='lm')
    
    return im
```

---

### Scene 11: Future (person walking with package)

**Current:** Linear walk cycle
**Enhancement:** Natural walking physics with bob

```python
def future(t):
    if t < 9:
        return V.retail(t/9*11.9)
    
    im = Image.new('RGB', (W, H), NAVY)
    d = ImageDraw.Draw(im)
    
    # ... house and ground drawing ...
    
    # Physics-based walk with vertical bob
    walk_keyframes = [
        (9.0, (420, 821), (200, 0)),    # Start
        (12.0, (1070, 821), (200, 0)),  # End
    ]
    
    walk_states = smooth_keyframes(walk_keyframes, fps=24)
    frame_idx = int((t - 9) * 24)
    
    if 0 <= frame_idx < len(walk_states):
        state = walk_states[frame_idx]
        x_base, y_base = state.position
        
        # Add walking bob (up/down motion)
        walk_cycle = frame_idx % 12  # 12 frames per step at 24fps = 0.5s per step
        bob_amount = abs(6 - walk_cycle) * 3  # Bob up and down
        y = y_base - bob_amount
        
        O.draw_person(im, t, x_base, y, 1.1, 2, 'walk', look=1)
        
        # Package bobs slightly less (held steady)
        package_y = y_base - bob_amount * 0.5
        d.rounded_rectangle((x_base+25, package_y-68, x_base+77, package_y), 
                           7, fill='#c0a174')
    
    return im
```

---

## Physics Parameters Reference

### CharacterPhysics Init
```python
physics = CharacterPhysics(
    gravity=980,      # pixels/s² (Earth gravity scaled to 1080p)
    damping=0.98      # Velocity retention (0.98 = 2% loss per frame)
)
```

### Common Keyframe Patterns

**Drop and bounce:**
```python
keyframes = [
    (0.0, (x, 100), (0, 0)),      # Start at top, no velocity
    (2.0, (x, 800), (0, 1200)),   # End on ground (physics adds bounce)
]
```

**Horizontal slide with ease:**
```python
keyframes = [
    (0.0, (300, y), (0, 0)),      # Start left, stationary
    (1.0, (600, y), (400, 0)),    # Middle, accelerating
    (2.0, (1200, y), (0, 0)),     # End right, decelerated
]
```

**Arc motion (thrown object):**
```python
keyframes = [
    (0.0, (300, 600), (600, -400)),  # Launch up and right
    (2.0, (1200, 800), (200, 400)),  # Land down-right
]
```

### Squash/Stretch Guidelines

```python
sx, sy = physics.squash_stretch(state)

# Results based on velocity:
# Still (< 10 px/frame):     sx=1.0, sy=1.0 (no deformation)
# Slow (100 px/frame):       sx=1.06, sy=0.97 (6% stretch)
# Fast (500+ px/frame):      sx=1.30, sy=0.85 (30% stretch, 15% squash)
```

**Direction matters:**
- Horizontal motion: stretch horizontally `(sx > 1.0, sy < 1.0)`
- Vertical motion: stretch vertically `(sx < 1.0, sy > 1.0)`
- Fast changes: more deformation

---

## Testing Your Integration

### 1. Test one scene
```bash
# Edit render.py, add physics to just 'classes' scene
# Render just that scene
cd ~/reroute-v3-render/clips/local-sections/founder-cut-v5
python3 render.py --stills  # Check stills first
```

### 2. Render test segment
```python
# Add to render.py
if __name__ == '__main__':
    if '--test-physics' in sys.argv:
        # Render just scene 3 (classes) with physics
        b = BEATS[3]
        dur = b['end'] - b['start']
        render_scene(3)
        print(f"Test scene rendered: 03.mp4")
```

### 3. Compare before/after
```bash
# Before physics
ffplay reroute-founder-v5.mp4 -ss 45 -t 15

# After physics  
ffplay 03.mp4
```

---

## Checklist: Adding Physics to Your Video

- [ ] Copy character_physics.py to render directory
- [ ] Import physics module in render.py
- [ ] Add physics to scene 4 (classes) as proof-of-concept
- [ ] Test render scene 4 only
- [ ] Compare motion quality
- [ ] Add physics to scene 5 (queue)
- [ ] Add physics to scene 11 (future)
- [ ] Full 180s render with all physics
- [ ] Compare file size (should be similar to V5)
- [ ] Upload enhanced version

---

## Expected Results

### File Size
- **Before physics:** 5.3 MB @ 218 kbps
- **After physics:** 5-8 MB @ 200-300 kbps
- Physics adds motion detail → slightly higher compression complexity
- Still far below your 8 Mbps target (that was overkill)

### Visual Quality
- **Motion:** Linear → Natural arcs
- **Timing:** Robotic → Professional easing
- **Impact:** Flat → Squash/stretch on impacts
- **Overall:** Amateur → Kurzgesagt-level

### Render Time
- **Before:** ~15 min for 180s
- **After:** ~16 min for 180s
- Physics calculation is negligible (< 1ms per frame)
- Encoding time dominates

---

## Remote Workflow

All rendering happens on reroute-gpu:

```bash
# 1. Edit render.py locally
vim /home/sean/reroute-vc-blueprint/.../render.py

# 2. Sync to remote
rsync -av /home/sean/reroute-vc-blueprint/ reroute-gpu:~/reroute-v3-render/

# 3. Render remotely
ssh reroute-gpu "cd ~/reroute-v3-render/clips/.../founder-cut-v5 && python3 render.py"

# 4. Download result
scp reroute-gpu:~/reroute-v3-render/.../reroute-founder-v6-physics.mp4 .
```

---

## Next: Building Your Vertical Platform

Once physics works, you can build the full Higgsfield-style pipeline:

1. **Motion Library** - Reusable keyframe patterns (walk, jump, land, etc.)
2. **Timeline UI** - Browser-based keyframe editor
3. **Preview System** - Real-time physics preview
4. **Batch Rendering** - Render multiple variants
5. **A/B Testing** - Compare physics parameters

**Result:** Your own vertically-integrated animation platform with zero API costs.
