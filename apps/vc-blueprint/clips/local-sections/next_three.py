"""Original local animation. Cached vector layers, live compositing, 24fps; offline only."""
from pathlib import Path
from functools import lru_cache
import importlib.util,io,math,json,subprocess,time,wave,hashlib,argparse
import cairosvg
from PIL import Image,ImageDraw,ImageFont
import numpy as np
R=Path(__file__).parent
sp=importlib.util.spec_from_file_location('intro',R/'section-01-market-context/render.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
r,tx,pa,el=a.rect,a.txt,a.path,a.ellipse
FPS=24;DURATION=24
NAMES={0:'Quail Supply',1:'Quick Flip',3:'Night Market',4:'Fake Outlet'}
OFFER_SOURCES={0:'Wholesale stock',1:'Retail clearance',3:'Stolen inventory',4:'Counterfeit product'}
PRICES={0:35,1:33,3:30,4:29};XS={0:205,1:490,3:780,4:1070};ARR={0:5,1:8,3:11,4:14}
CAPTIONS={
3:[(0,6,'Some sellers sourced legitimate discounts and spotted existing demand.'),(6,12,'Bad actors could exploit marketplace visibility too.'),(12,19,'Stolen inventory can become an online offer. Retailers bear the damage.'),(19,24,'Stolen stock and fake products can be offered on the same product page.')],
4:[(0,5,'The brand is on the product. The selected seller receives the payout.'),(5,10,'The brand was paid upstream; resellers operate the competing offers.'),(10,15,'Legitimate stock, stolen inventory, and counterfeits appear as competing offers.'),(15,20,'The product page stays the same. The seller receiving each order can change.'),(20,24,'One listing. Competing sellers. Then—the stare-off.')],
5:[(0,6,'More sellers—including retailers going online—compete on the same listing.'),(6,12,'Online prices fall. The seller receives the payout; the brand was paid wholesale.'),(12,18,'Compare routes at the same selling price: the brand can operate its own offer.'),(18,24,'Its brand. Another seller’s decisions. Pressure on its retail channel.')]
}
TITLES={3:'Sourcing, theft and counterfeit abuse',4:'One product page. Competing offers.',5:'Follow the money. See the consequences.'}
def svg(s):return '<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">'+s+'</svg>'
def raster(s):return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg(s).encode()))).convert('RGB')
@lru_cache(maxsize=160)
def sprite(i,phase,face,look,scale):
 art=a.rig.bird(i,phase/8,0,0,1,face,look,.6)
 data='<svg xmlns="http://www.w3.org/2000/svg" viewBox="-120 -235 240 260">'+art+'</svg>'
 return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=data.encode(),output_width=round(240*scale),output_height=round(260*scale)))).convert('RGBA')
def bird(im,i,t,x,y,scale=1,face=1,look=0,alpha=1):
 p=sprite(i,int(t*8)%16,face,look,scale)
 if alpha<1:p=p.copy();p.putalpha(p.getchannel('A').point(lambda v:round(v*alpha)))
 bob=math.sin(t*2.3+i)*1.8
 im.paste(p,(round(x-120*scale),round(y-235*scale+bob)),p)
@lru_cache(maxsize=10)
def font(size,bold=False):return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',size)
def text(im,xy,s,size=20,color=a.CREAM,bold=False,anchor='la'):
 ImageDraw.Draw(im).text(xy,s,font=font(size,bold),fill=color,anchor=anchor)
def coin(im,x,y):
 d=ImageDraw.Draw(im);d.ellipse((x-13,y-13,x+13,y+13),fill=a.GOLD);text(im,(x,y),'$',18,a.INK,True,'mm')
