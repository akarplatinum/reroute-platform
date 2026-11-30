"""Ending art-direction rebuild: articulated pigeon, staged desktop, illustrated retail world."""
from pathlib import Path
from functools import lru_cache
import math,io,json,subprocess,time,hashlib,textwrap,sys
from PIL import Image,ImageDraw,ImageFont
import cairosvg
R=Path(__file__).parent;B=R.parent;W,H,FPS=1920,1080,24
BG='#11151d';INK='#202832';WHITE='#f5f4ef';MUTED='#9ba8af';RED='#ef554c';PAPER='#f3f2ed';LINE='#313b44';GREEN='#95c5ad'
def ease(q):q=max(0,min(1,q));return q*q*(3-2*q)
def mix(a,b,q):return a+(b-a)*q
def rect(x,y,w,h,c,rx=0,stroke='none',sw=1):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{c}" stroke="{stroke}" stroke-width="{sw}"/>'
def path(d,c='none',stroke='none',sw=2):return f'<path d="{d}" fill="{c}" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'
def ellipse(x,y,rx,ry,c,opacity=1):return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{c}" opacity="{opacity}"/>'
def raster(s,view='0 0 1920 1080',size=(1920,1080)):
 return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=('<svg xmlns="http://www.w3.org/2000/svg" viewBox="'+view+'">'+s+'</svg>').encode(),output_width=size[0],output_height=size[1]))).convert('RGBA')
@lru_cache(maxsize=32)
def font(size,bold=False):
 p=Path('/usr/share/fonts/truetype/liberation')/('LiberationSans-Bold.ttf' if bold else 'LiberationSans-Regular.ttf')
 if not p.exists():p=Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')
 return ImageFont.truetype(str(p),size)
@lru_cache(maxsize=512)
def glyph(s,size,color,bold):
 f=font(size,bold);bb=f.getbbox(s,anchor='lt');im=Image.new('RGBA',(max(1,bb[2]-bb[0]+4),max(1,bb[3]-bb[1]+4)))
 ImageDraw.Draw(im).text((2-bb[0],2-bb[1]),s,font=f,fill=color,anchor='lt');return im,bb

def text(im,xy,s,size=28,color=WHITE,bold=False,anchor='lt'):
 if not s:return
 p,bb=glyph(str(s),size,color,bold);x,y=xy
 if anchor.startswith('m'):x-=p.width/2
 elif anchor.startswith('r'):x-=p.width
 im.paste(p,(round(x),round(y)),p)
def wrapped(im,xy,s,width=32,size=28,color=INK,bold=False):
 lines=textwrap.wrap(s,width=width);x,y=xy
 for j,line in enumerate(lines):text(im,(x,y+j*(size+11)),line,size,color,bold)
 return (x+font(size,bold).getlength(lines[-1]) if lines else x,y+max(0,len(lines)-1)*(size+11))
def rounded(im,box,fill,radius=16,outline=None,width=1):ImageDraw.Draw(im).rounded_rectangle(box,radius,fill=fill,outline=outline,width=width)
def paste(im,p,x,y,opacity=1):
 if opacity<1:p=p.copy();p.putalpha(p.getchannel('A').point(lambda a:round(a*max(0,opacity))))
 im.paste(p,(round(x),round(y)),p)
def panel(im,box,fill=PAPER,radius=20):
 x0,y0,x1,y1=box;rounded(im,(x0,y0+8,x1,y1+8),'#0b1016',radius);rounded(im,box,fill,radius)

