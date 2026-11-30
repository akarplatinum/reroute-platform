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
 t=phase/72*2*math.pi;tap=math.sin(t*9) if typing else .15*math.sin(t);head=math.sin(t)*2.4+(look*4);breath=math.sin(t)*1.1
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
 s+=rect(-17,-190,30,44,'#31464e',8)+rect(-10,-182,16,30,'#7e989e',4)+ellipse(-5,-151,24,16,'#31464e')+path('M-67 -131 C-48 -169 17 -174 51 -138 C78 -111 81 -62 53 -31 C24 -5 -34 -8 -61 -37 C-81 -61 -82 -104 -67 -131Z','url(#shell)')
 s+=path('M-22 -127 Q19 -151 51 -118 Q72 -84 47 -50 Q21 -23 -14 -36 L-39 -78Z','url(#red)')
 s+=path('M-57 -112 Q-60 -80 -44 -57',stroke='#a2b4b5',sw=3)+rect(-25,-89,31,16,'#243941',4)+path('M-17 -81 h5 m7 0 h4',stroke='#f3e7dc',sw=2)
 s+=ellipse(-54,-74,9,9,'#334b56')+ellipse(-54,-74,4,4,'#99adad')
 # Upper wing and articulated forearm reach the keys. No whole-body bouncing.
 s+=f'<g transform="rotate({tap*4:.2f} 43 -115)">'+path('M44 -127 Q77 -141 94 -109 L96 -77 L72 -65 L47 -96Z','url(#shell)')+ellipse(86,-77,11,11,'#2f4852')+ellipse(86,-77,5,5,'#a5b4b4')
 s+=f'<g transform="rotate({tap*7:.2f} 86 -77)">'+path('M86 -78 Q112 -43 99 -9 L88 15 L68 9 L78 -21 Q83 -43 70 -65Z','url(#red)')
 for k in range(3):s+=path(f'M{73+k*7} 7 L{71+k*7} {27+tap*3:.2f}',stroke='#d9e2dc',sw=4)
 s+='</g></g>'
 # Second wing countertypes with a separate shoulder and wrist.
 other=math.sin(t*9+math.pi)*5 if typing else 0
 s+=f'<g transform="rotate({other:.2f} -59 -104)">'+path('M-61 -119 Q-86 -126 -94 -99 L-91 -66 L-72 -57 L-52 -91Z','url(#shell)')+ellipse(-82,-65,10,10,'#304b55')
 s+=path('M-82 -64 Q-106 -32 -90 7 L-69 13 L-72 -8 Q-79 -34 -65 -52Z','url(#red)')
 for k in range(3):s+=path(f'M{-88+k*7} 6 L{-85+k*7} {26-other*.45:.2f}',stroke='#d9e2dc',sw=4)
 s+='</g>'
 # Pigeon head with separate neck, visor, pupils and mechanical crest.
 s+=f'<g transform="rotate({head:.2f} -1 -165)">'+path('M-60 -221 C-62 -263 -32 -284 9 -277 C53 -271 65 -236 55 -204 C46 -180 10 -166 -24 -179 C-47 -188 -59 -203 -60 -221Z','url(#shell)')
 s+=path('M-37 -265 L-31 -295 L-13 -284 L-6 -272Z','url(#red)')+path('M-18 -273 L-5 -291 L10 -276Z','#f1eae1')
 s+=path('M-44 -241 Q0 -254 45 -233 L47 -207 Q0 -197 -43 -212Z','#1c303a')
 blink=phase in [48,49,50];eye_h=1.4 if blink else 7
 for ex in [-16,19]:
  s+=rect(ex-9+look*3,-228,17,eye_h*2,'#f1f6ed',4)+rect(ex-2+look*4,-225,4,max(1,eye_h*1.1),'#536e78',1)
 s+=path('M49 -217 L83 -201 L53 -188Z','url(#red)')+path('M53 -202 L79 -201 L54 -188Z','#9e3436')
 s+=ellipse(-53,-218,11,15,'#ef554c')+ellipse(-54,-218,4,6,'#f9efdf')+path('M-39 -194 Q-22 -182 -6 -183',stroke='#879c9f',sw=2)
 s+='</g></g>';return s