def reseller_proceeds(sale,cost,fees):return sale-cost-fees
def direct_uplift(wholesale,sale,cost):return ((sale-cost-wholesale)/wholesale,sale-cost-wholesale)
def seller_count(t):return sum(t>=v for v in ARR.values())
def base(title):return r(0,0,1280,720,a.BG)+a.stars()+tx(60,57,title,25,a.CREAM,700)
@lru_cache(maxsize=16)
def plate(section,scene):
 s=base({3:['LEGITIMATE SOURCING','VISIBILITY CAN BE ABUSED','THE DAMAGE HITS THE STORE','DIFFERENT INVENTORY. THE SAME PRODUCT PAGE.'],4:['ONE PAGE. ONE SELECTED OFFER.','INSIDE THE SHARED LISTING'],5:['WHERE THE MONEY GOES','THE BRAND CAN OPERATE DIRECTLY','THE EFFECT REACHES RETAIL']}[section][scene])
 if section==3:
  if scene==0:
   s+=r(530,122,670,412,'#eae1c8',12)+tx(567,171,'RETAIL CLEARANCE',27,a.INK,700)
   for j in range(5):s+=a.bottle(604+j*117,359,.67)
   s+=pa('M563 379 H1166',stroke='#6b8475',width=9)+tx(565,430,'Legitimate stock. A lower acquisition price.',20,a.INK)+tx(565,485,'Resellers still incur costs and inventory risk.',18,'#5c7269')
  elif scene==1:
   s+=r(530,133,665,391,'#344d52',12)+tx(565,180,'DEMAND / INVENTORY SIGNALS',24,a.CREAM,700)
   for j,lab in enumerate(['Demand estimate','Observed seller prices','Retail inventory signals']):s+=r(565,215+j*82,590,59,'#263b43',7)+tx(589,251+j*82,lab,21,a.CREAM)
   s+=tx(600,587,'TOOLS DO NOT MAKE THEFT LEGITIMATE.',20,a.CORAL,700)
  elif scene==2:
   s+=r(60,108,1160,468,'#31464d',12)+tx(100,156,'THE NEIGHBORHOOD STORE',24,a.CREAM,700)
   for row,y in enumerate([291,420]):
    for j in range(7):s+=a.bottle(130+j*136,y,.66)
    s+=r(88,y+3,935,11,'#9b9d85')
   s+=r(1052,185,114,341,'#607c74',6)+tx(1109,232,'EXIT',18,a.CREAM,700,'middle')
   s+=a.human(413,562,.8,0,shirt='#9a6a60')
  else:
   s+=r(487,117,723,450,'#ebe1c7',12)+tx(517,160,'ONE SHARED PRODUCT PAGE',24,a.INK,700)
   s+=a.bottle(558,278,.67)+tx(626,213,'Everyday Essential',25,a.INK,700)+tx(626,251,'Several sellers. One catalog entry.',18,'#567265')
   for j,(name,source,price) in enumerate([('Quail Supply','Wholesale stock','$35'),('Night Market','Stolen inventory','$30'),('Fake Outlet','Counterfeit product','$29')]):
    yy=300+j*70;s+=r(510,yy,675,60,'#d6d9c0',6)+tx(525,yy+25,name,18,a.INK,700)+tx(778,yy+25,source,17,'#a6574d' if j else '#456357')+tx(1160,yy+27,price,22,a.INK,700,'end')
   s+=tx(847,545,'Inventory sources are story overlays—not seller disclosures.',14,'#66796b',400,'middle')
 elif section==4:
  if scene==0:
   s+=r(82,103,1116,494,'#eee5d1',12)+r(108,164,302,309,'#d0d1b7',9)+a.bottle(258,428,1.5)
   s+=tx(457,166,'EVERYDAY ESSENTIAL',27,a.INK,700)+tx(457,202,'One product page · multiple possible sellers',20,'#5b7166')
   s+=r(456,240,690,128,'#c1cdb2',9)+tx(481,280,'Sold by: Quail Supply',24,a.INK,700)+tx(481,326,'$35.00',32,a.INK,700)+r(899,270,220,59,'#405d53',8)+tx(1009,307,'BUY THIS OFFER',18,a.CREAM,700,'middle')
   s+=tx(459,552,'Seller receives settlement after marketplace deductions.',19,a.INK)
  else:
   s+=r(60,91,1160,258,'#eee5d1',12)+a.bottle(140,278,.9)+tx(224,134,'EVERYDAY ESSENTIAL',25,a.INK,700)+tx(224,170,'ONE CATALOG PAGE · SEPARATE SELLER OFFERS',17,'#5b7166',700)
   s+=r(0,361,1280,305,'#faf7ef')+pa('M640 349 V370 M105 370 H1175',stroke='#9ba797',width=2)
   s+=tx(1180,644,'STORY OVERLAY · SOURCES / PRICES',12,'#687c70',400,'end')
 else:
  if scene==0:
   s+=tx(640,115,'ILLUSTRATIVE RESELLER TRANSACTION',18,'#b4c2b6',700,'middle')+pa('M130 534 H1170',stroke='#8ca298',width=2)
   # Bars use a common scale: the running balance after cost is $15, then $5.
   for x,label in [(160,'Customer pays'),(420,'Inventory cost'),(680,'Channel costs'),(940,'Remaining')]:s+=tx(x+70,581,label,17,a.CREAM,400,'middle')
   s+=tx(640,626,'Remaining is before overhead and taxes; channel costs are illustrative.',17,'#b6c4b8',400,'middle')
  elif scene==1:
   s+=tx(640,115,'ILLUSTRATIVE BRAND ECONOMICS · SAME $35 RETAIL SALE',17,'#b4c2b6',700,'middle')
   s+=r(96,151,504,380,'#ebe2ca',12)+r(680,151,504,380,'#dae3cb',12)
   s+=tx(348,197,'WHOLESALE ROUTE',23,a.INK,700,'middle')+tx(932,197,'BRAND-DIRECT ROUTE',23,a.INK,700,'middle')
   s+=tx(348,306,'$20',66,a.INK,700,'middle')+tx(348,352,'Net wholesale proceeds',20,a.INK,400,'middle')
   s+=tx(932,263,'$35 retail sale',22,a.INK,400,'middle')+tx(932,303,'− $11 channel costs',22,a.INK,400,'middle')+tx(932,389,'$24',66,'#3d6254',700,'middle')
   s+=tx(932,447,'Net channel proceeds',20,a.INK,400,'middle')+tx(640,575,'+$4 per unit = 20% higher proceeds in this modeled scenario',23,a.GOLD,700,'middle')
   s+=tx(640,625,'Channel costs include illustrative fulfillment, fees, returns and operations. Before identical product costs.',14,'#b4c2b6',400,'middle')
  else:
   s+=r(69,122,510,402,'#eee5d1',12)+tx(324,172,'LOCAL RETAIL',25,a.INK,700,'middle')+a.bottle(322,385,1.32)
   s+=r(699,122,510,402,'#eee5d1',12)+tx(954,172,'ONLINE OFFERS',25,a.INK,700,'middle')
   s+=tx(324,469,'Shelf price: $35',25,a.INK,700,'middle')+tx(640,577,'Competing offers can pressure margins and local-store competitiveness.',21,a.CREAM,400,'middle')
   s+=tx(640,620,'NEXT: GIVE THE BRAND THE INTELLIGENCE AND EXECUTION LAYER.',17,a.GOLD,700,'middle')
 return raster(s)
