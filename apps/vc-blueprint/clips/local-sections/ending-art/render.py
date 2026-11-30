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
 t=phase/72*math.tau
 a=math.sin(t*9)*3 if typing else math.sin(t)*.3
 b=math.sin(t*9+2.3)*3 if typing else math.sin(t+1)*.3
 tilt=look*3+math.sin(t)*1.1
 blink=phase in [48,49,50]
 s='''<defs>
 <linearGradient id="shell" x1="0" y1="0" x2=".85" y2="1"><stop stop-color="#fffdf5"/><stop offset=".48" stop-color="#e9f0e9"/><stop offset="1" stop-color="#a3b9bb"/></linearGradient>
 <linearGradient id="red" x1="0" y1="0" x2=".9" y2="1"><stop stop-color="#ff8971"/><stop offset=".45" stop-color="#ee5149"/><stop offset="1" stop-color="#a72c3f"/></linearGradient>
 <linearGradient id="metal" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#829fa8"/><stop offset=".45" stop-color="#3c5969"/><stop offset="1" stop-color="#152e41"/></linearGradient>
 <linearGradient id="visor" x1="0" y1="0" x2=".5" y2="1"><stop stop-color="#2b4e60"/><stop offset="1" stop-color="#0b1c2e"/></linearGradient>
 </defs>'''
 s+=ellipse(0,54,125,10,'#030c18',.42)
 # Delicate inclined keyboard with separate rim and recessed key bed.
 s+=path('M-109 21 L105 21 L128 45 L-133 45Z','#759095')+path('M-108 24 H103 L121 42 H-125Z','#233d4e')+path('M-133 45 H128 V51 H-133Z','#122737')
 for row in range(3):
  for j in range(12):
   active=typing and (phase//2+row*4)%12==j
   s+=rect(-102+j*17-row*2,27+row*4.5,11,2.7,'#fc8e77' if active else '#6d8a91',.8)
 s+=path('M-29 40 H29',stroke='#b1c2bb',sw=2)
 # Planted avian legs, inset ankle pivots and three-toed mechanical feet.
 for x in [-32,32]:
  s+=path(f'M{x} -26 L{x-3} -1 L{x+2} 23',stroke='#223e50',sw=10)+path(f'M{x-1} -25 L{x-4} -1',stroke='#adc0ba',sw=3)
  s+=ellipse(x-3,-1,6,6,'#729396')+ellipse(x-3,-1,2,2,'#dbe5d9')
  s+=path(f'M{x-10} 22 H{x+13} L{x+22} 29 H{x-17}Z','url(#red)')
  for k in [-6,3,12]:s+=path(f'M{x+k} 24 l-2 5',stroke='#ff9d83',sw=1)
 # Tail fins and underbody are articulated plating, not a second object.
 s+=path('M-53 -106 Q-93 -115 -126 -147 L-119 -91 L-64 -47Z','url(#red)')+path('M-111 -124 L-96 -92',stroke='#ffad88',sw=2)
 s+=path('M-64 -128 C-68 -165 -35 -184 -5 -176 C42 -169 78 -127 76 -82 C75 -32 37 -9 -9 -13 C-57 -16 -78 -58 -72 -96Z','url(#metal)')
 s+=path('M-56 -132 C-41 -168 -8 -168 19 -155 C51 -140 65 -116 65 -79 C63 -42 37 -24 -2 -25 C-42 -26 -66 -61 -64 -96Z','url(#shell)')
 s+=path('M-10 -151 Q27 -146 48 -117 Q63 -91 46 -59 Q29 -36 -5 -39 Q-27 -70 -25 -100Z','url(#red)')
 s+=path('M-9 -145 Q17 -141 32 -125',stroke='#ffb29a',sw=2)
 s+=path('M-53 -111 Q-62 -82 -45 -57',stroke='#829fa3',sw=2)
 s+=rect(-19,-92,36,18,'#183a4d',5)+ellipse(-10,-83,2,2,'#fbebc5')+path('M-3 -83 h10',stroke='#f3b995',sw=1.8)
 for x in [-43,39]:s+=ellipse(x,-41,2,2,'#789798')
 # Short flexible neck links head and body; collar remains visible while looking.
 s+=path('M-29 -185 L-32 -151 Q-8 -136 19 -151 L16 -182Z','url(#metal)')
 for yy in [-171,-164,-157]:s+=path(f'M-24 {yy} Q-6 {yy+7} 12 {yy+1}',stroke='#8fa9a8',sw=2)
 # Two rounded feather-like wing shells end in paired key actuators.
 for side,tap in [(-1,a),(1,b)]:
  pivot=-50 if side<0 else 55
  s+=f'<g transform="rotate({side*tap:.2f} {pivot} -114)">'
  if side<0:
   s+=path('M-48 -128 Q-74 -140 -89 -111 Q-101 -88 -79 -62 L-57 -70 L-41 -105Z','url(#shell)')
   s+=path('M-81 -102 Q-92 -84 -76 -72',stroke='#a8bdba',sw=2)
   s+=ellipse(-76,-64,10,10,'url(#metal)')+ellipse(-76,-64,5,5,'#9bb5b2')
   s+=path('M-78 -59 Q-101 -22 -83 13 L-65 10 Q-79 -19 -63 -51Z','url(#red)')
   for k in range(3):s+=path(f'M{-80+k*6} 9 v{14+tap}',stroke='#dce7db',sw=3.5)
  else:
   s+=path('M48 -131 Q74 -145 91 -118 Q105 -92 85 -66 L63 -69 L44 -107Z','url(#shell)')
   s+=path('M81 -113 Q96 -92 82 -78',stroke='#9db6b4',sw=2)
   s+=ellipse(82,-65,10,10,'url(#metal)')+ellipse(82,-65,5,5,'#9bb5b2')
   s+=path('M85 -60 Q108 -25 91 12 L73 10 Q87 -22 69 -51Z','url(#red)')
   for k in range(3):s+=path(f'M{76+k*6} 9 v{14+tap}',stroke='#dce7db',sw=3.5)
  s+='</g>'
 # A continuous swept pigeon helmet, with a small mechanical crown and layered beak.
 s+=f'<g transform="rotate({tilt:.2f} -5 -170)">'
 s+=path('M-59 -214 C-67 -251 -49 -281 -12 -282 C28 -284 57 -259 60 -223 C63 -196 44 -176 15 -172 C-22 -166 -52 -181 -59 -214Z','url(#metal)')
 s+=path('M-55 -219 C-60 -252 -42 -276 -11 -277 C22 -278 48 -257 52 -228 C54 -207 41 -187 15 -182 C-16 -177 -46 -188 -55 -219Z','url(#shell)')
 s+=path('M-38 -260 Q-16 -277 6 -267',stroke='#fffdf3',sw=4)
 s+=path('M-28 -276 L-21 -299 L-4 -286 L13 -291 L20 -275Z','url(#red)')
 s+=path('M-14 -286 L-9 -293 L3 -283Z','#ffb49b')
 s+=path('M-42 -240 Q-3 -254 39 -235 L43 -211 Q2 -196 -41 -213Z','url(#visor)')
 s+=path('M-33 -237 Q-3 -247 25 -235',stroke='#456e7b',sw=1.4)
 # Eyes track the selected work surface and blink without disappearing as artifacts.
 for ex in [-17,17]:
  xx=ex+look*3
  if blink:s+=path(f'M{xx-5} -222 q6 3 12 0',stroke='#e8f7dc',sw=2.5)
  else:
   s+=rect(xx-7,-232,15,17,'#dff2da',5)+rect(xx-1+look,-229,4,11,'#1c465a',2)+ellipse(xx-3,-229,1.4,1.4,'#ffffff')
 s+=path('M47 -222 L77 -205 L48 -196Z','url(#red)')+path('M51 -209 L75 -205 L49 -198Z','#9f3240')+path('M51 -216 L66 -208',stroke='#ffb08e',sw=1.4)
 s+=ellipse(-52,-224,12,17,'url(#red)')+ellipse(-52,-224,7,11,'#8e3745')+ellipse(-52,-224,4,7,'#f9c0a0')
 s+=path('M-31 -197 Q-10 -184 11 -190',stroke='#8aa6aa',sw=2)
 s+='</g>'
 return s

@lru_cache(maxsize=96)
def character(phase,typing=True,look=0):
 return raster(character_svg(phase,typing,look),'-180 -310 360 390',(504,546))
@lru_cache(maxsize=8)
def character_large(phase,typing,look,width,height):
 return raster(character_svg(phase,typing,look),'-180 -310 360 390',(width,height))
def bird(im,t,x,y,typing=True,look=0,scale=1):
 phase=int(t*24)%72
 # Oversample final large artwork instead of enlarging a small cached bitmap.
 if scale>1.05:
  p=character_large(phase,typing,look,round(504*scale),round(546*scale))
 else:
  p=character(phase,typing,look)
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
  icons=['M2 10 L10 3 L18 10 V19 H3 V10 M8 19 V13 H13 V19','M3 3 H8 V8 H3Z M12 3 H17 V8 H12Z M3 12 H8 V17 H3Z M12 12 H17 V17 H12Z','M3 6 L10 2 L18 6 V16 L10 20 L3 16Z M3 6 L10 10 L18 6 M10 10 V20','M2 6 H12 V15 H2Z M12 9 H17 L20 12 V15 H12 M7 17 A2 2 0 1 1 3 17 A2 2 0 1 1 7 17 M18 17 A2 2 0 1 1 14 17 A2 2 0 1 1 18 17','M2 11 H6 L9 4 L12 18 L15 10 H20']
  paste(im,raster(path(icons[j],stroke=RED if j==0 else '#91a7ae',sw=1.5),'0 0 22 22',(22,22)),106,yy-5)
  text(im,(135,yy-1),label,19,WHITE if j==0 else MUTED,j==0)
 text(im,(291,170),'Everyday Essential',33,WHITE,True)
 text(im,(292,214),'SKU-001  /  Marketplace operations',19,MUTED)
 text(im,(1804,181),'ONE REQUEST. CONNECTED WORK.',15,MUTED,True,'rt')
 d.line((291,255,1814,255),fill=LINE,width=1)
 light='<defs><radialGradient id="ambient"><stop stop-color="#557a81" stop-opacity=".18"/><stop offset="1" stop-color="#17212b" stop-opacity="0"/></radialGradient></defs>'+ellipse(984,579,328,269,'url(#ambient)')
 paste(im,raster(light),0,0)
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
 c=['#df735f','#99af94','#d1a166','#8d9eb7','#ba8897'][kind%5]
 s=ellipse(0,119,164,15,'#07131f',.42)
 # Deep roof, fascia and projecting striped awning.
 s+=path('M-139 -60 L99 -74 L151 -42 L-87 -24Z','#cad3c0')+path('M99 -74 L151 -42 V100 L99 80Z','#536e73')
 s+=path('M-139 -60 L99 -74 V80 L-139 98Z','#dbe0cb')
 for j in range(5):
  yy=-36+j*28;s+=path(f'M-135 {yy} L95 {yy-14}',stroke='#c4cfbc',sw=.8)
 s+=path('M-139 -60 L99 -74 V-64 L-139 -50Z','#f3ead5')
 s+=path('M-128 -48 L88 -61 V-38 L-128 -25Z',c)
 # A brand-free glyph sign, composited as editable geometry.
 name=['LOCAL MARKET','HOME &amp; GARDEN','NEIGHBORHOOD CARE'][kind%3]
 s+=f'<text x="-108" y="-36" fill="#fff3d9" font-size="10" letter-spacing="1.2" font-family="DejaVu Sans" font-weight="bold" transform="rotate(-3 -108 -36)">{name}</text>'
 s+=path('M-131 -26 L103 -41 L117 -14 L-145 3Z',c)
 for j in range(10):s+=path(f'M{-129+j*24} -27 L{-117+j*24} -28 L{-131+j*24} 1 L{-143+j*24} 2Z','#f7edd5')
 s+=path('M-145 3 L117 -14 V-6 L-145 11Z','#b85f55')
 # Shopfront reveals lighted inventory through architectural mullions.
 s+=path('M-125 15 L85 2 V79 L-125 92Z','#1c3b4b')
 s+=path('M-120 20 L-43 15 V84 L-120 89Z','#729e9c')+path('M12 12 L79 8 V76 L12 81Z','#729e9c')
 s+=path('M-115 23 L-90 21 L-117 73Z','#a9c6b0')+path('M18 16 L43 14 L17 64Z','#a9c6b0')
 for yy in [45,68]:s+=path(f'M-120 {yy+4} L-45 {yy}',stroke='#355b61',sw=3)+path(f'M15 {yy-4} L79 {yy-8}',stroke='#355b61',sw=3)
 s+=path('M-36 14 L4 11 V85 L-36 88Z','#365b69')+path('M-30 20 L-2 18 V57 L-30 59Z','#91b6ab')+path('M-8 64 v10',stroke='#e7c78f',sw=2)
 # Different retail stock: bottles, produce and homeware.
 for row in range(2):
  for j in range(4):
   x=-111+j*16;y=37+row*23
   color=['#d9bd7c','#d17d64','#aabe89','#e5d7b2'][(j+kind)%4]
   if kind%3==0:
    s+=ellipse(x+4,y+3,5,5,color)+path(f'M{x+4} {y-2} v-3',stroke='#648c70',sw=1)
   elif kind%3==1:s+=path(f'M{x} {y-3} h10 l-2 12 h-6Z',color)+path(f'M{x+5} {y-4} v-9',stroke='#4c7c68',sw=2)+ellipse(x+8,y-10,4,2,'#648f73')
   else:s+=rect(x,y-6,8,15,color,1.5)+rect(x+2,y-10,4,5,'#eeddb7',.6)
 for j in range(3):s+=rect(23+j*17,31,10,13,'#dfbc7b',1.5)+rect(25+j*17,27,6,5,'#ede3bf',1)
 s+=path('M-145 96 L99 80 L112 87 L-134 106Z','#a0b6a5')
 # Planter and a recognizable human operator with hair, sleeves and hands.
 s+=path('M-164 70 h28 l-5 27 h-18Z','#a96050')
 for xx,yy in [(-154,55),(-144,53),(-150,42)]:s+=ellipse(xx,yy,9,12,'#6b9982')
 s+=path('M-151 50 v23',stroke='#507e6c',sw=2)
 s+=ellipse(60,40,9,11,'#d9a58b')+path('M51 38 Q50 24 62 28 Q72 28 70 37 L65 33Z','#493d3e')
 s+=path('M49 53 Q60 47 71 53 L76 77 L45 80Z',c)+path('M52 78 v18 M66 78 v17',stroke='#233b4a',sw=4)
 s+=path('M48 58 L42 73 M71 58 L78 71',stroke='#d9a58b',sw=4)
 s+=path('M75 71 l11 -1 v15 l-12 1Z','#b9956b')+path('M78 71 q3 -8 5 0',stroke='#d4b98f',sw=1.5)
 # Side-wall loading door and practical lamp distinguish a retail fulfillment node.
 s+=path('M112 11 L137 26 V74 L112 61Z','#3c5a66')+path('M115 17 L133 28 V66 L115 57Z','#6d8b8c')
 s+=ellipse(119,-6,4,3,'#f1d9a3')
 return raster(s,'-180 -110 380 270',(456,324))

@lru_cache(maxsize=1)
def city():
 sky='''<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#111d31"/><stop offset=".55" stop-color="#273f4b"/><stop offset="1" stop-color="#344f51"/></linearGradient></defs>'''+rect(0,0,W,H,'url(#sky)')
 # Perspective streets, quiet windows and architectural setbacks establish depth.
 for j in range(11):
  x=j*205-80;top=[93,40,115,65][j%4];height=300-top
  sky+=rect(x,top,156,height,'#203644',6)+path(f'M{x+156} {top} l23 13 v{height-13} h-23Z','#1a2f40')
  sky+=rect(x+13,top+14,130,4,'#405a62',1)
  for yy in range(top+38,275,39):
   for xx in range(x+19,x+137,30):
    sky+=rect(xx,yy,10,14,'#718d87' if (xx//30+yy//39)%4==0 else '#35535f',1)
 sky+=path('M0 310 Q960 292 1920 306 V1080 H0Z','#1c303e')
 sky+=path('M0 640 L1920 401 V619 L0 857Z','#2c4550')
 sky+=path('M0 626 L1920 389 V402 L0 642Z','#58716c')+path('M0 844 L1920 607 V620 L0 857Z','#58716c')
 for j in range(16):
  x=j*140;y=750-x*.124;sky+=path(f'M{x} {y} l49 -6',stroke='#83918a',sw=2)
 for x in [300,940,1540]:sky+=path(f'M{x} 416 l142 664',stroke='#405d60',sw=2)
 im=raster(sky).convert('RGB')
 for j,(x,y) in enumerate([(180,255),(1360,246),(1371,613)]):paste(im,shop(j),x,y)
 # Existing warehouse, with dock doors and setback roofline.
 ss=path('M0 75 L145 0 L330 25 V174 L0 178Z','#657f86')+path('M0 75 L145 0 L330 25 L184 97Z','#a7b6ad')+path('M184 97 L330 25 V174 L184 178Z','#486773')
 for j in range(3):
  xx=18+j*52;ss+=rect(xx,112,40,62,'#294858',2)
  for yy in range(119,171,9):ss+=path(f'M{xx+3} {yy} h34',stroke='#5f7a7f',sw=1)
 ss+=path('M11 105 H165',stroke='#c2b385',sw=4)+path('M195 117 L317 59',stroke='#6d8584',sw=2)
 paste(im,raster(ss,'-15 -15 365 220',(365,220)),277,698)
 return im

@lru_cache(maxsize=32)
def route_art(progress):
 route=curve_points((553,410),(736,367),(966,588))+curve_points((966,588),(1190,365),(1466,436))[1:]
 length=sum(math.hypot(b[0]-a[0],b[1]-a[1]) for a,b in zip(route,route[1:]))
 shape='M553 410 Q736 367 966 588 Q1190 365 1466 436'
 art=path(shape,stroke='#506f70',sw=3)
 if progress:
  art+=f'<path d="{shape}" fill="none" stroke="#d2786b" stroke-width="4" stroke-linecap="round" stroke-dasharray="{length} {length}" stroke-dashoffset="{length*(1-progress/60)}"/>'
 return raster(art,'500 350 1040 280',(1040,280))

def routing(t):
 u=t-30;im=city().copy();d=ImageDraw.Draw(im)
 text(im,(96,72),'Marketplace control first.',49,WHITE,True);text(im,(96,133),'Retail fulfillment next.',49,WHITE,True)
 rounded(im,(1520,78,1810,126),'#52312e',24);text(im,(1665,91),'FUTURE VISION',20,'#f1b2a6',True,'mt')
 # Route lines sit behind the illustrated operating nodes and never cross their labels.
 points=[(553,410),(966,588),(1466,436)]
 route=curve_points((553,410),(736,367),(966,588))+curve_points((966,588),(1190,365),(1466,436))[1:]
 paste(im,route_art(round(ease((u-1.5)/2.2)*60)),500,350)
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
    if k%48==0:
     import resource
     print(json.dumps({'frame':k,'total':duration*24,'elapsed':round(time.monotonic()-begin,1),'peak_rss_mb':round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,1),'large_cache':str(character_large.cache_info())}),flush=True)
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
