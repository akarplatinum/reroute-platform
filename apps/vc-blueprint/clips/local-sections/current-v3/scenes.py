"""ReRoute v3: native local scenes. No provider calls or learned style transfer."""
from pathlib import Path
from functools import lru_cache
import importlib.util,sys,math,subprocess,json,time
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parent;B=R.parent
sys.path.insert(0,str(B/'listing-performance'))
import render as L
A=L.u
sp=importlib.util.spec_from_file_location('opening',B/'opening-motion/render.py');O=importlib.util.module_from_spec(sp);sp.loader.exec_module(O)
W,H=1920,1080;NAVY=L.NAVY;PAPER=L.PAPER;GREEN=L.GREEN;GOLD=L.GOLD;RED=L.RED;INK=L.INK
T=A.text;E=A.ease

def base(title,kicker='ReRoute · local animation cut'):
 im=Image.new('RGB',(W,H),NAVY);T(im,(80,35),kicker.upper(),20,'#a7beb2',True);T(im,(80,91),title,43,PAPER,True);return im

def card(im,box,fill=PAPER):A.rounded(im,box,fill,18)
def bird(im,i,x,y,scale=1,face=1,look=1):
 if scale<=.01:return
 p=L.actor(i,look,False,face,0)
 if scale!=1:p=p.resize((round(p.width*scale),round(p.height*scale)),Image.Resampling.LANCZOS)
 A.paste(im,p,x-p.width/2,y-p.height)

@lru_cache(maxsize=2)
def grandma(face=1):
 s=L.bird_art(0,0,False,face,0)
 # Recolour the existing quail; preserve the approved eye/face/crest geometry.
 for c,to in [('#91aa91','#a7a4b3'),('#6b8f80','#858397')]:s=s.replace(c,to)
 glasses='<g fill="none" stroke="#344351" stroke-width="2.4"><circle cx="9" cy="-150" r="13"/><circle cx="36" cy="-150" r="13"/><path d="M22 -150 h1 M-4 -150 h-10"/></g>'
 cardigan='<path d="M-47 -94 Q-10 -72 35 -91 L49 -28 Q-5 -4 -63 -31Z" fill="#93869f"/><path d="M-3 -78 v57" stroke="#d9c9d2" stroke-width="2"/><g fill="#e5d6bd"><circle cx="-3" cy="-64" r="3"/><circle cx="-3" cy="-49" r="3"/><circle cx="-3" cy="-34" r="3"/></g>'
 s=s.replace('</g>',glasses+cardigan+'</g>',1)
 return A.raster(s,'-120 -235 240 260',(486,527))

def outsource(t):
 im=base('A small channel. A very long checklist.','Why brands delegated');d=ImageDraw.Draw(im)
 if t<3.0:
  card(im,(110,220,1810,875));T(im,(175,263),'NOW: U.S. RETAIL',29,INK,True)
  d.rounded_rectangle((175,371,1745,497),16,fill='#cbd5c5')
  d.rounded_rectangle((175,371,175+round(1570*.171),497),16,fill=GREEN)
  T(im,(175,544),'17.1% e-commerce',47,INK,True)
  T(im,(175,625),'Marketplaces are a subset of online commerce.',28,L.MUTED)
  T(im,(175,790),'U.S. Census · Q2 2026 · seasonally adjusted retail share',21,L.MUTED)
 else:
  card(im,(100,218,1190,915));T(im,(150,257),'REWIND: EARLY MARKETPLACES',27,INK,True)
  O.draw_person(im,t,300,849,1.25,0,'think',look=1)
  A.rounded(im,(485,344,1120,441),'#d6dfce',10);T(im,(515,373),'Set up marketplace sales',30,INK,True)
  q=E((t-3.5)/1.6);height=round(385*q)
  layer=Image.new('RGB',(635,385),'#eee8d5')
  for j,s in enumerate(['Create product offers','Set prices','Plan inventory','Arrange fulfillment','Handle returns']):
   T(layer,(27,24+j*67),'□  '+s,26,INK)
  if height:im.paste(layer.crop((0,0,635,height)),(485,448))
  bird(im,0,1480,859,1.36,face=-1,look=-1)
  T(im,(1460,288),'“I can handle it.”',30,PAPER,True,'mt')
  if t>6:
   q=E((t-6)/1);x=1000+q*275;y=520+q*70
   d.polygon([(x-70,y),(x+70,y),(x+91,y+70),(x-90,y+70)],fill='#718f88');d.rounded_rectangle((x-70,y-97,x+70,y),6,fill='#d7d8ba',outline=INK,width=5)
   T(im,(1465,920),'Helpful reseller',24,GOLD,True,'mt')
 return im

