# ReRoute VC Demo - Complete Fal.ai Scene Generation Brief

**All 10 scenes for 90-second video**

---

## BIRD CHARACTER DESCRIPTIONS

Based on the original storyboard:

**CH01 - Helpful Quail (The Original Reseller)**
- Friendly rounded gray quail
- Black work apron
- Helpful, capable expression
- Presents as practical business partner
- NOT a villain - this is the legitimate early reseller

**CH02 - Derpy Guru Chickens**
- White chickens with red combs
- Oversized glasses or headset
- Confidently mismatched eyes (comic, not evil)
- Sells courses and playbooks
- Enthusiastic but slightly clueless
- Satirical character, not criminal

**CH03A - Masked Theft Bird**
- Dark silhouette bird with mask
- Distinct from helpful reseller
- Sneaky posture
- Steals genuine inventory

**CH03B - Counterfeit Bird**
- Angular, different shape from theft bird
- Operates fake-goods stamping bench
- Creates visibly off-model packages
- Distinct from both reseller and theft bird

**CH06 - Human Brand Team**
- Expressive human executives
- Readable facial expressions
- Shift from confident → puzzled → understanding
- Capable but confused about online marketplace

---

## FAL.AI GENERATION SETTINGS

**Model:** bytedance/seedance-2.0/text-to-video
**Endpoint:** https://queue.fal.run/bytedance/seedance-2.0/text-to-video
**Auth:** Header `Authorization: Key $FAL_KEY`
**Method:** POST, then poll until COMPLETED

**Request body template:**
```json
{
  "prompt": "<STYLE BLOCK> + <SCENE PROMPT>",
  "duration": "6",
  "aspect_ratio": "16:9",
  "resolution": "720p",
  "generate_audio": false,
  "return_last_frame": true
}
```

**Cost estimate (720p):**
- ~$0.30/second
- Full 10 scenes = ~$27 for one take
- 3 takes each = ~$81 total

---

## STYLE BLOCK (prepend to ALL scenes)

Educational comic storyboard sketch, hand-drawn animation. Strong black ink contours with visible brush and pen texture, loose cross-hatching for shadow. Strict three-color palette: black, off-white paper, and signal red used only as an accent. Expressive cartoon bird characters alongside expressive human characters, with clear readable faces and exaggerated body language. Restrained cyberpunk machinery in the background: thin cables, small antennas, simple screens, never dominant. Flat paper texture, no gradients, no photorealism, no 3D rendering, no additional colors, no on-screen text, captions, or watermarks. 16:9 widescreen.

---

## SCENE 01 (duration "6"): Descent through the clouds

Aerial view high above a town. Black-and-white ink clouds fill the frame, then part in the center to reveal a clear open space in the sky. A single signal-red route line draws itself downward from that opening, curving through the clouds toward a small retail street far below with shopfronts and awnings. Birds glide past the red line as it descends. Slow downward camera push following the line. The street is the only detailed area; the red line is the only red in the frame.

---

## SCENE 02 (duration "7"): Local store exterior

Street-level view of a small local retail store with a striped awning over the entrance. A delivery truck is parked at the curb with its rear door open, and a driver carries a box toward the shop. Shoppers walk past and step inside; a few birds perch on the awning and watch. Human brand team members observe from the side. Signal red appears only on the awning stripes and one box. Slow sideways tracking shot along the pavement, steady and calm.

---

## SCENE 03 (duration "8"): Inside the store

Interior of the same retail store. Long shelves stocked with packaged products run toward a checkout counter at the back. Shoppers browse, lift items from the shelves, and place them in baskets; a cashier scans items at the checkout. A bird perches on top of a shelf looking down the aisle. Signal red appears only on a few product packages and the checkout light. Slow forward camera move down the aisle toward the checkout. End with scanner flash (bright moment).

---

## SCENE 04 (duration "8"): Confused boardroom

Corporate boardroom. A team of brand executives sits around a long table, visibly confused: furrowed brows, shrugging, scratching heads, exchanging puzzled looks. A projector sits on the table with scattered marketplace printouts around it. The projection wall is empty, waiting. Thin cables and small screens line the walls. One awkward chair squeak. Small comic silence beat. Slow push in from the end of the table. End with projector light intensifying on the wall.

---

## SCENE 05 (duration "8"): Amazon, Walmart, eBay projection

Same boardroom. The projector now displays three named marketplace destinations on the wall: "Amazon", "Walmart", "eBay" as separate regions. Blank seller account icons, pricing tags, and shipment boxes multiply on the screen in each region. The human executives lean forward, exchange uncertain looks, point at different parts of the projection. A bird perched on a chair back tilts its head. Signal red appears on one wandering line through the projection. Camera pushes closer to the projection screen over the humans' shoulders.

---

