"""Publish editable storyboard data into static documents; no production calls."""
from pathlib import Path
import json,html,textwrap
R=Path(__file__).resolve().parent
story=json.loads((R/'story.json').read_text());beats=story['beats']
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
  if p==0:
   s=box(30,68,520,220,'FOUNDER EXPERIENCE')
   for x,heading,detail in [(46,'Reseller','Marketplace sales'),(212,'Brand founder','Supplement brand'),(378,'Invidica','Reseller tools')]:
    s+=box(x,133,156,92,heading)+label(x+11,193,detail,14)
  elif p==1:s=bird(105,240,'Grandmother',1)+box(230,80,290,72,'Looking for an email')+box(368,178,170,68,'Amazon order')
  else:s=person(110,235,'Brand operator')+box(225,80,325,245,'BRAND WORKSPACE')+box(368,178,170,68,'Product card')
 elif id=='O08':
  s=box(20,40,540,295,'BRAND-OWNED ACCOUNT / DEMO')
  s+=box(40,87,110,198,'Tabs')+bird(280,235,'ReRoute robot',p%2)
  if p==0:s+=box(368,178,170,68,'Product card')
  s+=box(368,95,170,72,['Request','Plan / draft','Approval / task'][p])+box(164,284,374,35,['What needs restocking?','Forecast / label / document','Records updated'][p])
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