@lru_cache(maxsize=96)
def character(phase,typing=True,look=0):
 return raster(character_svg(phase,typing,look),'-180 -310 360 390',(504,546))
def bird(im,t,x,y,typing=True,look=0,scale=1):
 p=character(int(t*24)%72,typing,look)
 if scale!=1:p=p.resize((round(p.width*scale),round(p.height*scale)),Image.Resampling.LANCZOS)
 paste(im,p,x-p.width/2,y-310*1.4*scale)

def state(t):
 u=t-10;tab='Overview' if u<2.5 else 'Notes' if u<5 else 'Tasks' if u<8 else 'Overview' if u<10 else 'Documents' if u<16 else 'Records'
 return dict(tab=tab,document='Prepared' if u<14 else 'Sent · demo',planned=0 if u<17 else 180)
def caret(im,end,t,color=RED):
 if int(t*5)%2:ImageDraw.Draw(im).line((end[0]+3,end[1],end[0]+3,end[1]+29),fill=color,width=2)
def pointer(im,x,y,click=False):
 d=ImageDraw.Draw(im);d.polygon([(x,y),(x+3,y+26),(x+10,y+18),(x+20,y+19)],fill=WHITE,outline='#12222b')
 if click:d.ellipse((x-16,y-16,x+16,y+16),outline=RED,width=2)
@lru_cache(maxsize=1)
def desktop():
 im=Image.new('RGB',(W,H),'#0c1118');d=ImageDraw.Draw(im)
 rounded(im,(64,48,1856,976),'#17212b',24,'#34444f',1)
 rounded(im,(65,49,1855,137),'#101922',24)
 # Brand mark and restrained app chrome.
 d.polygon([(102,83),(118,73),(135,83),(118,94)],fill=RED)
 text(im,(151,76),'ReRoute',32,WHITE,True);text(im,(310,85),'BRAND WORKSPACE',16,MUTED,True)
 rounded(im,(1554,76,1818,109),'#263632',16);d.ellipse((1571,88,1578,95),fill=GREEN)
 text(im,(1590,84),'SIMULATED WORKSPACE',15,GREEN,True)
 rounded(im,(86,161,253,951),'#111a23',16)
 for j,label in enumerate(['Overview','Listings','Inventory','Shipments','Activity']):
  yy=200+j*64
  if j==0:rounded(im,(98,yy-12,241,yy+28),'#29343e',9)
  d.rounded_rectangle((110,yy,122,yy+12),3,outline=RED if j==0 else '#6d8291',width=2)
  text(im,(135,yy-1),label,19,WHITE if j==0 else MUTED,j==0)
 text(im,(291,170),'Everyday Essential',33,WHITE,True)
 text(im,(292,214),'SKU-001  /  Marketplace operations',19,MUTED)
 text(im,(1804,181),'ONE REQUEST. CONNECTED WORK.',15,MUTED,True,'rt')
 d.line((291,255,1814,255),fill=LINE,width=1)
 return im

def curve_points(a,b,c,n=48):
 return [((1-q)**2*a[0]+2*(1-q)*q*b[0]+q*q*c[0],(1-q)**2*a[1]+2*(1-q)*q*b[1]+q*q*c[1]) for q in [i/n for i in range(n+1)]]
def transfer(im,t,start,a,b,c):
 q=(t-start)/.9
 if not 0<=q<=1:return
 pts=curve_points(a,b,c);d=ImageDraw.Draw(im)
 d.line(pts,fill='#56736f',width=2)
 k=min(48,round(ease(q)*48));x,y=pts[k]
 rounded(im,(x-22,y-27,x+22,y+27),PAPER,6)
 for j in range(3):d.line((x-12,y-10+j*9,x+10,y-10+j*9),fill='#6a858a',width=2)