## SCENE 06 (duration "9"): Retail vs Ecommerce chart

Same boardroom. The projector now shows a large uncalibrated circular category diagram with two blank legend regions. The humans look at the chart, then at each other with questioning expressions. The chart has no numbers or measured wedges, just empty category shapes. A bird walks along the conference table examining the printouts. Signal red appears only in one accent line on the chart. Camera holds square to the projection, then cuts to a human's puzzled reaction at the frame edge.

---

## SCENE 07 (duration "7"): Looking out the window

Same boardroom. The human team turns away from the projector and walks to a large boardroom window. They look outward. Through the window, a dark theatrical marketplace stage appears with a small emerging white spotlight beginning to find something. No seller fully revealed yet, just the spotlight growing. Birds fly past the window outside. Signal red appears only on one executive's folder. Camera starts behind humans at the window, then slowly pushes through the glass toward the spotlight.

---

## SCENE 08 (duration "9"): The helpful quail steps forward

Dark theatrical marketplace stage. The white spotlight fully reveals CH01, the friendly gray quail in a black work apron. The quail presents a practical bundle: a small inventory cart, a blank listing card, a price tag, and a ready-to-ship parcel. The human brand team (visible at the edge of the spotlight) visibly relaxes, nodding with relief. The quail has a helpful, capable expression - this is a legitimate business partner. Signal red appears only on the price tag. Camera starts medium on the quail, then widens to show both the quail and the humans' response.

---

## SCENE 09 (duration "11"): The early operating foundation

Split into four linked workstations in a workshop setting, all operated by CH01 the helpful quail. Station 1: creating a blank listing on a computer. Station 2: adjusting a price tag at a pricing console. Station 3: receiving inventory from humans (boxes arriving). Station 4: arranging fulfillment with a conveyor belt and parcels. A separate blank wholesale receipt travels back from the quail to the human brand team. The first online order appears and goes to the quail's completed offer. Signal red appears only on a few accent details. One smooth camera move across all four stations from left to right.

---

## SCENE 10 (duration "10"): The model scales and standardizes

The first workstation expands into a row of similar operations. Shared research tools, repricer dials, checklists, and fulfillment conveyor rails appear as standardized matching toolkits. The original gray quail (CH01) remains visible in the first position. Different white chickens (CH02) with red combs acquire the same machinery and set up identical stations. No counts, no charts, just visual repetition showing the work becoming standardized and accessible. Signal red appears only on a few toolkit accents. Camera pulls back from one workstation to reveal the full repeated row, then holds on the visual repetition.

---

## PRODUCTION NOTES

**Logo:** 
- Scene 1 leaves clear empty space in clouds
- Overlay ReRoute logo in post-production
- Never ask model to draw text or logos

**Red discipline:**
- Each prompt specifies exactly where red appears
- If too much red appears, reduce the list
- Do not add "less red" - be specific

**Birds:**
- CH01 (quail): helpful, not villain
- CH02 (chickens): derpy but not evil
- Keep distinct from criminal birds (scenes 11-13 not included here)

**Scene order recommendation:**
- Run Scene 2 first as style test (easiest to judge)
- Only proceed with others once style is right
- Run Scenes 8-10 together (they're sequential)

**Takes:**
- Plan 2-3 takes per scene
- Save all with numbered suffixes
- Seed cannot be fixed, results vary

**Consistency:**
- Use identical style block for ALL scenes
- Any rewording causes visual drift
- Use return_last_frame to get stills for reference

**Audio:**
- generate_audio: false for voiceover/music in edit
- Set true only if you want ambient sound

**Resolution:**
- Draft at 720p (~$27 for 10 scenes)
- Re-run approved scenes at 1080p (~$68/scene)

---

## TOTAL DURATION

Scenes 01-10 = **~83 seconds**

(Original storyboard has scenes 11-14 for the full 3 minutes, but these 10 scenes tell the complete "early reseller" story and hit the key transformation moment)

---

## WHAT'S INCLUDED vs ORIGINAL STORYBOARD

**Included (Scenes 01-10):**
- ✅ Cloud descent
- ✅ Retail store (exterior + interior)
- ✅ Confused boardroom
- ✅ Marketplace projection (Amazon/Walmart/eBay)
- ✅ Chart scene
- ✅ Looking for help
- ✅ Helpful quail introduction
- ✅ Operating foundation
- ✅ Scale and standardization

**Not included (would add ~30s more):**
- Scene 11: Derpy guru chickens selling courses
- Scene 12: Amateurs teleporting onto listings
- Scene 13: Theft bird + counterfeit bird (separate)
- Scene 14: Quick glances across the flock

**These 10 scenes complete the first narrative arc: "Brand understands retail → confused by marketplace → finds helper → helper scales the model"**

Ready to send to Replit! 🎬
