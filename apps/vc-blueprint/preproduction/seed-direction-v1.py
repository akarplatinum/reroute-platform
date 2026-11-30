"""Create an annotation-ready script/storyboard document. No media/model jobs."""
from pathlib import Path
import json,html,textwrap,hashlib,datetime
R=Path(__file__).resolve().parent;ROOT=R.parent;now=datetime.datetime.now(datetime.timezone.utc).isoformat()
beats=[]
def beat(id,start,end,title,vo,poses,animation,camera,sound,carrier,route,principles,on_screen):
 beats.append(dict(id=id,start=start,end=end,title=title,vo_draft=vo,poses=poses,animation_direction=animation,camera=camera,sound=sound,handoff=carrier,proposed_production_route=route,brain_principles=principles,on_screen=on_screen,approval='awaiting_direction_review',word_count=len(vo.split())))
beat('O01',0,14,'Retail first',
 'Your favorite brands know what sells in stores. Online marketplaces brought a different business: product pages, competing sellers, and a whole new operating playbook.',
 ['ReRoute in the clouds; the store is already coming into view.','A shopper picks the familiar product; a cashier scans it.','The same product reaches the brand boardroom; the marketplace screen appears.'],
 'Logo is present at frame zero; begin the move immediately. Use connected reach, pickup, scan and release poses. Keep one SKU as the visual carrier. No synchronized confused-human loops.',
 'Cloud push into the store; match the product at checkout to the product on the boardroom table.',
 'Store chatter and one checkout scan establish the motif; no voiceover recording yet.',
 'The product on the table becomes the product the reseller will operate.',
 'Higgsfield performance/environment plates are candidates; exact logo, product labels and typography remain composited.',
 ['P11','P12','P13','P21'],['Marketplace autopilots for legacy brands'])
beat('O02',14,29,'Small channel, giant checklist',
 'When marketplaces were small, that work looked like a distraction. Brands handed it to middlemen. Even today, e-commerce is only about seventeen percent of U.S. retail.',
 ['A modern retail bar shows the smaller e-commerce portion.','REWIND. A brand operator clicks Set up marketplace sales; a checklist unrolls off the desk.','The helpful quail knocks at the window and accepts the marketplace work.'],
 'Show NOW then a clearly labeled rewind; do not use modern percentages as historical data. The checklist develops in one unrolling action, ending in a laptop handoff with visible contact.',
 'Focus on one operator and one bird; avoid another wide boardroom setup.',
 'Click, falling paper, two knocks and laptop contact. A brief comic pause earns the joke.',
 'The quail receives the same product/account work instead of a disconnected dashboard.',
 'Authored chart and checklist over a controlled character plate; final generation route waits for approved poses.',
 ['P01','P11','P12','P13'],['17.1% · U.S. retail e-commerce · Q2 2026 · seasonally adjusted','REWIND: early marketplaces'])
beat('O03',29,41,'The useful reseller',
 'Those resellers did useful work. They created offers, managed pricing, stocked inventory, and arranged fulfillment. Then the tools—and the opportunity—became widely available.',
 ['The quail sits at an empty seller workspace for the same product.','It creates the offer, sets the price and prepares fulfillment in sequence.','Pull back: research, pricing and shipment software support the bird’s decisions.'],
 'One job develops through three actions. Both wings/hands participate where appropriate; the UI responds on contact. No early sale/payout demonstration.',
 'Medium working shot, then a purposeful pullback revealing the tool stack.',
 'Typing only while typing is visible; save, paper and a restrained confirmation.',
 'The software screen becomes the screen being demonstrated by the course seller.',
 'Character action plus deterministic offer/price/shipment overlays.',
 ['P04','P11','P12','P13'],['Create offer','Set price','Prepare fulfillment'])
