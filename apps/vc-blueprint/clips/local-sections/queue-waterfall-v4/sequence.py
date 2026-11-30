"""One continuous queue and waterfall shot; original ReRoute vector cast."""
from pathlib import Path
from functools import lru_cache
import sys,math,re,subprocess,json,io,importlib.util,wave
from html import escape
import numpy as np
from PIL import Image
import cairosvg
R=Path(__file__).resolve().parent;B=R.parent
sys.path.insert(0,str(B/'listing-performance'));import render as L
A=L.u;E=A.ease
W,H,FPS,DURATION=1920,1080,24,20
NAVY=L.NAVY;PAPER=L.PAPER;INK=L.INK;GREEN=L.GREEN;RED=L.RED;GOLD=L.GOLD
CAST=[(0,'Quail Supply','Wholesale stock',-1,35),(1,'Quick Flip','Retail clearance',3.1,34),(3,'Night Market','Stolen stock',4.8,33),(4,'Fake Outlet','Counterfeit stock',6.5,32)]
def rect(x,y,w,h,c,rx=0):return A.rect(x,y,w,h,c,rx)
def path(d,c='none',stroke='none',sw=2):return A.path(d,c,stroke,sw)
def text(x,y,s,size=24,color=INK,anchor='start',bold=False):
 return f'<text x="{x:.2f}" y="{y:.2f}" fill="{color}" font-size="{size}" font-family="DejaVu Sans" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(str(s))}</text>'
def line(x1,y1,x2,y2,c,sw=2):return path(f'M{x1} {y1} L{x2} {y2}',stroke=c,sw=sw)
def price(t):
 stages=[(3.1,35,34),(4.8,34,33),(6.5,33,32),(9.4,32,29),(10.9,29,26)]
 p=35.
 for at,lo,hi in stages:
  if t<at:break
  p=lo+(hi-lo)*E((t-at)/.45)
 return p

def posed_bird(i,t,look,face,gesture,glare):
 # Existing identity and face; independently posed wings replace fixed resting arms.
 s=L.bird_art(i,look,False,face,round(glare*4)/4)
 s=re.sub(r'<g transform="rotate\([^\"]+ 56 -94\)"><path d="M49 -107.*?</g>','',s)
 breast=L.story.a.rig.PALETTES[i][1];base=L.story.a.rig.PALETTES[i][0]
 q=gesture
 # Continuous closed silhouettes, shoulder attached; far wing lands before near wing.
 near=path(f'M49 -108 C70 -117 {92-20*q} {-102-32*q} {83-38*q} {-83-42*q} Q{67-18*q} {-57-37*q} 50 -84Z',breast,base,1.8)
 far=path(f'M-57 -110 Q{-90-9*q} {-110-19*q} {-87-2*q} {-83-28*q} Q-76 -67 -61 -85Z',base,breast,1.4)
 s=s.replace('<path d="M-80 -70',far+'<path d="M-80 -70',1)
 s=s[:-8]+near+s[-8:]
 return s

def waterfall(t,p):
 s=rect(90,165,1740,397,PAPER,16)
 s+=text(132,206,'NEXT SALE · QUAIL SUPPLY · ILLUSTRATIVE UNIT COSTS',21,L.MUTED,bold=True)
 # Scale remains fixed throughout; deductions float from the preceding total.
 zero=452;unit=5.4;xs=[242,578,914,1250,1586];bw=154
 vals=[(0,p,'Sale price',p),(p-10,p,'Channel costs',-10),(0,p-10,'Seller payout',p-10),(p-30,p-10,'Inventory cost',-20),(min(0,p-30),max(0,p-30),'Contribution',p-30)]
 for j,(lo,hi,label,val) in enumerate(vals):
  q=E((t-12-j*.72)/.45)
  if q<=0:continue
  y0=zero-hi*unit;y1=zero-lo*unit;col=GREEN if j in [0,2] else RED if j in [1,3] or val<0 else GOLD
  if j: # Connector from previous running total; subtotal columns do not deduct twice.
   prev=[p,p-10,p-10,p-30][j-1];s+=line(xs[j-1]+bw/2,zero-prev*unit,xs[j]-bw/2,zero-prev*unit,'#94a194',2)
  h=max(3,(y1-y0)*q);s+=rect(xs[j]-bw/2,y1-h,bw,h,col,6)
  labelval=f'−${abs(val):.0f}' if val<0 else f'${val:.0f}'
  s+=text(xs[j],y0-14,labelval,29,col,'middle',True)
  s+=text(xs[j],521,label,22,INK,'middle',True)
 s+=line(143,zero,1726,zero,'#b6bdaf',2)
 s+=text(130,550,'Inventory was purchased upstream. Contribution is before overhead and taxes.',17,L.MUTED)
 return s