def character_svg(phase,typing,look):
 t=phase/24*2*math.pi;tap=math.sin(t*2) if typing else .15*math.sin(t);head=math.sin(t)*2.4+(look*4);breath=math.sin(t)*1.1
 s='<defs><linearGradient id="shell" x1="0" y1="0" x2=".9" y2="1"><stop stop-color="#ffffff"/><stop offset="1" stop-color="#c5d0ce"/></linearGradient><linearGradient id="red" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#fb6d60"/><stop offset="1" stop-color="#bd393b"/></linearGradient></defs>'
 s+=ellipse(0,53,129,12,'#050a10',.4)
 # A thin keyboard, behind the hands rather than a block under a floating mascot.
 s+=path('M-113 21 H117 L133 49 H-131Z','#25343b')+path('M-131 49 H133 V56 H-131Z','#132129')
 for row in range(2):
  for j in range(12):s+=rect(-103+j*18-row*3,27+row*10,13,6,RED if typing and (phase+row)%12==j else '#829795',1.5)
 # Fixed planted mechanical legs; the body and joints act independently.
 for x in [-31,31]:
  s+=path(f'M{x} -24 V6 L{x+8} 24',stroke='#435a64',sw=10)+ellipse(x,4,7,7,'#a8b7b7')+path(f'M{x-13} 23 h35 l7 8 h-48Z',RED)
 s+=f'<g transform="translate(0 {breath:.2f})">'
 s+=path('M-61 -108 L-132 -133 L-116 -78 L-60 -58Z','#a9383b')+path('M-110 -119 L-84 -83',stroke='#ec6860',sw=3)
 s+=ellipse(-5,-151,24,16,'#31464e')+path('M-67 -131 C-48 -169 17 -174 51 -138 C78 -111 81 -62 53 -31 C24 -5 -34 -8 -61 -37 C-81 -61 -82 -104 -67 -131Z','url(#shell)')
 s+=path('M-22 -127 Q19 -151 51 -118 Q72 -84 47 -50 Q21 -23 -14 -36 L-39 -78Z','url(#red)')
 s+=path('M-57 -112 Q-60 -80 -44 -57',stroke='#a2b4b5',sw=3)+rect(-25,-89,31,16,'#243941',4)+path('M-17 -81 h5 m7 0 h4',stroke='#f3e7dc',sw=2)
 s+=ellipse(-54,-74,9,9,'#334b56')+ellipse(-54,-74,4,4,'#99adad')
 # Upper wing and articulated forearm reach the keys. No whole-body bouncing.
 s+=f'<g transform="rotate({tap*4:.2f} 43 -115)">'+path('M44 -127 Q77 -141 94 -109 L96 -77 L72 -65 L47 -96Z','url(#shell)')+ellipse(86,-77,11,11,'#2f4852')+ellipse(86,-77,5,5,'#a5b4b4')
 s+=f'<g transform="rotate({tap*7:.2f} 86 -77)">'+path('M86 -78 Q112 -43 99 -9 L88 15 L68 9 L78 -21 Q83 -43 70 -65Z','url(#red)')
 for k in range(3):s+=path(f'M{73+k*7} 7 L{71+k*7} {27+tap*3:.2f}',stroke='#d9e2dc',sw=4)
 s+='</g></g>'
 # Pigeon head with separate neck, visor, pupils and mechanical crest.
 s+=f'<g transform="rotate({head:.2f} -1 -165)">'+path('M-60 -221 C-62 -263 -32 -284 9 -277 C53 -271 65 -236 55 -204 C46 -180 10 -166 -24 -179 C-47 -188 -59 -203 -60 -221Z','url(#shell)')
 s+=path('M-37 -265 L-31 -295 L-13 -284 L-6 -272Z','url(#red)')+path('M-18 -273 L-5 -291 L10 -276Z','#f1eae1')
 s+=path('M-44 -241 Q0 -254 45 -233 L47 -207 Q0 -197 -43 -212Z','#1c303a')
 blink=phase in [17,18];eye_h=1.4 if blink else 7
 for ex in [-16,19]:
  s+=rect(ex-9+look*3,-228,17,eye_h*2,'#f1f6ed',4)+rect(ex-2+look*4,-225,4,max(1,eye_h*1.1),'#536e78',1)
 s+=path('M49 -217 L83 -201 L53 -188Z','url(#red)')+path('M53 -202 L79 -201 L54 -188Z','#9e3436')
 s+=ellipse(-53,-218,11,15,'#ef554c')+ellipse(-54,-218,4,6,'#f9efdf')+path('M-39 -194 Q-22 -182 -6 -183',stroke='#879c9f',sw=2)
 s+='</g></g>';return s
@lru_cache(maxsize=48)
def character(phase,typing=True,look=0):
 return raster(character_svg(phase,typing,look),'-180 -310 360 390',(504,546))
def bird(im,t,x,y,typing=True,look=0,scale=1):
 p=character(int(t*12)%24,typing,look)
 if scale!=1:p=p.resize((round(p.width*scale),round(p.height*scale)),Image.Resampling.LANCZOS)
 paste(im,p,x-p.width/2,y-310*1.4*scale)

