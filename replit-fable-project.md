# ReRoute VC Demo - Fable 5.2 Generation Project

**Scenes 001-004 with Clean Transitions**

---

## 🎯 PROJECT OVERVIEW

Generate the first 29 seconds of the ReRoute VC demo using Fable 5.2:
- **4 scenes** (S01-S04)
- **29 seconds total**
- **Kurzgesagt-inspired style**
- **Clean 1-second crossfade transitions**
- **Ready for S05 continuation**

---

## 📦 FILES TO CREATE ON REPLIT

### 1. Main Generator Script
**File:** `fable_generator.py`

```python
import requests
import json
import time
import os
from moviepy.editor import VideoFileClip, concatenate_videoclips, CompositeVideoClip

FABLE_API_KEY = os.environ.get('FABLE_API_KEY')
FABLE_API_URL = 'https://api.fable.app/v5.2/generate'

# Load scene definitions
with open('scenes-001-004.json', 'r') as f:
    project = json.load(f)

def generate_scene(scene_data):
    """Generate a single scene with Fable 5.2"""
    print(f"Generating {scene_data['id']}: {scene_data['title']}")
    
    response = requests.post(FABLE_API_URL,
        headers={'Authorization': f'Bearer {FABLE_API_KEY}'},
        json={
            'prompt': scene_data['fable_prompt'],
            'duration': int(scene_data['timing']['duration'].replace('s', '')),
            'style': 'professional',
            'resolution': '1920x1080',
            'format': 'mp4',
            'voice': 'professional-male',
            'music': 'corporate-uplifting',
        }
    )
    
    job_id = response.json()['job_id']
    print(f"  Job ID: {job_id}")
    
    # Poll for completion
    while True:
        status_response = requests.get(
            f'{FABLE_API_URL}/status/{job_id}',
            headers={'Authorization': f'Bearer {FABLE_API_KEY}'}
        )
        status = status_response.json()
        
        if status['status'] == 'completed':
            print(f"  ✓ Complete: {status['video_url']}")
            return status['video_url']
        elif status['status'] == 'failed':
            raise Exception(f"Generation failed: {status['error']}")
        
        print(f"  Progress: {status.get('progress', 0)}%")
        time.sleep(5)

def download_video(url, filename):
    """Download generated video"""
    response = requests.get(url)
    with open(filename, 'wb') as f:
        f.write(response.content)
    print(f"  Downloaded: {filename}")

def apply_transitions(video_files, transition_duration=1.0):
    """Apply crossfade transitions between scenes"""
    clips = [VideoFileClip(f) for f in video_files]
    
    # Create crossfade transitions
    result = []
    for i, clip in enumerate(clips):
        if i == 0:
            # First clip: no transition in
            result.append(clip)
        else:
            # Apply crossfade with previous clip
            prev_clip = result[-1]
            
            # Trim overlap
            prev_trimmed = prev_clip.subclip(0, prev_clip.duration - transition_duration)
            current_with_fade = clip.crossfadein(transition_duration)
            
            result[-1] = prev_trimmed
            result.append(current_with_fade)
    
    # Concatenate all clips
    final = concatenate_videoclips(result, method="compose")
    return final

def main():
    """Generate all scenes and stitch with transitions"""
    scenes = project['scenes']
    video_files = []
    
    # Generate each scene
    for scene in scenes:
        video_url = generate_scene(scene)
        filename = f"scene-{scene['id'].lower()}.mp4"
        download_video(video_url, filename)
        video_files.append(filename)
    
    print("\n✓ All scenes generated")
    print("Applying transitions...")
    
    # Apply transitions and export
    final_video = apply_transitions(video_files, transition_duration=1.0)
    output_filename = 'reroute-vc-demo-001-004-stitched-29s.mp4'
    final_video.write_videofile(output_filename, codec='libx264', audio_codec='aac')
    
    print(f"\n✓ Final video: {output_filename}")
    print(f"  Duration: {final_video.duration}s")
    print(f"  Scenes: {len(scenes)}")
    print(f"  Ready for S05 continuation!")

if __name__ == '__main__':
    main()
```

### 2. Scene Definitions
**File:** `scenes-001-004.json`
(Copy from `/home/sean/reroute-platform/fable-scenes-001-004.json`)

### 3. Requirements
**File:** `requirements.txt`

```
requests==2.31.0
moviepy==1.0.3
Pillow==10.1.0
```

### 4. Replit Configuration
**File:** `.replit`