def scene_id(section,t):
 if section==3:return 0 if t<6 else 1 if t<12 else 2 if t<19 else 3
 if section==4:return 0 if t<5 else 1
 return 0 if t<12 else 1 if t<18 else 2

@lru_cache(maxsize=2)
def inventory_sprite(fake):
 art=a.bottle(0,0,.5)
 if fake:art+=pa('M-12 -45 L12 -20 M12 -45 L-12 -20',stroke='#a6574d',width=4)
 return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-25 -80 50 90">'+art+'</svg>').encode(),output_width=50,output_height=90))).convert('RGBA')
def glare_svg(i):
 # Change the actual eye silhouettes and clipping, rather than painting brows over round eyes.
 art=a.rig.bird(i,0,0,0,1,1,1,0)
 brows=''
 for eye,ex in enumerate([9,36]):
  ey=-150+(3 if i==1 and eye==1 else 0)
  upper_left=ey-5 if eye==0 else ey+1
  upper_right=ey+1 if eye==0 else ey-5
  shape=f'M{ex-10} {upper_left} L{ex+10} {upper_right} Q{ex+9} {ey+7} {ex} {ey+7} Q{ex-9} {ey+7} {ex-10} {upper_left}Z'
  old=f'<ellipse cx="{ex}" cy="{ey}" rx="10" ry="10.5" fill="{a.CREAM}"/>'
  new=f'<path class="glare-eye" d="{shape}" fill="{a.CREAM}"/>'
  assert old in art;art=art.replace(old,new)
  art=art.replace(f'<ellipse cx="{ex}" cy="{ey}" rx="10" ry="10.5"/>',f'<path d="{shape}"/>')
  brows+=f'<path class="glare-brow" d="M{ex-11} {upper_left-3} L{ex+11} {upper_right-3}" fill="none" stroke="#172630" stroke-width="3.6" stroke-linecap="round"/>'
 art=art.replace('</g>',brows+'</g>',1)
 return art