def state(t):
 u=t-10;tab='Overview' if u<2.5 else 'Notes' if u<5 else 'Tasks' if u<8 else 'Overview' if u<10 else 'Documents' if u<16 else 'Records'
 return dict(tab=tab,document='Prepared' if u<14 else 'Sent · demo',planned=0 if u<17 else 180)
@lru_cache(maxsize=1)
def desktop():
 im=Image.new('RGB',(W,H),BG);d=ImageDraw.Draw(im)
 # Quiet professional desktop chrome, with depth confined to working surfaces.
 rounded(im,(70,54,1850,984),'#1b232c',26,LINE,1);rounded(im,(70,54,1850,140),'#151c24',26)
 for j,c in enumerate(['#ed6156','#d4ab65','#80b49d']):d.ellipse((101+j*22,91,113+j*22,103),fill=c)
 text(im,(194,78),'ReRoute',36,WHITE,True);text(im,(380,88),'Brand workspace',24,MUTED)
 rounded(im,(1620,76,1814,116),'#32262a',20);text(im,(1717,84),'SIMULATED DEMO',18,'#f39889',True,'mt')
 rounded(im,(90,164,248,957),'#151c24',18)
 for j,label in enumerate(['Overview','Marketplace','Inventory','Shipments','Activity']):text(im,(110,215+j*74),label,21,MUTED,j==0)
 text(im,(296,172),'Everyday Essential',35,WHITE,True);text(im,(296,215),'SKU-001  /  Your marketplace operating workspace',22,MUTED)
 d.line((296,260,1815,260),fill=LINE,width=1)
 # Central stage: subtle lighting holds the hero, with no noisy dashboard texture.
 s='<defs><radialGradient id="light"><stop stop-color="#29404c" stop-opacity=".75"/><stop offset="1" stop-color="#1b232c" stop-opacity="0"/></radialGradient></defs>'+ellipse(972,533,347,299,'url(#light)')
 paste(im,raster(s),0,0)
 return im

def caret(im,end,t,color=RED):
 if int(t*5)%2:ImageDraw.Draw(im).line((end[0]+3,end[1],end[0]+3,end[1]+29),fill=color,width=2)
def pointer(im,x,y,click=False):
 d=ImageDraw.Draw(im);d.polygon([(x,y),(x+3,y+26),(x+10,y+18),(x+20,y+19)],fill=WHITE,outline='#12222b')
 if click:d.ellipse((x-16,y-16,x+16,y+16),outline=RED,width=2)