def fake(t):
 im=base('Same product page. A different kind of abuse.','Counterfeit stock');d=ImageDraw.Draw(im)
 card(im,(110,240,1220,907));O.bottle(im,380,715,1.7);O.bottle(im,880,715,1.7)
 T(im,(380,770),'Genuine product',30,INK,True,'mt');T(im,(880,770),'Counterfeit product',30,'#a55349',True,'mt')
 q=E((t-.6)/.3);d.line((808,373,955,616),fill=RED,width=round(12*q)+1);d.line((955,373,808,616),fill=RED,width=round(12*q)+1)
 bird(im,4,1530,865,1.6,-1,-1);T(im,(1530,902),'Separate counterfeit seller',24,PAPER,True,'mt')
 return im

def pricewar(t):
 im=base('The race can cross below break-even.','Illustrative pricing tactic · not a measured prevalence claim');d=ImageDraw.Draw(im)
 card(im,(95,210,1270,893));card(im,(1310,210,1825,893))
 y=lambda p:780-(p-24)*42
 for price,label,col in [(35,'MSRP stays $35',GREEN),(30,'$30 contribution break-even','#b4864c')]:
  for x in range(168,1210,20):d.line((x,y(price),x+10,y(price)),fill=col,width=2)
  T(im,(175,y(price)-36),label,23,col,True)
 d.rectangle((166,y(30)+3,1213,781),fill='#f0d9ce')
 times=[0,1.25,3.0,4.8];prices=[35,32,29,26];xs=[190,500,810,1120]
 current=0;live_price=35.0
 for j in range(1,4):
  q=E((t-times[j])/.52)
  if q<=0:break
  x=xs[j-1]+(xs[j]-xs[j-1])*q;yy=y(prices[j-1])+(y(prices[j])-y(prices[j-1]))*q
  d.line((xs[j-1],y(prices[j-1]),x,yy),fill=RED,width=8);d.ellipse((x-8,yy-8,x+8,yy+8),fill=RED)
  live_price=prices[j-1]+(prices[j]-prices[j-1])*q
  if q==1:current=j
 price=live_price;margin=price-30
 T(im,(1360,260),'REPRICE OFFER',25,INK,True);T(im,(1360,324),f'${price:.2f}',75,INK,True)
 T(im,(1360,446),'Unit contribution',26,L.MUTED)
 T(im,(1360,502),f'{"+" if margin>0 else "−"}${abs(margin):.2f}',63,GREEN if margin>0 else '#aa4e48',True)
 T(im,(1360,600),'Inventory: $20',24,INK);T(im,(1360,642),'Channel costs: $10',24,INK)
 bird(im,1,1555,856,.49,1,-1)
 if t>6.25:
  A.rounded(im,(174,815,1194,869),'#e8ddd0',9);T(im,(207,829),'A rival withdraws its offer. The listing remains.',24,INK,True)
 T(im,(100,937),'Assumed unit costs. Contribution before overhead and taxes. No seller is automatically banned.',20,'#b6c2b7')
 return im