@lru_cache(maxsize=16)
def glare_sprite(i,face,scale):
 data='<svg xmlns="http://www.w3.org/2000/svg" viewBox="-120 -235 240 260"><g transform="scale('+str(face)+' 1)">'+glare_svg(i)+'</g></svg>'
 return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=data.encode(),output_width=round(240*scale),output_height=round(260*scale)))).convert('RGBA')
def glare_bird(im,i,t,x,y,scale,face):
 p=glare_sprite(i,face,scale);im.paste(p,(round(x-120*scale),round(y-235*scale+math.sin(t*1.6+i))),p)

def standoff(im,t):
 # Four animated portrait crops: pupils shift toward the adjacent opponent.
 u=t-20;d=ImageDraw.Draw(im);d.rectangle((0,359,1280,666),fill='#202b37')
 for j,i in enumerate([0,1,3,4]):
  if u<j*.13:continue
  panel=Image.new('RGB',(320,298),['#e7dfca','#d5dfcc','#ead3bd','#d8dde0'][j])
  face=1 if j%2==0 else -1;look=.75+.2*math.sin(u*3+j)
  # Close face framing replaces the wide lineup; slight push makes the reveal read.
  glare_bird(panel,i,t,160+math.sin(u*5+j)*2,471,round(2.3+min(.14,u*.035),2),face)
  pd=ImageDraw.Draw(panel)
  for k in range(5):pd.line((0,16+k*7,46-k*6,16+k*7),fill='#9a9a89',width=1)
  pd.rectangle((0,255,320,298),fill='#24333b');text(panel,(160,277),NAMES[i],18,a.CREAM,True,'mm')
  im.paste(panel,(j*320,368));d.line((j*320,368,j*320,665),fill='#24333b',width=5)
 d.rectangle((0,347,1280,367),fill='#172630')
 text(im,(640,357),'ONE LISTING  /  FOUR RIVALS',12,a.CREAM,True,'mm')