def product(t):
 u=t-10;st=state(t);tab=st['tab'];im=desktop().copy();d=ImageDraw.Draw(im)
 names=['Overview','Notes','Tasks','Documents','Records']
 for j,label in enumerate(names):
  x=299+j*301
  if label==tab:rounded(im,(x,278,x+277,326),'#483034',12);d.line((x+22,326,x+254,326),fill=RED,width=3)
  text(im,(x+138,287),label,23,WHITE if label==tab else MUTED,label==tab,'mt')
 look=-1 if tab in ['Notes','Documents'] else 1 if tab in ['Tasks','Records'] else 0
 active=u<8 or 10.8<u<18
 bird(im,t,973,685,active,look,.84)
 text(im,(973,925),'REROUTE IS WORKING' if active else 'READY FOR YOUR NEXT REQUEST',18,'#e98579',True,'mt')
 # Work surfaces reveal with a controlled entrance rather than all appearing together.
 show=ease((u-1.8)/.7) if u<10 else ease((u-10)/.6)
 shift=round((1-show)*42);left=Image.new('RGBA',(363,554));panel(left,(0,0,362,548),PAPER,18)
 heading={'Overview':'Inventory overview','Notes':'Restock note','Tasks':'Work created','Documents':'Shipment brief','Records':'Record updated'}[tab]
 text(left,(25,26),heading,28,INK,True);text(left,(25,69),'Everyday Essential / SKU-001',17,'#6d7c80')
 if tab=='Overview':
  for j,(a,b) in enumerate([('4-week demand','240 units'),('On hand','90 units'),('Inbound','30 units'),('Recommended','180 units')]):
   yy=130+j*78;text(left,(25,yy),a,22,'#6d7c80');text(left,(335,yy),b,24,INK,True,'rt')
 elif tab=='Notes':
  note='Forecast 240 units. 90 on hand; 30 inbound. Keep 60 units of safety stock. Prepare 180 units for review.';n=round(len(note)*ease((u-2.6)/1.8));end=wrapped(left,(25,129),note[:n],24,26)
  if u<4.5:caret(left,end,u)
  text(left,(25,490),'Saving…' if u<4.5 else 'Saved to workspace',19,'#44765f',True)
 elif tab=='Tasks':
  for j,label in enumerate(['Review replenishment','Draft shipment brief','Prepare sample labels']):
   if u<5+j*.35:continue
   yy=128+j*116;rounded(left,(20,yy,342,yy+96),'#e5e8e0',12);text(left,(36,yy+16),label,22,INK,True);text(left,(36,yy+56),'Prepared · Brand Ops',18,'#647b73')
 elif tab=='Documents':
  rounded(left,(81,118,285,351),'#ffffff',9,'#d1d8d4');text(left,(183,145),'SHIPMENT',19,INK,True,'mt');text(left,(183,176),'SKU-001',24,INK,True,'mt');text(left,(183,216),'180 units',20,'#6d7c80',False,'mt')
  text(left,(183,275),'SAMPLE LABEL',17,RED,True,'mt');text(left,(183,303),'NOT FOR SHIPPING',12,'#6d7c80',False,'mt')
  text(left,(25,386),'To: Brand Ops / demo inbox',18,'#6d7c80');rounded(left,(25,437,337,492),RED if u<14 else '#436e5c',12);text(left,(181,451),'Send document' if u<14 else 'Sent · demo',22,WHITE,True,'mt')
 else:
  for j,(label,value) in enumerate([('Planned units',str(st['planned'])),('Document',st['document']),('Shipment','Prepared for review')]):
   yy=131+j*109;text(left,(25,yy),label,20,'#6d7c80');text(left,(25,yy+37),value,31 if j==0 else 24,INK,True)
  text(left,(25,492),'Changes saved to SKU-001',18,'#44765f',True)
 paste(im,left,298-shift,349,show)
 right=Image.new('RGBA',(449,554));panel(right,(0,0,448,548),'#222e38',18)
 text(right,(28,27),'Linked work',27,WHITE,True);text(right,(28,74),'One conversation. A visible record.',19,MUTED)
 if u<10:
  text(right,(28,139),'Replenishment',21,MUTED);text(right,(28,176),'180 units',47,WHITE,True)
  text(right,(28,274),'Tasks linked to this request',21,MUTED)
  for j,label in enumerate(['Inventory plan','Shipment brief','Sample label']):
   yy=325+j*47;d2=ImageDraw.Draw(right);d2.ellipse((30,yy+3,43,yy+16),fill=RED if u<5+j*.35 else GREEN);text(right,(59,yy),label,22,WHITE)
 else:
  text(right,(28,140),'Brand Ops / demo inbox',23,WHITE,True)
  if u>=14:
   rounded(right,(25,194,423,312),'#2c463e',12);text(right,(44,214),'Shipment-brief.pdf',25,WHITE,True);text(right,(44,262),'Received · demo',19,GREEN)
  text(right,(28,354),'Planned inventory',21,MUTED);text(right,(28,396),str(st['planned']),49,WHITE,True)
  text(right,(28,490),'Updated from this conversation' if u>=17 else 'Waiting for the agent…',18,MUTED)
 paste(im,right,1320+shift,349,show)
 # A central prompt, a concise answer and an actual typing caret maintain the Muse-like focus.
 panel(im,(688,742,1257,830),'#2b3841',18)
 prompt='Review SKU-001. Save a note and prepare the restock plan.' if u<10 else 'Send the shipment brief, then update the SKU-001 record.'
 count=round(len(prompt)*ease((u-(0 if u<10 else 10))/1));end=wrapped(im,(713,763),prompt[:count],39,24,WHITE)
 if u<1.2 or 10<u<11.2:caret(im,end,u,WHITE)
 answer='I’m saving the note and preparing your tasks.' if u<10 else 'Preparing the brief and sample label.' if u<14 else 'Brief sent. Updating the linked record.' if u<17 else 'SKU-001 updated to 180 planned units.'
 at=1.1 if u<10 else 11 if u<14 else 14 if u<17 else 17
 wrapped(im,(712,861),answer[:round(len(answer)*ease((u-at)/1.1))],39,24,MUTED)
 # Deliberate pointer travel connects tabs, the document and the record change.
 targets={'Overview':437,'Notes':738,'Tasks':1039,'Documents':1340,'Records':1641};cx,cy=targets[tab],301
 for at,old,new in [(2.5,437,738),(5,738,1039),(8,1039,437),(10,437,1340),(16,1340,1641)]:
  if at<=u<at+.35:q=ease((u-at)/.35);cx=mix(old,new,q)
 if 13.2<u<14.4:q=ease((u-13.2)/.35);cx=mix(1340,479,q);cy=mix(301,813,q)
 pointer(im,cx,cy,13.7<u<14.1)
 return im