def frame_svg(t):
 p=price(t);s=rect(0,0,W,H,NAVY)
 title='The sale starts with one seller.' if t<3.1 else 'Same listing. More sellers chasing the order.' if t<9.4 else 'Undercutting shrinks what is left.' if t<17.4 else 'The price war reaches the retail shelf.'
 s+=text(82,63,title,37,PAPER,bold=True)
 s+=text(1830,108,'ILLUSTRATIVE TRANSACTION',18,'#adc0b3','end',True)
 if t<12:
  s+=rect(90,165,1740,397,PAPER,16)
  s+=L.story.a.bottle(235,424,1.1)
  s+=text(380,213,'EVERYDAY ESSENTIAL',27,INK,bold=True)
  s+=text(380,248,'One catalog entry · separate seller offers',21,L.MUTED)
  for j,(i,name,source,at,offer) in enumerate(CAST):
   if at>=0 and t<at:continue
   yy=300+j*54;value=offer if j!=0 or t<9.4 else p
   s+=rect(365,yy-28,1400,45,'#dce4d5' if j==0 and t<3.1 else '#e8e7d9',7)
   s+=text(388,yy,name,22,INK,bold=True)+text(820,yy,source,21,L.MUTED)+text(1728,yy,f'${value:.2f}',25,INK,'end',True)
  if t<3.1:s+=text(380,539,'SELLER PAYOUT AFTER $10 CHANNEL COSTS: $25',20,GREEN,bold=True)
  else:s+=text(380,539,'Displayed offers illustrate competition, not a marketplace ranking rule.',18,L.MUTED)
 else:s+=waterfall(t,p)
 # The same queue remains visible underneath the product page and the chart.
 s+=rect(0,584,W,410,'#f7f3e8')
 s+=line(135,914,1780,914,'#c6cebd',3)
 for j,(i,name,source,at,offer) in enumerate(CAST):
  age=t-at
  if at>=0 and age<0:continue
  x=345+j*414;y=876
  landing=0
  if at>=0 and age<.7:
   q=age/.7;landing=-65*(1-E(q/.6))+10*math.sin(q*math.pi*2)*(1-q)
   s+=f'<ellipse cx="{x}" cy="899" rx="{110*math.sin(math.pi*q)}" ry="{20*math.sin(math.pi*q)}" fill="none" stroke="{RED}" stroke-width="4"/>'
   for k in range(5):s+=line(x-72+k*36,650-q*52,x-72+k*36,675-q*52,GOLD,2)
  # Reactions have different causes and timings; no repeated idle wing waving.
  catch=math.sin(math.pi*min(1,max(0,(t-.55)/2.0))) if j==0 and t<2.55 else 0
  turn=E((t-(at+.38 if at>=0 else 3.2))/.3)
  glare=E((t-7.65-j*.08)/.38)*(1-E((t-9.1)/.2))
  gesture=catch if j==0 else .55*E((age-.28)/.2)*(1-E((age-.9)/.35))
  if t>9.4 and j==0:gesture=.9*E((t-9.4)/.2)*(1-E((t-11.8)/.3))
  if j==0 and 15.7<t<17.4:gesture=.8*E((t-15.7)/.3)*(1-E((t-16.9)/.3))
  face=1 if j<2 else -1;look=(1 if j<2 else -1)*turn
  # One glance, then hold eye contact; eyes are not allowed to drift independently.
  art=posed_bird(i,t,round(look*6)/6,face,round(gesture*12)/12,glare)
  crouch=7*math.sin(math.pi*min(1,max(0,age/.18))) if at>=0 and age<.18 else 0
  s+=f'<g transform="translate({x} {y+landing+crouch}) scale(1.27)">'+art+'</g>'
  s+=text(x,952,name,23,INK,'middle',True)
  if glare>.8:s+=line(x-42,671,x+48,664,'#b56b58',2)
 # One short settlement shower, with an explicit marketplace sender.
 if t<3.1:s+=rect(120,535,450,42,NAVY,9)+text(345,564,'Marketplace settlement',22,PAPER,'middle',True)
 # This represents one payout, not repeated orders.
 for k in range(5):
  q=(t-(.65+k*.18))/.85
  if 0<=q<=1:
   x=345+(k-2)*15+math.sin(q*math.pi)*16;y=580+(735-580)*q*q
   s+=f'<g transform="translate({x} {y}) rotate({-13+q*24})">'+rect(-19,-11,38,22,'#a8bc8b',3)+text(0,6,'$',16,INK,'middle',True)+'</g>'
 if 1.4<t<2.7:s+=text(345,607,'ONE PAYOUT · $25',21,GREEN,'middle',True)
 if 16.6<t<17.4:
  q=E((t-16.6)/.3);s+=rect(1180,183,round(540*q),50,RED,9)
  if q>.7:s+=text(1450,217,'−$4 · SELLER RECONSIDERS PRICE',21,PAPER,'middle',True)
 if t>=17.4:
  q=E((t-17.4)/.4)
  s+=rect(103,167,1714,395,PAPER,15)
  s+=text(165,226,'THE SAME PRODUCT. TWO PRICES.',27,INK,bold=True)
  s+=text(450,320,'RETAIL SHELF',24,L.MUTED,'middle',True)+text(450,415,'$35',77,INK,'middle',True)
  if t>17.95:
   yy=round(415+35*(1-E((t-17.95)/.35)));s+=text(1360,320,'ONLINE OFFER',24,L.MUTED,'middle',True)+text(1360,yy,'$26',77,RED,'middle',True)
  if t>18.7:s+=text(960,512,'The brand’s retail partners now compete with the online price.',25,INK,'middle')
 cap='The marketplace settles with the seller after fees.' if t<3.1 else 'Tools bring more sellers to the same product page.' if t<7.6 else 'The rivals size each other up.' if t<9.4 else 'Offers fall: $35 → $34 → $33 → $32 → $29 → $26.' if t<12 else '$26 sale − $10 channel costs = $16 payout; less $20 inventory = −$4 contribution.' if t<17.4 else 'The wholesale payment already happened. The next decision belongs to the brand.'
 s+=rect(0,994,W,86,'#101925')+text(960,1045,cap,25,PAPER,'middle')
 return '<svg xmlns="http://www.w3.org/2000/svg" width="1920" height="1080" viewBox="0 0 1920 1080">'+s+'</svg>'