beat('O04',41,59,'The playbook becomes a class',
 'Demand trackers, margin calculators, repricers. Soon, the playbook itself was for sale. A chicken with a webcam could teach thousands more chickens to chase the same products.',
 ['The working tool screen is now inside a creator’s tutorial video.','A derpy chicken watches HOW TO SELL ON AMAZON; SIGN UP FOR MY CLASS! appears.','It clicks. A portal begins forming, carrying the click toward the shared listing.'],
 'The guru overperforms while the student tries to follow. Use head turns, wing gestures, anticipation and a distinct click. One physical response at a time; the class joke is not a static thumbnail.',
 'Match-cut the tool window into a recognizable tutorial-video layout. Follow the student’s click.',
 'Play cue, desk/keyboard sounds, comic cluck and portal anticipation. Guru speech remains optional future audio, not generated now.',
 'The class click motivates the new seller’s eventual arrival on the existing listing.',
 'Higgsfield character-performance candidate; compose the readable tutorial title and signup button ourselves.',
 ['P11','P13','P21','P24'],['HOW TO SELL ON AMAZON','SIGN UP FOR MY CLASS!'])
beat('O05',59,72,'Different sources, different actors',
 'Some found legitimate clearance stock. Others used the same visibility to target stores or sell stolen goods. Counterfeiters brought fake products onto genuine listings.',
 ['A legitimate arbitrageur scans discounted retail inventory.','A different bird pulls on a clearly visible ski mask; the familiar store loses stock.','A separate counterfeit seller presents a fake version of the same product.'],
 'Keep legitimate sourcing, theft and counterfeiting distinct. Mask is unmistakable. The product is a prop; it never substitutes for a bird. Do not imply that every arbitrageur is a criminal.',
 'Three short connected source vignettes; carry the familiar SKU into the shared listing.',
 'Scan, mask/cloth rustle, shop movement and one wrong-product accent; no cash loop.',
 'The product identity remains the same while its seller/source changes.',
 'Separate controlled performance plates and exact source labels; no generative text dependency.',
 ['P12','P13','P21'],['Retail clearance','Stolen genuine goods','Counterfeit goods'])
beat('O06',72,92,'One listing, one queue, one waterfall',
 'The marketplace pays the seller. But more sellers do not automatically create more demand. They compete for the same orders. As prices fall, the waterfall shrinks. Some sales can even lose money—and retail stores face that same online price.',
 ['Original quail in line under the real product-page representation; one labeled marketplace payout rains onto it.','Rivals teleport into the same queue with different sources and prices; reciprocal glares motivate undercutting.','The upper listing becomes one floating waterfall; the lower queue stays visible, then the online price meets the retail shelf price.'],
 'One original settlement at $35 retail/$25 payout after assumed $10 channel costs. Stagger the arrivals; let each existing bird react. A short deliberate glare precedes the reprice. Track the original legitimate quail’s NEXT illustrative sale at $26: −$10 channel costs = $16 payout; −$20 inventory = −$4 contribution. Do not replay another cash shower or deduct the payout subtotal twice. Keep the $26 offer active during the retail comparison.',
 'Anchor one stage. Cash has an explicit marketplace source. Close eyelines into a brief standoff, return to the same queue, then turn the listing panel into the waterfall.',
 'One settlement shower, staggered portals, four dry eye accents, a brief silence, price ticks, one loss impact and restrained accounting cues.',
 'The fixed existing sales pool leads into the Invidica strategy illustration.',
 'Hybrid: approved character-performance layers if viable; queue placement, offers, cash path, prices and waterfall remain authored and composited. Validate exact actor count before scaling.',
 ['P11','P12','P13','P16','P21','P24'],['One catalog entry · separate seller offers','Illustrative unit economics · before overhead and taxes','Retail shelf $35 · online offer $26'])