@lru_cache(maxsize=5)
def shop(kind):
 c=['#dc6755','#9bad91','#bc9a6b','#8b9fbc','#ba8897'][kind%5]
 s=ellipse(0,115,160,20,'#0a1018',.35)+path('M-138 -54 L101 -67 L152 -36 L-88 -19Z','#c0c6b5')+path('M101 -67 L152 -36 V103 L101 80Z','#657c7d')+path('M-138 -54 L101 -67 V80 L-138 97Z','#d9d7c6')
 s+=path('M-121 -5 L85 -16 V28 L-121 42Z','#253e48')
 for j in range(5):s+=path(f'M{-111+j*39} -2 L{-84+j*39} -4 V24 L{-111+j*39} 27Z','#97b8af')
 s+=path('M-132 -32 L103 -46 L116 -18 L-144 -3Z',c)
 for j in range(9):s+=path(f'M{-131+j*26} -32 L{-119+j*26} -33 L{-131+j*26} -5 L{-144+j*26} -4Z','#f0e7d2')
 s+=path('M-35 36 L8 33 V88 L-35 91Z','#375963')+path('M-123 56 L-59 51 V91 L-123 96Z','#94aba2')
 # Visible stock and an operator make this a physical store, not just a network rectangle.
 for x in [-109,-90,-71]:s+=rect(x,64,11,20,'#e1c484',2)+rect(x+2,60,7,6,'#f3e5c9',1)
 s+=ellipse(61,42,10,12,'#d9a48d')+path('M48 55 Q62 45 73 55 L77 79 L46 81Z',c)+path('M57 79 v19 M69 79 v17',stroke='#304a52',sw=5)
 return raster(s,'-180 -110 380 270',(456,324))
@lru_cache(maxsize=1)
def city():
 im=Image.new('RGB',(W,H),'#18232d');d=ImageDraw.Draw(im)
 # Layered blocks, streets and store-fronts create a physical fulfillment world.
 for j in range(8):
  x=j*285-90;h=[160,245,190,270][j%4];rounded(im,(x,230-h,x+175,300),'#253742',8)
  for yy in range(250-h,280,45):
   for xx in range(x+24,x+160,39):d.rectangle((xx,yy,xx+13,yy+19),fill='#3e555b')
 d.polygon([(0,642),(1920,400),(1920,1080),(0,1080)],fill='#253a42')
 for yy in [620,838]:d.line((0,yy,1920,yy-238),fill='#566664',width=3)
 for xx in [320,940,1555]:d.line((xx,416,xx+140,1080),fill='#566664',width=3)
 for j,(x,y) in enumerate([(180,255),(1360,246),(1371,613)]):paste(im,shop(j),x,y)
 # Small warehouse remains visually distinct from shops; the future path selects a store.
 s=path('M0 75 L145 0 L330 25 L330 174 L0 178Z','#778b8e')+path('M0 75 L145 0 L330 25 L184 97Z','#aeb9b1')+rect(38,104,108,73,'#304b56')+path('M184 97 L330 25 V174 L184 178Z','#546d78')
 paste(im,raster(s,'-15 -15 365 220',(365,220)),277,698)
 return im