```toml
run = "python fable_generator.py"
language = "python3"

[nix]
channel = "stable-23_05"

[deployment]
run = ["python", "fable_generator.py"]
```

### 5. Environment Variables (Replit Secrets)
```
FABLE_API_KEY=your_fable_api_key_here
```

---

## 🎬 SCENE BREAKDOWN

### Scene 01: ReRoute Above the Clouds (0-6s)
- **Visual:** Logo in clouds, red route descending
- **Transition out:** Red route reaches street → S02

### Scene 02: Outside the Retail Store (6-13s)
- **Visual:** Store exterior, delivery truck, shoppers
- **Transition in:** From descending route
- **Transition out:** Camera pushes through door → S03

### Scene 03: Inside: Shoppers and Checkout (13-21s)
- **Visual:** Store interior, checkout, scanner flash
- **Transition in:** Through store entrance
- **Transition out:** Scanner flash → projector light → S04

### Scene 04: The Confused Brand Boardroom (21-29s)
- **Visual:** Executives confused about online sales
- **Transition in:** From scanner flash (becomes projector)
- **Transition out:** Projector warms up → ready for S05 marketplace slide

---

## 🔄 TRANSITION SYSTEM

**Method:** 1-second crossfade overlaps

**How it works:**
1. Last 1s of Scene N fades out
2. First 1s of Scene N+1 fades in
3. Overlapping period creates smooth blend
4. No jarring cuts

**Transitions:**
- `S01→S02`: Red route → storefront materializes
- `S02→S03`: Door push → interior reveals
- `S03→S04`: Scanner flash → projector light
- `S04→S05`: Projector click → marketplace slide (ready for S05)

---

## ✅ READY FOR S05

**Scene 04 ends with:**
- Projector warming up
- Light intensifying on wall
- Ready for marketplace slide

**Scene 05 will open with:**
- Amazon/Walmart/eBay projected on screen
- Visual continuity maintained
- Clean transition from S04 projector

---

## 🚀 DEPLOYMENT TO REPLIT

### Step 1: Create Repl
1. Go to Replit.com
2. Create new Python Repl: "reroute-fable-generator"
3. Upload all files

### Step 2: Add Secrets
1. Click "Secrets" (lock icon)
2. Add: `FABLE_API_KEY` = [your Fable API key]

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Run Generation
```bash
python fable_generator.py
```

### Step 5: Download Results
- Individual scenes: `scene-s01.mp4`, `scene-s02.mp4`, etc.
- Stitched video: `reroute-vc-demo-001-004-stitched-29s.mp4`

---

## 📊 COST ESTIMATE

**Fable 5.2 pricing (estimated):**
- S01 (6s): ~$0.60
- S02 (7s): ~$0.70
- S03 (8s): ~$0.80
- S04 (8s): ~$0.80

**Total: ~$2.90** for all 4 scenes

---

## 🎨 STYLE REFERENCE

**Color Palette:**
- Primary: `#000000` (black)
- Secondary: `#FAF7EF` (off-white)
- Accent: `#DF3E34` (signal red)

**Animation Style:**
- Kurzgesagt-inspired
- Educational comic storyboard
- Strong ink contours
- Expressive characters
- Clean, professional

**Original Reference:**
- File: `Kurzgesagt-animation-style-dark-navy-ba.mp4`
- SHA-256: `55adea3ae06befac7ed142713157e8920622712e1b47b2e39ec7fd3e8e40e27d`

---

## ✅ DELIVERABLES

After running on Replit:

1. ✅ **Individual scene videos** (4 files)
   - `scene-s01.mp4` (6s)
   - `scene-s02.mp4` (7s)
   - `scene-s03.mp4` (8s)
   - `scene-s04.mp4` (8s)

2. ✅ **Stitched sequence with transitions**
   - `reroute-vc-demo-001-004-stitched-29s.mp4` (29s total)

3. ✅ **Ready for S05 continuation**
   - Clean transition frame at 28-29s
   - Projector setup for marketplace slide

4. ✅ **Project files for iteration**
   - `scenes-001-004.json` (editable scene definitions)
   - `fable_generator.py` (reusable script)

---

## 🔄 NEXT STEPS

After S01-S04 complete:

1. **Review output** - Check transitions and style
2. **Add Scene 05** - Amazon/Walmart/eBay projection
3. **Continue sequence** - Scenes 06-10
4. **Full 3-minute video** - All scenes stitched

---

**Ready to send to Replit!** 🎬🚀