def founder(t):
 im=base('We learned this from the reseller side.','Past · Invidica · founder-provided account');d=ImageDraw.Draw(im)
 if t<11:
  card(im,(110,232,1810,888));T(im,(165,277),'ONE EXISTING PRODUCT LISTING',28,INK,True)
  T(im,(165,336),'Existing demand · reseller participation changes who captures it',25,L.MUTED)
  q=E((t-1)/7);fraction=.13+.52*q
  d.rounded_rectangle((170,436,1750,547),12,fill='#c5cebd');d.rounded_rectangle((170,436,170+round(1580*fraction),547),12,fill=GREEN)
  T(im,(170,574),'Invidica-enabled sellers',24,GREEN,True);T(im,(1750,574),'Other sellers',24,L.MUTED,True,'rt')
  for j in range(4):
   arrive=1.2+j*1.9
   if t>=arrive:
    r=E((t-arrive)/.4);bird(im,0 if j%2==0 else 1,420+j*355,818, .62*r,1,-1)
  T(im,(165,838),'Strategy illustration · no historical market-share percentages shown',20,L.MUTED)
 else:
  card(im,(100,235,1815,910));p=grandma();A.paste(im,p,210,340)
  T(im,(450,815),'A real reseller. Somebody’s grandmother.',27,INK,True,'mt')
  # Email confusion is an operating-fluency joke, not visual impairment.
  A.rounded(im,(850,314,1725,697),'#dbe2d2',16)
  T(im,(900,355),'EMAIL',27,L.MUTED,True)
  d.rounded_rectangle((930,438,1110,568),10,fill='#f4eedb',outline='#71877c',width=4);d.line((932,440,1020,510,1108,440),fill='#71877c',width=4)
  T(im,(1180,458),'Where did it go?',30,INK,True)
  if 11<t<17.5:T(im,(705,367),'?',80,'#ae7763',True)
  if 12<t<16:
   cx=1040+math.sin(t*1.8)*85;cy=554+math.sin(t*.9)*30
   d.polygon([(cx,cy),(cx+5,cy+24),(cx+12,cy+16),(cx+24,cy+14)],fill=INK)
  if t>16:
   q=E((t-16)/.3);A.rounded(im,(860,727,1715,827),'#a8c8ae',13);T(im,(900,756),'ORDER RECEIVED · via marketplace',29,INK,True)
  if t>20:
   # The realization is who should have access, not that age is funny.
   d.rectangle((0,170,1920,994),fill=NAVY)
   O.draw_person(im,t,445,870,1.6,0,'idle',look=1)
   A.paste(im,grandma(),1215,340)
   T(im,(960,255),'The brand should have',49,PAPER,True,'mt');T(im,(960,320),'that capability directly.',49,GOLD,True,'mt')
   T(im,(445,920),'BRAND',25,PAPER,True,'mt');T(im,(1460,920),'RESELLER',25,PAPER,True,'mt')
 return im

def brand(t):
 im=base('Now put the brand in the seller’s seat.','Now · ReRoute · illustrative product flow');d=ImageDraw.Draw(im)
 O.draw_person(im,t,330,875,1.6,0,'idle',look=1)
 card(im,(600,230,1810,908));T(im,(650,277),'ACCOUNT OWNER: THE BRAND',35,INK,True)
 O.bottle(im,825,675,1.4)
 for j,s in enumerate(['Sold by: Everyday Essential (brand)','Brand-owned inventory','Brand receives marketplace proceeds']):T(im,(1020,400+j*90),s,25,INK,True)
 A.rounded(im,(659,760,1747,847),'#d2dfd0',12);T(im,(700,786),'ReRoute prepares and coordinates the work.',28,INK,True)
 # Fixed expressive pose avoids meaningless continuous typing before the request.
 p=A.character(12,False,-1).resize((353,382),Image.Resampling.LANCZOS);A.paste(im,p,445,534)
 T(im,(330,928),'THE BRAND IS THE USER',24,GOLD,True,'mt')
 return im