def audio():
 spec=importlib.util.spec_from_file_location('sfx',B/'polished-1080/sound-design/build.py');fx=importlib.util.module_from_spec(spec);spec.loader.exec_module(fx)
 arr=np.zeros((DURATION*48000,2),np.float32)
 cues=[(.8,'paper',.18),(1.05,'paper',.15),(1.35,'paper',.15),(1.65,'paper',.15),(1.95,'confirm',.16),(3.1,'portal',.4),(4.8,'portal',.4),(6.5,'portal',.4),(7.7,'standoff',1),(9.4,'drop',.2),(10.9,'drop',.2),(11.1,'impact',.25)]+[(12+j*.72,'stamp',.12) for j in range(5)]+[(17.4,'swish',.35)]
 for at,kind,d in cues:
  signal=fx.synth(kind,d)*(.13 if kind!='impact' else .19);k=round(at*48000);arr[k:k+len(signal)]+=signal[:,None]*.707
 p=R/'queue-waterfall.wav'
 with wave.open(str(p),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(48000);w.writeframes((arr*32767).astype('<i2').tobytes())
 (R/'cues.json').write_text(json.dumps(cues));return p

def render():
 temp=R/'queue-picture.mp4';out=R/'queue-waterfall.mp4'
 proc=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','24','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','17','-threads','1','-pix_fmt','yuv420p',str(temp)],stdin=subprocess.PIPE)
 for k in range(DURATION*FPS):
  raw=cairosvg.svg2png(bytestring=frame_svg(k/FPS).encode());im=Image.open(io.BytesIO(raw)).convert('RGB');proc.stdin.write(im.tobytes())
  if k%96==0:print('queue-waterfall',k,'/',DURATION*FPS,flush=True)
 proc.stdin.close();assert proc.wait()==0
 subprocess.run(['ffmpeg','-v','error','-y','-i',str(temp),'-i',str(audio()),'-c:v','copy','-c:a','aac','-b:a','192k','-t',str(DURATION),'-movflags','+faststart',str(out)],check=True);temp.unlink()
if __name__=='__main__':
 if '--boards' in sys.argv:
  for t in [1.5,4,7.3,8.6,10.5,13,16,19.5]: (R/f'board-{t:04.1f}.svg').write_text(frame_svg(t))
 else:render()