def routing(t):
 u=t-30;im=city().copy();d=ImageDraw.Draw(im)
 text(im,(96,72),'Marketplace control first.',49,WHITE,True);text(im,(96,133),'Retail fulfillment next.',49,WHITE,True)
 rounded(im,(1520,78,1810,126),'#52312e',24);text(im,(1665,91),'FUTURE VISION',20,'#f1b2a6',True,'mt')
 # Route lines sit behind the illustrated operating nodes and never cross their labels.
 points=[(553,410),(966,588),(1466,436)]
 d.line((553,410,966,588,1466,436),fill='#cf796b',width=4)
 q=((u-6)%3)/3 if u>=6 else 0
 if u>=6:
  z=q*2;i=min(1,int(z));v=z-i;p1,p2=points[i],points[i+1];x=mix(p1[0],p2[0],v);y=mix(p1[1],p2[1],v)
  d.ellipse((x-13,y-13,x+13,y+13),fill=RED,outline=WHITE,width=2)
 bird(im,t,975,755,False,1,.73)
 text(im,(385,596),'Participating retail',24,WHITE,True,'mt');text(im,(1583,591),'Eligible store',24,WHITE,True,'mt');text(im,(1583,634),'Inventory + capacity available',20,'#b6c7bb',False,'mt')
 text(im,(455,928),'Warehouse / existing fulfillment',21,'#b6c7bb',False,'mt')
 if u<3:
  panel(im,(658,236,1255,343),'#f1eee3',16);text(im,(956,259),'1 · Brand operates the sale',28,INK,True,'mt');text(im,(956,299),'2 · Route fulfillment through retail',23,'#5c716d',False,'mt')
 elif u<7:
  panel(im,(672,794,1258,968),'#eff0e8',18);text(im,(700,815),'44.4×',49,INK,True);text(im,(912,826),'Broad location-footprint proxy',21,'#5c716d')
  text(im,(700,884),'955,648 retail* / 21,521 warehousing & storage',20,INK);text(im,(700,923),'*Excludes nonstore. U.S. Census2023 employer establishments.',15,'#5c716d')
 else:
  panel(im,(672,814,1258,962),'#eff0e8',18);text(im,(700,838),'ReRoute routes the order',30,INK,True);text(im,(700,889),'Inventory · capacity · delivery promise',22,'#5c716d')
 return im

def reveal(t):
 im=Image.new('RGB',(W,H),BG);d=ImageDraw.Draw(im)
 text(im,(100,82),'ReRoute',42,WHITE,True);text(im,(100,150),'THE OPERATING ADVANTAGE',20,MUTED,True)
 if t<3:
  text(im,(960,251),'Different operators. The same dependency.',49,WHITE,True,'mt')
  sys.path.insert(0,str(B));import final_batch as f
  for j,(label,sub) in enumerate([('Amazon1P','The retailer buys inventory'),('Exclusive reseller','A chosen channel operator'),('Specialist agency','Managed marketplace services')]):
   x=128+j*567;panel(im,(x,364,x+526,874),'#24333d',20);text(im,(x+263,401),label,31,WHITE,True,'mt')
   if j==0:p=f.alternative_sprite('amazon',int(t*8)%16,1.25)
   elif j==1:p=f.m.sprite(0,int(t*8)%16,1,.5,1.25)
   else:p=f.alternative_sprite('agency',int(t*8)%16,1.25)
   paste(im,p,x+263-p.width/2,485);text(im,(x+263,821),sub,21,MUTED,False,'mt')
 else:
  text(im,(960,207),'Give the operating power to the brand.',58,WHITE,True,'mt')
  text(im,(960,287),'Intelligence connected to execution.',31,MUTED,False,'mt')
  q=ease((t-3)/.7);bird(im,t,960,790+150*(1-q),t<8,0,1.1)
  for j,(label,x,y) in enumerate([('Demand',375,440),('Inventory',1550,440),('Listings',375,655),('Fulfillment',1550,655)]):
   alpha=ease((t-3.6-j*.15)/.5)
   if alpha:
    p=Image.new('RGBA',(285,80));panel(p,(0,0,284,74),'#263943',16);text(p,(142,23),label,28,WHITE,True,'mt');paste(im,p,x-142,y,alpha)
    d.line((x+(-145 if x>960 else 145),y+36,960+(-190 if x<960 else 190),y+36),fill='#5d7278',width=2)
  text(im,(960,929),'Built by resellers. Built for retail.',29,WHITE,True,'mt')
 return im