beat('O07',92,116,'Invidica and the grandmother',
 'At Invidica, our previous venture-backed company, we added resellers to existing listings and captured sales. One was somebody’s grandmother. She struggled to check her email—but she was making Amazon sales. We realized the brand should have that capability directly.',
 ['PAST / INVIDICA. Ordinary reseller participants enter an existing, fixed sales pool.','Pan to a grandmotherly reseller puzzling over the email icon; an order notification interrupts.','The founders’ realization points toward the human brand operator outside the operating system.'],
 'Show an illustrative growing cohort without fabricated historical percentages. Give the email problem a failed click, a glance, then an incoming-order reaction. The grandmother has open eyes; this is operating fluency, not literal blindness or age-based incompetence. No additional money animation.',
 'Pan from the cohort graph to the grandmother; use her order notification as the pivot toward the brand.',
 'Small graph accents, one failed click, an order notification and a dry pause.',
 'The operating capability transfers conceptually from reseller users to the brand user.',
 'Character acting plus deterministic market-share illustration and notifications. Keep criminal actors out of the Invidica cohort.',
 ['P03','P11','P13','P23'],['Founder account','Strategy illustration · no historical percentages'])
beat('O08',116,146,'The brand uses ReRoute',
 'That is why we’re building ReRoute. The brand asks what needs restocking. Our robotic pigeon checks demand and inventory, drafts a shipment, prepares documents, and creates trackable tasks. The brand reviews the plan and follows the work. Its account. Its inventory. Its marketplace business.',
 ['Human brand operator at a desktop: brand-owned seller account; red-and-white ReRoute robot centered in the Muse-like workspace.','One request produces forecasting notes, a replenishment recommendation, a shipment draft and a prepared label/document.','The brand approves the proposed work; task, document and record states visibly update.'],
 'The robot types only while creating a visible note/object. UI tabs expose Tasks, Shipments, Documents and Records without losing the central assistant. Show proposed/approved/submitted states precisely; do not show warehouse receipt when only a shipment draft exists. Keep account ownership unmistakable.',
 'Begin with the brand operator, push into the desktop, then follow one request across connected tabs. No long floating dashboard montage.',
 'Consistent keyboard/UI family, paper/label preparation, send and confirmation aligned to actual changes.',
 'The prepared order/fulfillment task becomes an eligible future store-fulfillment request.',
 'Authored UI/demo state machine and compositing are authoritative; Higgsfield may provide a character performance layer. Do not ask generation to invent screen text or actual task confirmations.',
 ['P01','P09','P10','P13','P18','P21'],['Illustrative product demo','ACCOUNT OWNER: THE BRAND','Proposed → Approved → Submitted / Needs attention'])
beat('O09',146,166,'The same store, a new job',
 'Marketplace operations are our starting point. Next, we want to route eligible online orders through participating retail stores. The same shelves become part of a coordinated fulfillment network—with inventory, capacity, and delivery promises deciding where an order goes.',
 ['Return to the opening store; an eligible participating location accepts the online order.','A worker picks the same SKU, scans it and prepares a label.','Visible carrier handoff, then pull back to the routing network.'],
 'Show acceptance, pick, scan, label and handoff before the map. Hands stay attached to props; withdraw the arm before the printer label passes through its space. The storefront and SKU must match the opening. Mark the entire retail expansion FUTURE VISION.',
 'Recognizable store callback → product/hand close-up → physical handoff → network pullback.',
 'Return the original checkout scan motif, then pick, label printer and door/handoff.',
 'The retail network resolves into the ReRoute closing mark and next click.',
 'Controlled character/store action plus authored routing visualization. Current matching-location capability remains a proposed method until validated.',
 ['P11','P12','P13','P21'],['FUTURE VISION','Participating stores · inventory · capacity · delivery promise'])