def work_card(u,tab):
 p=Image.new('RGBA',(382,510));panel(p,(0,0,381,504),PAPER,18)
 text(p,(27,27),{'Overview':'Inventory brief','Notes':'Restock note','Tasks':'Prepared work','Documents':'Shipment brief','Records':'SKU record'}[tab],27,INK,True)
 text(p,(27,69),'SKU-001 · Brand Ops',17,'#687c7f');ImageDraw.Draw(p).line((27,108,354,108),fill='#d8ded8',width=1)
 if tab=='Overview':
  for j,(a,b) in enumerate([('4-week demand','240'),('On hand','90'),('Inbound','30'),('Safety stock','60')]):
   yy=134+j*58;text(p,(27,yy),a,21,'#687c7f');text(p,(352,yy-3),b,29,INK,True,'rt')
  rounded(p,(23,385,359,475),'#dbe7dd',12);text(p,(41,400),'RECOMMENDED RESTOCK',15,'#4a7060',True);text(p,(41,430),'180 units',34,'#2a5040',True)
 elif tab=='Notes':
  note='Forecast: 240 units.\n\n90 on hand + 30 inbound.\nKeep 60 as safety stock.\n\nPrepare 180 units for review.'
  visible=note[:int(len(note)*ease((u-2.55)/1.65))]
  for j,line in enumerate(visible.split('\n')):text(p,(27,135+j*37),line,23,INK)
  text(p,(27,462),'Saving…' if u<4.4 else 'Saved to SKU-001',18,'#487760',True)
 elif tab=='Tasks':
  for j,(title,sub) in enumerate([('Review replenishment','180 units · Approval needed'),('Draft shipment brief','Brand Ops · Prepared'),('Prepare sample labels','Illustrative · Not for shipping')]):
   q=ease((u-5-j*.32)/.36)
   row=Image.new('RGBA',(336,98));rounded(row,(0,0,335,94),'#e5eae2',10)
   rounded(row,(14,20,31,37),'#ccd8cd',4)
   text(row,(45,17),title,21,INK,True);text(row,(45,53),sub,16,'#617d70')
   paste(p,row,23+round(18*(1-q)),131+j*112,q)
 elif tab=='Documents':
  rounded(p,(88,128,295,341),'#fff',8,'#d7ded8');text(p,(112,149),'SHIPMENT BRIEF',16,INK,True);text(p,(112,187),'SKU-001',27,INK,True)
  text(p,(112,229),'180 units',21,'#617880')
  for j in range(24):
   xx=114+j*6;ImageDraw.Draw(p).rectangle((xx,271,xx+(1 if j%3 else 3),295),fill='#253a42')
  text(p,(192,314),'SAMPLE · NOT FOR SHIPPING',10,'#9a5750',True,'mt')
  text(p,(27,370),'Brand Ops / demo inbox',18,'#687c7f')
  sent=u>=14;rounded(p,(23,414,359,475),'#38644e' if sent else RED,12)
  text(p,(190,434),'Sent · demo' if sent else 'Send document →',23,WHITE,True,'mt')
 else:
  q=ease((u-17)/.65);units=round(180*q)
  text(p,(27,135),'PLANNED INVENTORY',16,'#687c7f',True);text(p,(27,169),str(units),64,INK,True)
  text(p,(27,261),'Document',18,'#687c7f');text(p,(27,294),'Shipment-brief.pdf',23,INK,True)
  text(p,(27,351),'Shipment status',18,'#687c7f');text(p,(27,384),'Prepared for review',23,INK,True)
  text(p,(27,461),'Changes saved' if u>=17.65 else 'Updating record…',18,'#487760',True)
 return p