def closing(t):
 u=t-40;im=Image.new('RGB',(W,H),BG);d=ImageDraw.Draw(im)
 # A considered end frame: one statement, a character, and a single next action.
 for i in range(8):d.line((1120+i*110,0,920+i*110,1000),fill='#1d2b34',width=1)
 text(im,(120,108),'ReRoute',49,WHITE,True)
 text(im,(120,298),'Let the brand',88,WHITE,True);text(im,(120,397),'run the marketplace.',88,WHITE,True)
 text(im,(124,541),'Then connect demand to local stores.',35,MUTED)
 bird(im,t,1500,835,u<3,-1,1.58)
 if u>=4:
  rounded(im,(124,203,420,251),'#42302e',24);text(im,(271,214),'RAISING $3M',22,'#f5afa0',True,'mt')
 if u>=7:
  q=ease((u-7)/.6);p=Image.new('RGBA',(928,95));panel(p,(0,0,927,87),RED,18);text(p,(463,24),'Explore listings & payouts ↓',37,WHITE,True,'mt');paste(im,p,120,695+20*(1-q),q)
 text(im,(124,867),'Marketplace autopilots for legacy brands.',29,WHITE)
 return im
CAPTIONS=[(0,3,'Brands can choose Amazon1P, exclusive resellers, or specialist agencies.'),(3,10,'ReRoute brings marketplace intelligence and execution directly to the brand.'),(10,14,'Ask ReRoute to review inventory and prepare the work.'),(14,20,'The agent writes notes and creates linked tasks.'),(20,24,'Prepare the shipment brief and sample labels.'),(24,30,'Send the document. Update the record. Keep the work connected.'),(30,33,'First, remove dependence on reseller operators.'),(33,37,'Next, connect participating stores into a retail fulfillment network.'),(37,40,'That is the orchestration layer ReRoute is building toward.'),(40,44,'Marketplace control first. Retail fulfillment next.'),(44,47,'ReRoute is raising $3 million to build that future.'),(47,50,'Learn how listings and marketplace payouts work below.')]
def frame(t):
 im=reveal(t) if t<10 else product(t) if t<30 else routing(t) if t<40 else closing(t)
 d=ImageDraw.Draw(im);d.rectangle((0,994,W,H),fill='#0d131b');cap=next(c for a,z,c in CAPTIONS if a<=t<z);text(im,(960,1024),cap,27,'#dddeda',False,'mt');return im

def render(start=0,duration=50,name='ending-rebuild'):
 begin=time.monotonic();target=R/(name+'.mp4');temp=R/(name+'-picture.mp4')
 cmd=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1920x1080','-framerate','24','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','17','-threads','1','-pix_fmt','yuv420p',str(temp)]
 with (R/(name+'-encode.log')).open('w') as log:
  p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=log)
  try:
   for k in range(round(duration*24)):
    p.stdin.write(frame(start+k/24).tobytes())
    if k%192==0:print(json.dumps({'frame':k,'total':duration*24,'elapsed':round(time.monotonic()-begin,1)}),flush=True)
   p.stdin.close()
   if p.wait()!=0:raise RuntimeError('encoding failed')
  except BaseException:p.kill();p.wait();raise
 audio=B/'polished-1080/sound-design/effects-master.wav'
 subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-i',str(temp),'-ss',str(130+start),'-i',str(audio),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-t',str(duration),'-movflags','+faststart',str(target)],check=True);temp.unlink()
 record=dict(file=target.name,start_in_ending=start,duration_seconds=duration,dimensions=[W,H],fps=24,render_seconds=round(time.monotonic()-begin,2),sha256=hashlib.sha256(target.read_bytes()).hexdigest(),source='Original local assets and animation; no provider calls',voiceover=False,creative_approval='pending')
 (R/(name+'-manifest.json')).write_text(json.dumps(record,indent=2));print(json.dumps(record),flush=True)
if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--stills',action='store_true');ap.add_argument('--proof',action='store_true');args=ap.parse_args()
 if args.stills:
  for t in [1.5,6,13.5,16,24.5,28,36,38,48]:frame(t).save(R/f'frame-{t:04.1f}.png')
 elif args.proof:render(10,20,'desktop-motion-proof')
 else:render()