def retail(t):
 if t<2.4:
  im=O.exterior(5.0);d=ImageDraw.Draw(im);A.rounded(im,(120,110,1010,231),PAPER,14);T(im,(150,136),'Online order → participating store',34,INK,True)
  if t>.8:A.rounded(im,(1250,110,1800,231),'#abc8ab',14);T(im,(1288,148),'Order accepted',31,INK,True)
 elif t<5.5:
  im=O.aisle().copy();v=t-2.4;q=E(v/.8)*(1-E((v-1.7)/.6));d=ImageDraw.Draw(im)
  O.draw_person(im,t,687,913,1.06,1,'reach',reach=q,look=1)
  if v>.65:
   d.rectangle((813,596,846,664),fill='#1d3441');hx=687+(45+34*q)*1.5*1.06;hy=913+(-73-44*q)*1.5*1.06;pick=E((v-.65)/.6);O.bottle(im,829+(hx-829)*pick,669+(hy+54-669)*pick,.37)
  T(im,(1260,295),'Pick the same SKU.',37,PAPER,True)
 elif t<9.6:
  im=base('Pick. Scan. Prepare the handoff.','Future vision · eligible participating stores');d=ImageDraw.Draw(im);v=t-5.5
  card(im,(105,240,1815,920));d.rounded_rectangle((210,727,1700,782),12,fill='#718b83')
  # Connected forearm and hand carry the product toward a fixed scan point.
  px=1190-E(v/.7)*310+E((v-1.2)/.4)*1050
  if v<1.7:
   d.line((1770,492,px+120,590,px+26,565),fill='#b77d64',width=31);d.ellipse((px+8,548,px+45,581),fill='#b77d64')
   O.bottle(im,px,725,1.1)
  d.rounded_rectangle((630,580,740,723),12,fill='#324f5b');d.ellipse((651,609,718,644),fill=GOLD)
  if .7<v<1.05:d.line((684,626,px,615),fill=RED,width=6)
  if v>1:T(im,(230,300),'SKU verified',34,GREEN,True)
  d.rounded_rectangle((1270,665,1620,750),12,fill='#3d5962')
  if v>1.7:
   q=E((v-1.7)/.7);h=round(180*q);d.rectangle((1300,665-h,1580,665),fill='#f6f1e1')
   if q>.75:
    T(im,(1325,508),'DEMO LABEL',20,INK,True)
    for k in range(35):d.rectangle((1325+k*6,555,1327+k*6,620),fill=INK)
 elif t<12:
  im=O.sky().copy();A.paste(im,O.facade(),0,0);d=ImageDraw.Draw(im);v=t-9.6
  T(im,(960,366),'THE NEIGHBORHOOD MARKET',47,O.CREAM,True,'mt')
  O.draw_person(im,t,850,850,.95,1,'reach',reach=E(v/.7),look=1)
  x=1180+E((v-1)/1.2)*180;O.draw_person(im,t,x,855,.95,2,'walk' if v>1 else 'idle',look=-1,face=-1)
  q=E((v-.6)/.5);worker_hand=850+(45+34*E(v/.7))*1.5*.95;courier_hand=x-34*1.5*.95
  bagx=worker_hand+(courier_hand-worker_hand)*q-37
  hand_y=850+(-73-44*E(v/.7))*1.5*.95
  bagtop=hand_y+10+(855-80*1.5*.95+10-hand_y)*q
  d.rounded_rectangle((bagx,bagtop,bagx+75,bagtop+98),8,fill='#baa580');d.arc((bagx+17,bagtop-23,bagx+58,bagtop+20),180,360,fill=PAPER,width=5)
  T(im,(960,130),'Ready for carrier handoff',38,PAPER,True,'mt')
 T(im,(1810,39),'FUTURE VISION',23,GOLD,True,'rt')
 return im

SCENES={'outsource':(outsource,8),'counterfeit':(fake,3),'pricewar':(pricewar,8),'invidica':(founder,25),'brand':(brand,7),'retail':(retail,12)}
def render(name):
 fn,duration=SCENES[name];out=R/(name+'.mp4');start=time.monotonic()
 proc=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','24','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','18','-threads','1','-pix_fmt','yuv420p',str(out)],stdin=subprocess.PIPE)
 for k in range(duration*24):
  im=fn(k/24);proc.stdin.write(im.convert('RGB').tobytes())
  if k%96==0:print(name,k,'/',duration*24,round(time.monotonic()-start,1),flush=True)
 proc.stdin.close();assert proc.wait()==0
 print('COMPLETE',name,flush=True)
if __name__=='__main__':
 if '--stills' in sys.argv:
  for name,(fn,duration) in SCENES.items():
   for t in [duration*.25,duration*.7,duration-.2]:fn(t).save(R/f'{name}-{t:.1f}.png')
 else:
  for name in sys.argv[1:]:render(name)