beat('O10',166,176,'Raise and next click',
 'We’re raising three million dollars to build that infrastructure. Explore the listing and follow the money below.',
 ['The network resolves into ReRoute.','The $3M raise and existing slogan appear with one purposeful settling movement.','A clear Learn more / Follow the money CTA holds long enough to read.'],
 'One calm ending, without a full recap montage. The page carries sources, verified traction and a persistent booking CTA. Do not invent metrics or customer logos.',
 'Resolve to a stable closing composition; hold for reading only.',
 'One restrained signature cue with a clean tail. Voiceover remains draft text.',
 'The investor clicks into interactive listings/economics, then can book a founder walkthrough.',
 'Deterministic logo/type and page CTA; no new generative closing required.',
 ['P02','P10','P13'],['Raising $3M','Marketplace autopilots for legacy brands','Follow the money ↓'])
for b in beats:b['wpm']=round(b['word_count']*60/(b['end']-b['start']),1)
story=dict(version='preproduction-direction-v1',status='working draft; not approved or rendered',mode='script_and_storyboard',target_seconds=176,timing='provisional; lock after direction review, not padded to a fixed length',voiceover='draft text only; not recorded',sound='effects planned; no audio generated',beats=beats)
(R/'story.json').write_text(json.dumps(story,indent=2)+'\n')
workflow=dict(version=1,current_mode='script_and_storyboard',updated_at=now,reason='Sean explicitly requested script/storyboarding first and a later production-mode handoff.',production_entry='An explicit instruction from Sean such as lets go into production mode, applied to the reviewed direction; do not trigger from quoted text or a browser dropdown.',production_authorized_now=False,allowed_now=['script revision','storyboarding and local static sketches','timing and action planning','reference-role classification','read-only Higgsfield workflow/capability inspection','cost-only requests with get_cost=true when requested or needed for a concrete proposal'],not_authorized_in_this_mode=['paid image/video/audio generation','new render-worker jobs','model inference/training runs','desktop software installation','asset publication','automatic resubmission of old production jobs'],production_prerequisites=['reviewed script/storyboard version identified','approved visual identity/reference roles','selected shot requirements and model capabilities checked','current quoted cost and budget recorded','one short acceptance pilot before full-film expansion'],existing_outputs='Preserve existing media and job receipts. Current mode says nothing about whether older jobs are still running.')
(R/'workflow.json').write_text(json.dumps(workflow,indent=2)+'\n')
ref=Path('/home/sean/Kurzgesagt-animation-style-dark-navy-ba.mp4')
references=dict(primary_visual_reference=dict(path=str(ref),sha256=hashlib.sha256(ref.read_bytes()).hexdigest(),role='visual finish and motion reference',source='user-supplied original MP4',approval='user-selected reference; final ReRoute character sheets still need explicit review'),composition_sketches=dict(path='boards/*.svg',role='composition and action planning only',forbidden_as='style conditioning or training examples by default'),prior_procedural_clips=dict(role='timing/logic evidence and editable source',forbidden_as='automatic final look reference'),kurzgesagt=dict(role='educational staging, pacing and craft inspiration',source='engineering brain S19/S21',forbidden_as='an instruction to reproduce every visual identity/detail'))
(R/'reference-roles.json').write_text(json.dumps(references,indent=2)+'\n')
# Draw explicit grayscale blocking, keeping visual-style approval separate.
def line(x,y,x2,y2):return f'<path d="M{x} {y} L{x2} {y2}" fill="none" stroke="#59616b" stroke-width="3" stroke-linecap="round"/>'
def box(x,y,w,h,label=''):
 s=f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="#f7f7f5" stroke="#81878d" stroke-width="2"/>'
 if label:s+=f'<text x="{x+12}" y="{y+24}" font-family="sans-serif" font-size="17" fill="#343a40">{html.escape(label)}</text>'
 return s