def product(t):
 u=t-10;st=state(t);tab=st['tab'];im=desktop().copy();d=ImageDraw.Draw(im)
 names=['Overview','Notes','Tasks','Documents','Records'];centers=[443,738,1033,1328,1623]
 for j,name in enumerate(names):text(im,(centers[j],282),name,21,WHITE if name==tab else MUTED,name==tab,'mt')
 sel=names.index(tab);underline=centers[sel]
 for at,old,new in [(2.5,0,1),(5,1,2),(8,2,0),(10,0,3),(16,3,4)]:
  if at<=u<at+.42:underline=mix(centers[old],centers[new],ease((u-at)/.42))
 d.line((underline-65,322,underline+65,322),fill=RED,width=3)
 look=-1 if tab in ['Notes','Documents'] else 1 if tab in ['Tasks','Records'] else 0
 active=u<8 or 10.8<u<18
 bird(im,t,986,685,active,look,.84)
 # Work content moves only within its own surface; the desktop remains anchored.
 left=work_card(u,tab);opacity=ease((u-1.6)/.45)
 for at,prev in [(2.5,'Overview'),(5,'Notes'),(8,'Tasks'),(10,'Overview'),(16,'Documents')]:
  if at<=u<at+.32:
   q=ease((u-at)/.32);old=work_card(at-.001,prev);left=Image.blend(old,left,q)
 paste(im,left,292-round(18*(1-opacity)),352,opacity)
 # Persistent outcome tray provides continuity across tab changes.
 right=Image.new('RGBA',(449,510));panel(right,(0,0,448,504),'#202e38',18)
 text(right,(28,27),'Activity',27,WHITE,True);text(right,(28,69),'Linked to this conversation',18,MUTED)
 actions=[('Note saved',4.4),('3 tasks prepared',6),('Document sent · demo',14),('Record updated',17.65)]
 for j,(label,at) in enumerate(actions):
  yy=134+j*70;done=u>=at;working=at-1.1<=u<at
  d2=ImageDraw.Draw(right);d2.ellipse((30,yy+2,48,yy+20),fill=GREEN if done else '#425967')
  if done:d2.line((35,yy+11,39,yy+15,45,yy+7),fill='#19392f',width=2)
  elif working:d2.arc((26,yy-2,52,yy+24),-90,-90+int((u-(at-1.1))/1.1*350),fill=RED,width=2)
  text(right,(65,yy),label,22,WHITE if done else MUTED,done)
  if done and u<at+.65:
   q=ease((u-at)/.65);d2.rounded_rectangle((18,yy-13,430,yy+40),10,outline=('#679d82' if q<.8 else '#364e4d'),width=1)
 if u>=14:
  rounded(right,(25,431,424,480),'#2a463c',10);text(right,(45,447),'Shipment-brief.pdf received',18,GREEN,True)
 paste(im,right,1320+round(18*(1-opacity)),352,opacity)
 # Prompt is intentionally short enough to read while watching the work.
 panel(im,(710,742,1261,832),'#2b3a45',17)
 prompt='Review inventory and prepare a restock plan.' if u<10 else 'Send the brief. Update our inventory record.'
 cut=round(len(prompt)*ease((u-(0 if u<10 else 10))/.85));end=wrapped(im,(736,762),prompt[:cut],34,24,WHITE)
 if u<.9 or 10<u<10.9:caret(im,end,u,WHITE)
 answer='Saving a note and preparing 3 tasks.' if u<10 else 'Preparing your shipment brief…' if u<14 else 'Sent. Updating the SKU record…' if u<17.65 else '180 planned units. Record saved.'
 at=1 if u<10 else 10.8 if u<14 else 14 if u<17.65 else 17.65
 wrapped(im,(735,856),answer[:round(len(answer)*ease((u-at)/.65))],35,22,GREEN if u>=17.65 else MUTED)
 # Causal handoff: the same document moves from sender to the linked activity.
 transfer(im,u,14,(487,793),(982,418),(1525,803))
 if 17<=u<17.75:
  q=ease((u-17)/.75);d.rounded_rectangle((286,346,680,862),20,outline=GREEN,width=max(1,round(4*(1-q))))
 # Compact progress markers replace redundant status copy.
 for j,(label,at) in enumerate([('Understand',1),('Prepare',5),('Execute',14),('Confirm',17.65)]):
  x=744+j*126;done=u>=at
  d.ellipse((x,927,x+6,933),fill=GREEN if done else '#485760');text(im,(x+14,921),label,14,GREEN if done else MUTED)
 cx=underline;cy=296
 if 13.2<u<14.4:q=ease((u-13.2)/.35);cx=mix(1328,482,q);cy=mix(296,797,q)
 pointer(im,cx,cy,13.84<u<14.04)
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
 route=curve_points((553,410),(736,367),(966,588))+curve_points((966,588),(1190,365),(1466,436))[1:]
 d.line(route,fill='#506f70',width=3)
 end=round(ease((u-1.5)/2.2)*(len(route)-1))
 if end>1:d.line(route[:end+1],fill='#d2786b',width=4)
 q=((u-6)%3)/3 if u>=6 else 0
 if u>=6:
  at=min(len(route)-1,round(q*(len(route)-1)));x,y=route[at]
  rounded(im,(x-23,y-27,x+23,y+27),PAPER,6)
  for j in range(3):d.line((x-12,y-10+j*9,x+11,y-10+j*9),fill='#5b7d80',width=2)
  # Arrival pulse stays attached to the selected store.
  pulse=((u-6)%3)/3
  if pulse>.78:
   r=17+35*(pulse-.78)/.22;d.ellipse((1466-r,436-r,1466+r,436+r),outline=GREEN,width=2)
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
 for j,line in enumerate(['Let the brand','run the marketplace.']):
  q=ease((u-j*.14)/.65);layer=Image.new('RGBA',(1020,115));text(layer,(0,0),line,88,WHITE,True);paste(im,layer,120,298+j*99+20*(1-q),q)
 text(im,(124,541),'Then connect demand to local stores.',35,MUTED)
 bird(im,t,1500+110*(1-ease(u/.8)),835,u<3,-1,1.58)
 if u>=4:
  a=ease((u-4)/.45);badge=Image.new('RGBA',(297,49));rounded(badge,(0,0,296,48),'#42302e',24);text(badge,(147,11),'RAISING $3M',22,'#f5afa0',True,'mt');paste(im,badge,124,203+14*(1-a),a)
 if u>=7:
  q=ease((u-7)/.6);p=Image.new('RGBA',(928,95));panel(p,(0,0,927,87),RED,18);text(p,(463,24),'Explore listings & payouts ↓',37,WHITE,True,'mt');paste(im,p,120,695+20*(1-q),q)
 text(im,(124,867),'Marketplace autopilots for legacy brands.',29,WHITE)
 return im