def frame(section,t):
 t=max(0,min(t,23.999))
 if section==5:
  from workflow_revision import economics_frame
  alt=economics_frame(t)
  if alt is not None:
   caption=next(c for b,e,c in CAPTIONS[section] if b<=t<e)
   ImageDraw.Draw(alt).rectangle((0,666,1280,720),fill='#121b26');text(alt,(640,695),caption,17,a.CREAM,False,'mm');return alt
 scene=scene_id(section,t);im=plate(section,scene).copy();d=ImageDraw.Draw(im)
 if section==3:
  if scene==0:
   bird(im,1,t,262,544,1.2,1,.6);coin(im,460,410+math.sin(t*2)*12)
  elif scene==1:
   bird(im,3,t,262,544,1.2,1,.6);d.line((570,478,570+int(a.ease((t-6)/5)*570),478),fill=a.CORAL,width=4)
   text(im,(262,583),'MASKED BAD ACTOR',18,a.CORAL,True,'mm')
  elif scene==2:
   u=t-12;x=610+a.ease(u/6)*455
   if u>1:
    for bx in [674,810]:d.rectangle((bx-22,329,bx+22,419),fill='#31464d')
   bird(im,3,t,x,558,1.03,1,.5)
   # Two bottles remain inventory props, always beside a complete visible bird.
   art='<g>'+a.bottle(0,0,.52)+a.bottle(44,0,.52)+'</g>'
   p=Image.open(io.BytesIO(cairosvg.svg2png(bytestring=('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-25 -80 100 90">'+art+'</svg>').encode(),output_width=100,output_height=90))).convert('RGBA')
   im.paste(p,(round(x+40),449),p)
   text(im,(640,610),'THEFT · AN ABUSE CASE',21,a.CORAL,True,'mm')
  else:
   bird(im,3,t,181,366,.85,1,.7);bird(im,4,t,312,571,.85,1,.7)
   q=(t-19)%2/2;coin(im,1090-700*q,399+91*q)
 elif section==4:
  if scene==0:
   bird(im,0,t,267,615,.61,1,.5)
   q=(t%2)/2;coin(im,1003-730*q,307+233*q-45*math.sin(q*math.pi))
  else:
   active=[i for i in ARR if t>=ARR[i]]
   text(im,(1157,134),f'{len(active)} OFFERS',18,a.INK,True,'ra')
   text(im,(224,329),'Wholesale was paid upstream. Marketplace payout follows the selected seller, after deductions.',11,a.INK)
   chosen=active[int(max(0,t-15)/2.2)%len(active)] if t<20 else -1
   for row,i in enumerate(active):
    yy=192+row*33;col='#c0cdb1' if i==chosen else '#faf7ef';d.rounded_rectangle((224,yy,1158,yy+29),5,fill=col)
    text(im,(242,yy+4),NAMES[i],16,a.INK,True);text(im,(620,yy+4),OFFER_SOURCES[i],15,'#5a6e64');text(im,(1126,yy+4),f'${PRICES[i]:.2f}',17,a.INK,True,'ra')
    elapsed=t-ARR[i];alpha=a.ease(elapsed/.25);x=XS[i];y=585-18*math.sin(min(1,elapsed/.6)*math.pi)
    if 0<elapsed<.8:
     q=elapsed/.8;rx=45+50*q;d.ellipse((x-rx,593-10,x+rx,603+10),outline=a.CORAL,width=3)
     for j in range(4):d.line((x-65+j*39,428-int(q*25),x-65+j*39,413-int(q*25)),fill=a.GOLD,width=3)
    face=1 if i in [0,1] else -1
    # Two opposing pairs actually look toward the rival, not toward the audience.
    look=.9 if t>20 else .3
    bird(im,i,t,x,y,.9,face,look,alpha)
    text(im,(x,626),f'{NAMES[i]} · ${PRICES[i]}',15,a.INK,True,'mm')
    if i in [3,4]:
     inv=inventory_sprite(i==4);im.paste(inv,(round(x-24),520),inv)
   if 15<t<20:
    q=((t-15)%2.2)/2.2;x=XS[chosen];coin(im,640+(x-640)*q,333+140*q)
    text(im,(640,401),'PAYOUT → SELECTED SELLER',16,'#526b5d',True,'mm')
   elif t>=20:standoff(im,t)
 else:
  if scene==0:
   scale=10;bottom=534;bars=[(160,0,35,a.SAGE,'$35'),(420,15,35,a.CORAL,'−$20'),(680,5,15,a.CORAL,'−$10'),(940,0,5,a.GOLD,'$5')]
   for j,(x,lo,hi,color,label) in enumerate(bars):
    q=a.ease((t-j*1.9)/1.2)
    if q>0:
     y0=bottom-hi*scale;y1=bottom-lo*scale;d.rounded_rectangle((x,round(y1-(y1-y0)*q),x+140,y1),4,fill=color)
     text(im,(x+70,y0-29),label,26,a.CREAM,True,'mm')
     if j<3:d.line((x+140,bottom-(hi if j==0 else lo)*scale, x+260,bottom-(hi if j==0 else lo)*scale),fill='#688376',width=1)
   coin(im,1180,140+15*math.sin(t*2))
  elif scene==1:
   # A subtle token transfer keeps the infographic live while values remain legible.
   q=(t-12)/6;coin(im,610+60*math.sin(q*math.pi),240+210*q)
  else:
   u=t-18
   for row,(label,price) in enumerate([('Quail Supply',35),('Quick Flip',33),('Night Market',30)]):
    yy=222+row*86;q=a.ease((u-row*.8)/1);d.rounded_rectangle((730,yy,1176,yy+64),7,fill='#d4d8bc')
    text(im,(753,yy+20),label,19,a.INK,True);text(im,(1154,yy+15),f'${35-round((35-price)*q)}',26,'#a6574d',True,'ra')
   coin(im,640,330+math.sin(t*2)*16)
 caption=next(c for b,e,c in CAPTIONS[section] if b<=t<e)
 d=ImageDraw.Draw(im);d.rectangle((0,666,1280,720),fill='#121b26');text(im,(640,695),caption,18,a.CREAM,False,'mm')
 return im