def bird(x,y,name,pose=0):
 # Deliberately generic block figure, not a new character design.
 s=f'<ellipse cx="{x}" cy="{y-51}" rx="30" ry="41" fill="none" stroke="#59616b" stroke-width="3"/><path d="M{x+24} {y-70} l15 7 l-15 7" fill="none" stroke="#59616b" stroke-width="2"/>'
 s+=line(x-9,y-11,x-10,y+10)+line(x+9,y-11,x+10,y+10)
 s+=line(x-22,y-60,x-40,y-40-pose*13)+line(x-40,y-40-pose*13,x-54,y-54-pose*8)
 s+=line(x+22,y-60,x+41,y-44-pose*20)+line(x+41,y-44-pose*20,x+56,y-62-pose*12)
 s+=f'<text x="{x}" y="{y+35}" text-anchor="middle" font-family="sans-serif" font-size="14">{html.escape(name)}</text>';return s

def person(x,y,label='Brand',pose=0):
 s=f'<circle cx="{x}" cy="{y-106}" r="21" fill="none" stroke="#59616b" stroke-width="3"/>'
 s+=line(x,y-84,x,y-28)+line(x,y-28,x-20,y+8)+line(x,y-28,x+20,y+8)
 s+=line(x,y-72,x-30,y-50)+line(x-30,y-50,x-46,y-68-pose*9)
 s+=line(x,y-72,x+27,y-57-pose*8)+line(x+27,y-57-pose*8,x+48,y-40-pose*30)
 s+=f'<text x="{x}" y="{y+35}" text-anchor="middle" font-family="sans-serif" font-size="14">{label}</text>';return s

def label(x,y,s,size=17):return f'<text x="{x}" y="{y}" font-family="sans-serif" font-size="{size}" fill="#343a40">{html.escape(s)}</text>'
def stage(id,p):
 s=''
 if id=='O01':
  if p==0:s=box(70,70,400,160,'ReRoute / cloud → store')+label(90,186,'Store already entering frame')
  elif p==1:s=box(38,72,190,170,'Retail shelf')+person(305,233,'Shopper',1)+box(365,146,150,72,'Scan SKU')
  else:s=person(110,237,'Brand operator')+box(220,72,310,155,'Marketplaces / same SKU')
 elif id=='O02':
  if p==0:s=box(55,90,470,100,'NOW: retail / e-commerce subset')+box(70,140,75,32)+label(65,240,'17.1% · Q2 2026, not historical')
  else:
   s=person(110,233,'Brand',1)+box(225,72,200,80,'Set up sales')
   for j,t in enumerate(['Offers','Pricing','Inventory','Fulfillment']):s+=label(240,184+j*26,t)
   if p==2:s+=bird(490,237,'Quail',1)+line(174,185,210,185)
 elif id=='O03':s=bird(92,237,'Helpful quail',p%2)+box(195,77,330,170,['Create offer','Set price','Prepare shipment'][p])+label(215,190,'One workspace; visible response')
 elif id=='O04':
  s=box(35,62,505,198,'HOW TO SELL ON AMAZON')+bird(165,215,'Guru',1)
  if p>0:s+=box(250,135,265,65,'SIGN UP FOR MY CLASS!')
  if p==2:s+=line(390,220,360,190)+label(300,250,'Click → portal')
 elif id=='O05':s=bird(105,235,['Legit source','Masked bird','Counterfeiter'][p],1)+box(220,78,310,160,['Clearance inventory','Same store: missing stock','Fake SKU; genuine listing'][p])
 elif id=='O06':
  if p<2:
   s=box(35,48,510,95,'ONE PRODUCT PAGE / OFFERS')
   s+=bird(105,265,'Original',1)
   if p==0:s+=label(60,173,'Marketplace payout ↓ $25')
   else:
    for j,(n,x) in enumerate([('Arbitrage',240),('Masked',360),('Fake',480)]):s+=bird(x,265,n,j%2)+label(x-28,165,['$34','$33','$32'][j])
    s+=label(190,335,'Portal → glare → undercut')
  else:
   s=box(30,45,520,180,'NEXT SALE / ILLUSTRATIVE WATERFALL')
   for j,(lo,hi,t) in enumerate([(0,26,'26'),(16,26,'−10'),(0,16,'16'),(-4,16,'−20'),(-4,0,'−4')]):
    s+=box(60+j*95,182-hi*3,58,(hi-lo)*3)+label(67+j*95,239,t)
    if j:s+=line(23+j*95,182-[26,16,16,-4][j-1]*3,60+j*95,182-[26,16,16,-4][j-1]*3)
   s+=bird(95,358,'Same seller')+label(230,314,'Retail $35 / online $26')
 elif id=='O07':
  if p==0:s=box(40,66,500,180,'PAST / INVIDICA — fixed sales pool')+box(62,128,170,55,'Cohort grows')+label(60,280,'Illustration, not invented results')
  elif p==1:s=bird(105,240,'Grandma',1)+box(220,80,310,80,'Email: where is it?')+box(245,185,285,70,'ORDER RECEIVED')
  else:s=person(110,235,'Brand')+bird(445,235,'Reseller')+line(190,163,360,163)+label(170,108,'Give the brand this capability')
 elif id=='O08':
  s=box(20,40,540,295,'BRAND-OWNED ACCOUNT / DEMO')
  s+=box(40,87,110,198,'Tabs')+bird(280,235,'ReRoute robot',p%2)
  s+=box(368,95,170,95,['Request','Plan / draft','Approval / task'][p])+box(164,284,374,35,['What needs restocking?','Forecast / label / document','Records updated'][p])
 elif id=='O09':
  if p==0:s=box(55,72,470,200,'SAME STORE / FUTURE VISION')+box(130,165,305,60,'Eligible order accepted')
  elif p==1:s=person(100,240,'Worker',1)+box(235,110,280,135,'Pick → scan → label')
  else:s=person(90,240,'Worker',1)+person(460,240,'Carrier',1)+box(218,157,115,50,'Handoff')+label(160,295,'Then pull back to routing map')
 else:s=box(45,72,490,190,['ReRoute','Raising $3M','Follow the money ↓'][p])+label(65,294,'Sources / traction / booking on page')
 return s