CAPTIONS=[(0,3,'Brands can choose Amazon1P, exclusive resellers, or specialist agencies.'),(3,10,'ReRoute brings marketplace intelligence and execution directly to the brand.'),(10,14,'Ask ReRoute to review inventory and prepare the work.'),(14,20,'The agent writes notes and creates linked tasks.'),(20,24,'Prepare the shipment brief and sample labels.'),(24,30,'Send the document. Update the record. Keep the work connected.'),(30,33,'First, remove dependence on reseller operators.'),(33,37,'Next, connect participating stores into a retail fulfillment network.'),(37,40,'That is the orchestration layer ReRoute is building toward.'),(40,44,'Marketplace control first. Retail fulfillment next.'),(44,47,'ReRoute is raising $3 million to build that future.'),(47,50,'Learn how listings and marketplace payouts work below.')]
def scene(t):
 return reveal(t) if t<10 else product(t) if t<30 else routing(t) if t<40 else closing(t)

def frame(t):
 im=scene(t)
 for at in [3,10,30,40]:
  if at<=t<at+.32:
   im=Image.blend(scene(at-.001),im,ease((t-at)/.32));break
 d=ImageDraw.Draw(im);d.rectangle((0,994,W,H),fill='#0d131b')
 cap=next(c for a,z,c in CAPTIONS if a<=t<z)
 text(im,(960,1024),cap,27,'#dddeda',False,'mt')
 return im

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