def sound(section):
 rate=24000;tt=np.arange(rate*24)/rate;audio=np.sin(2*np.pi*110*tt)*.0012
 for at in ([6,12,19] if section==3 else [1,3,8,11,14,16,18,20,20.3,20.6,20.9] if section==4 else [1,2.9,4.8,6.7,12,18]):
  n=int(.16*rate);ts=np.arange(n)/rate;i=int(at*rate);audio[i:i+n]+=.022*np.sin(2*np.pi*(440 if section!=4 else 660)*ts)*np.sin(np.pi*np.arange(n)/n)**2
 p=R/f'section-{section:02d}/effects.wav'
 with wave.open(str(p),'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(rate);f.writeframes((audio*32767).astype('<i2').tobytes())
 return p

def render(section):
 start=time.monotonic();folder=R/f'section-{section:02d}';folder.mkdir(exist_ok=True);target=folder/f'section-{section:02d}-local.mp4';audio=sound(section)
 cmd=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1280x720','-framerate','24','-i','pipe:0','-i',str(audio),'-c:v','libx264','-preset','veryfast','-crf','18','-threads','1','-pix_fmt','yuv420p','-c:a','aac','-b:a','96k','-movflags','+faststart',str(target)]
 with (folder/'encode.log').open('w') as log:
  p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=log)
  try:
   for k in range(576):
    p.stdin.write(frame(section,k/24).tobytes())
    if k%96==0:print(json.dumps({'section':section,'frame':k,'total':576,'elapsed':round(time.monotonic()-start,1)}),flush=True)
   p.stdin.close()
   if p.wait()!=0:raise RuntimeError('FFmpeg failed')
  except BaseException:p.kill();p.wait();raise
 manifest={'section':f'{section:02d}','title':TITLES[section],'duration_seconds':24,'fps':24,'dimensions':[1280,720],'render_seconds':round(time.monotonic()-start,2),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'higgsfield_calls':0,'network_calls':0,'mode':'cached original SVG layers with live local compositing','audio':'local effects; final narration not recorded','claims':'illustrative economics and fictional sellers; not real marketplace transaction data','creative_approval':'pending'}
 (folder/'manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps({'complete':str(target),'seconds':manifest['render_seconds']}),flush=True)
 plate.cache_clear();sprite.cache_clear()
def stills():
 for section in [3,4,5]:
  folder=R/f'section-{section:02d}';folder.mkdir(exist_ok=True)
  for t in [2.5,8.5,14.5,20.5,23.0]:frame(section,t).save(folder/f'scene-{t:04.1f}.png')
  plate.cache_clear();sprite.cache_clear()
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--stills',action='store_true');ap.add_argument('--sections',nargs='+',type=int,default=[3,4,5]);args=ap.parse_args()
 if args.stills:stills()
 else:
  for section in args.sections:render(section)