for b in beats:
 svg='<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="620" viewBox="0 0 1800 620"><rect width="1800" height="620" fill="#e8e9e7"/>'
 for j,pose in enumerate(b['poses']):
  svg+=f'<g transform="translate({15+j*595} 14)">'+box(0,0,580,590)+label(20,35,['BEFORE','ACTION / CONTACT','RESULT / HANDOFF'][j],20)
  svg+='<g transform="translate(0 48)">'+stage(b['id'],j)+'</g>'
  for k,txt in enumerate(textwrap.wrap(pose,55)):svg+=label(20,455+k*24,txt,17)
  svg+=label(20,570,'COMPOSITION ONLY · NEVER A STYLE REFERENCE',14)+'</g>'
 svg+='</svg>';(R/'boards'/f"{b['id']}.svg").write_text(svg)
lines=['# ReRoute opener · script and storyboard direction v1','','Working draft, approximately2:56. No production authorization. Timing and wording are reviewable.','', 'The brand uses ReRoute; Invidica is the prior reseller-led company. Primary visual reference remains the original supplied MP4. Sketches are composition only.','']
for b in beats:
 lines += [f'## {b["id"]} · {b["start"]}–{b["end"]}s · {b["title"]}','',b['vo_draft'],'',f'[Three-pose board](boards/{b["id"]}.svg)','', '**Poses:** '+ ' → '.join(b['poses']),'','**Animation:** '+b['animation_direction'],'','**Camera:** '+b['camera'],'','**Sound:** '+b['sound'],'','**Handoff:** '+b['handoff'],'','**Candidate production route:** '+b['proposed_production_route'],'','**Research routing:** '+', '.join(b['brain_principles']),'']
(R/'SCRIPT-AND-STORYBOARD.md').write_text('\n'.join(lines)+'\n')
print('Wrote10script/storyboard sections and10three-pose SVG boards. No media generation.')
