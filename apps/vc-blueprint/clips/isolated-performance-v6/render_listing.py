"""ReRoute listing story. Vector layers, articulated poses and an explicit edit timeline.
No generation API, reference video pixels, or storyboard raster input are used.
"""
from pathlib import Path
import math,json,io,subprocess,argparse,wave
from html import escape
import numpy as np
from concurrent.futures import ProcessPoolExecutor
import multiprocessing
import cairosvg
from PIL import Image
R=Path(__file__).parent; W,H=1920,1080; FPS=24; DURATION=10
BG='#1b202c';CREAM='#f2e7ce';INK='#263142';RED='#e46054'
PALETTES=[('#956c2d','#e1ac49','#b17c32'),('#44796d','#94b99a','#477b69'),('#775e86','#b4a2bf','#816d90'),('#9d5149','#dc8970','#a95b50'),('#677e8e','#b0bdc1','#778d99')]
NAMES=['Helpful reseller','Arbitrage seller','Another reseller','Masked bad actor','Counterfeit seller']
PRICES=['$35','$33','$32','$30','$29']; SOURCES=['Wholesale','Retail clearance','Distributor','Unverified source','Counterfeit goods']
def clamp(x):return max(0,min(1,x))
def ease(x):x=clamp(x);return x*x*(3-2*x)
def out(x):return 1-(1-clamp(x))**3
def mix(a,b,t):return a+(b-a)*t
def text(x,y,s,size=18,color=CREAM,weight=400,anchor='start',opacity=1):return f'<text x="{x}" y="{y}" font-family="DejaVu Sans" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{color}" opacity="{opacity}">{escape(s)}</text>'
def rect(x,y,w,h,fill,rx=0,stroke='none',sw=1):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
def pill(x,y,w,label,fill='#354052',color=CREAM):return rect(x,y,w,26,fill,13)+text(x+w/2,y+18,label,12,color,500,'middle')
FACING={0:1,1:-1,2:1,3:1,4:-1}
NOTICE={0:4.30,1:5.86,2:5.0,3:6.46,4:7.06}
def glance(t,i):return ease((t-NOTICE[i])/.12)
def blink(t,i):
 centers={0:[.70,5.50,9.0],1:[3.16,6.12,9.3],2:[4.5,9.2],3:[3.84,6.78,9.65],4:[4.18,7.38,9.85]}[i]
 return max(max(0,1-abs(t-b)/.085) for b in centers)
def bird(i,t,x,y,scale=1,face=1,look=0,emotion=0,arrive=1,portrait=False):
 base,breast,wing=PALETTES[i]; closed=blink(t,i)
 # Feet stay in world coordinates. A separate torso group leans around the hips.
 hop=0;squash=1;tilt=0;flap=0
 if i==0:
  q=(t-.95)/.48
  if 0<q<1:hop=22*math.sin(math.pi*q);flap=-27*math.sin(math.pi*q)
  if .78<t<.95:squash=1-.09*math.sin(math.pi*(t-.78)/.17)
  if 1.43<t<1.64:squash=1-.06*math.sin(math.pi*(t-1.43)/.21)
 tilt=[-1.0,-3.2,0,2.0,1.7][i]
 if emotion:tilt+=(1.8 if i%2==0 else -1.6)*emotion
 breathe=math.sin(t*2.4+i*1.9)*.55
 # Entry stretches only briefly, with a damped landing; not a shrink-to-zero icon pop.
 if arrive<1:squash=1+.12*math.sin(arrive*math.pi*3)*(1-arrive);hop+=25*(1-arrive)
 svg=f'<g transform="translate({x:.3f} {y-hop:.3f}) scale({scale*face:.4f} {scale:.4f})">'
 for lx in [-31,26]:
  bend=(5 if i==1 else 0)*emotion
  svg+=f'<path d="M{lx} -29 Q{lx+bend} -15 {lx} -3 l10 0" fill="none" stroke="#b7854d" stroke-width="3" stroke-linecap="round"/>'
 svg+=f'<g transform="translate(0 {-24+breathe:.3f}) rotate({tilt}) scale({1+(1-squash)*.5:.4f} {squash:.4f})">'
 # Small tail sits behind the torso, never becomes a separate circular hand.
 svg+=f'<path d="M-70 -66 Q-102 -93 -98 -61 Q-89 -42 -72 -42Z" fill="{wing}"/>'
 # Compact continuous ovoid, subtly different proportions for the main identities.
 body='M-80 -70 C-84 -111 -69 -164 -36 -177 C-6 -191 35 -183 55 -153 C71 -131 77 -109 82 -78 C90 -38 61 -14 10 -12 C-39 -9 -78 -26 -80 -70Z'
 svg+=f'<path d="{body}" fill="{base}"/>'
 svg+=f'<path d="M22 -107 C48 -119 74 -99 80 -74 C87 -48 68 -25 35 -17 C18 -13 1 -14 -3 -29 C-8 -48 -6 -91 22 -107Z" fill="{breast}"/>'
 # Small top/side edge accents: restrained, no plastic shine or thick outline.
 svg+=f'<path d="M-66 -135 C-53 -170 -25 -185 4 -180" fill="none" stroke="{breast}" stroke-opacity=".06" stroke-width="2" stroke-linecap="round"/>'
 if i==0:
  svg+=f'<path d="M-17 -177 Q-30 -202 -14 -207 Q-6 -194 -8 -180" fill="{base}"/>'
 if i==1:
  svg+=f'<path d="M-14 -178 Q-26 -204 -5 -192 Q3 -209 10 -189 Q25 -199 21 -178" fill="{wing}"/>'
 if i==2:
  svg+=f'<path d="M-14 -176 Q-4 -191 5 -177" fill="{breast}"/>'
 # Face can move independently of body, making a glance read as acting.
 gaze=look*5.8; faceShift=look*1.5
 svg+=f'<g transform="translate({faceShift:.3f} 0)">'
 if i==3:
  svg+='<path d="M-64 -141 C-61 -181 -27 -189 3 -180 C37 -172 54 -152 58 -123 C34 -110 1 -113 -28 -114 C-49 -116 -61 -127 -64 -141Z" fill="#24232d"/>'
  svg+='<path d="M-59 -137 Q-20 -149 38 -130" fill="none" stroke="#48424a" stroke-width="2"/>'
 for eye,ex in enumerate([9,36]):
  ey=-150+(3 if i==1 and eye==1 else 0);ry=max(.8,10.5*(1-closed))
  if closed>.85:svg+=f'<path d="M{ex-9} {ey} q9 3 18 0" stroke="{INK}" stroke-width="2" fill="none"/>'
  else:
   svg+=f'<ellipse cx="{ex}" cy="{ey}" rx="10" ry="{ry}" fill="{CREAM}"/>'
   pupil=2.0 if i!=1 else 1.9
   clip=f'eye-{i}-{eye}-{round(ry*100)}'
   svg+=f'<defs><clipPath id="{clip}"><ellipse cx="{ex}" cy="{ey}" rx="10" ry="{ry}"/></clipPath></defs><circle cx="{ex+gaze}" cy="{ey+(1 if i==1 else 0)}" r="{pupil}" fill="{INK}" clip-path="url(#{clip})"/>'
 # Distinct beaks: quail compact, arbitrage chicken broader and a little derpy.
 bx=23;by=-132;bw=10 if i!=1 else 14
 svg+=f'<path d="M{bx-bw} {by} L{bx+bw} {by} L{bx+1} {by+11}Z" fill="#b8813c"/><path d="M{bx} {by+3} L{bx+bw} {by} L{bx+1} {by+11}Z" fill="#85542f"/>'
 if emotion>.2 and i in [0,2,3,4]:
  brows={0:'M4 -164 q8 -4 14 -1 M27 -166 q8 0 13 5',2:'M4 -163 h13 M27 -163 h13',3:'M4 -161 l13 -3 M27 -165 l13 1',4:'M4 -164 q7 -5 13 -1 M27 -161 l13 -2'}
  svg+=f'<path d="{brows[i]}" stroke="{INK}" stroke-width="1.8" stroke-linecap="round" fill="none"/>'
 if i==3:
  svg+='<path d="M-22 -125 Q-2 -117 16 -124" fill="none" stroke="#54505b" stroke-width="1.4"/><path d="M-47 -169 l6 3 m-1 -10 l5 4" stroke="#72606a" stroke-width="1.6"/>'
 if i==4:
  svg+='<path d="M-30 -175 C-30 -206 31 -209 42 -177 L63 -172 Q35 -160 -30 -175Z" fill="#ae9473"/><path d="M-22 -179 Q3 -187 39 -177" stroke="#d1b792" stroke-width="2" fill="none"/>'
 svg+='</g>'
 # Articulated wing, independent pivot and overlapping forearm/feather crease.
 wingRot=flap+(4*math.sin(t*2.1+i) if i==1 else 1.3*math.sin(t*1.9+i))
 wingRot-=max(0,1-abs(t-(NOTICE[i]+.03))/.22)*(12 if i==0 else 7)
 svg+=f'<g transform="rotate({wingRot:.3f} 56 -94)"><path d="M49 -107 C72 -113 91 -95 85 -79 C79 -62 55 -70 51 -84" fill="{breast}" stroke="{base}" stroke-width="2.2" stroke-linecap="round"/></g>'
 # Counterfeit seller has a flat paper badge, not a box or a substitute character.
 if i==4 and not portrait:svg+='<g transform="rotate(-9 -35 -70)"><rect x="-58" y="-100" width="44" height="38" rx="3" fill="#e8dcc3"/><path d="M-49 -89 l24 17 m-24 0 l24 -17" stroke="#b86159" stroke-width="3"/></g>'
 svg+='</g></g>';return svg

def bottle(x,y,s=1):
 return f'<g transform="translate({x} {y}) scale({s})">'+rect(-27,-113,54,106,'#8aaba0',11)+rect(-17,-133,34,23,'#d8cdb0',4)+rect(-21,-76,42,40,'#e9dfc8',3)+text(0,-58,'EVERY',8,INK,700,'middle')+text(0,-46,'DAY',8,INK,700,'middle')+'</g>'
def tag(x,y,label,t,i):
 a=3.7*math.exp(-max(0,t-(2.8+i*.32))*.9)*math.sin((t-2.8-i*.32)*9) if t>2.8+i*.32 else 0
 return f'<g transform="translate({x} {y}) rotate({a:.3f})"><path d="M0 0 V22" stroke="#aaa38e" stroke-width="1.5"/>'+rect(-41,22,82,45,'#e9d8af',3)+f'<circle cx="0" cy="29" r="2" fill="#9f9275"/>'+text(0,54,label,23,INK,500,'middle')+'</g>'
def portal(x,y,q):
 if not 0<q<1:return ''
 o=math.sin(q*math.pi);w=25+65*q
 s=f'<ellipse cx="{x}" cy="{y}" rx="{w}" ry="{w*.16}" stroke="#9eaaa7" stroke-width="2" opacity="{o*.7}" fill="none"/>'
 for k in range(6):
  a=k*math.pi/3;s+=f'<path d="M{x+math.cos(a)*(30+q*45)} {y-40+math.sin(a)*35} v-9" stroke="#dadcc7" stroke-width="2" opacity="{o*.75}"/>'
 return s

def listing(t):
 s=rect(0,0,1280,720,BG)
 # A deliberate browser-like product page establishes what the birds represent.
 s+=rect(96,68,1088,572,'#f0e9db',16)
 s+=rect(96,68,1088,43,'#343c4a',16)+rect(96,90,1088,22,'#343c4a')
 for x,c in [(119,'#db7e72'),(136,'#d6b772'),(153,'#87ac96')]:s+=f'<circle cx="{x}" cy="89" r="4" fill="{c}"/>'
 s+=text(640,94,'marketplace / product / everyday-shampoo',12,'#c0c6cc',400,'middle')
 s+=text(140,158,'EVERYDAY',14,'#737b7e',700)+text(140,194,'One product page.',30,INK,700)
 s+=rect(140,224,354,252,'#e1dfd2',12)+bottle(317,440,1.45)
 s+=text(530,250,'Everyday Shampoo',26,INK,700)+text(530,279,'Brand product · shared product page',16,'#677176')
 
 s+=rect(530,345,263,114,'#faf6ec',9, '#d2d0c4')+text(550,373,'SOLD BY',11,'#85867e',700)+text(550,401,'Helpful reseller',18,INK,700)+text(550,435,'$35',25,INK,700)
 s+=rect(822,345,204,114,'#334d47',9)+text(924,393,'Buy this offer',18,CREAM,700,'middle')+text(924,424,'Illustrative order',12,'#a9c1ad',400,'middle')
 s+=bird(0,t,282,626,.67,1,0)
 s+=text(396,567,'Listing live.',18,'#687678')
 if .55<t<1.05:
  q=ease((t-.55)/.5);xx=mix(924,300,q);yy=mix(403,480,q)-60*math.sin(q*math.pi)
  s+=f'<circle cx="{xx}" cy="{yy}" r="13" fill="#dfb452"/>'+text(xx,yy+5,'$',16,INK,700,'middle')
 if .95<t<1.7:s+=pill(374,594,135,'Seller paid*','#d7e4cf','#42604b')
 s+=text(1140,674,'*AFTER MARKETPLACE DEDUCTIONS · ILLUSTRATIVE',10,'#959ba5',400,'end')
 return s

X=[245,493,0,782,1024];ARRIVAL=[-1,2.68,99,3.22,3.78]
def wide(t,finish=False):
 s=rect(-900,-500,3200,1800,BG)
 # Keep the same product page in the scene. Its offer count and rows change
 # with the arrivals; these are the same prices carried by the seller birds.
 s+=rect(156,8,968,158,'#efe8d8',10)+rect(156,8,968,25,'#394351',10)+rect(156,23,968,10,'#394351')
 for xx,col in [(173,'#cd7b6e'),(187,'#d5b775'),(201,'#88a58c')]:s+=f'<circle cx="{xx}" cy="21" r="3" fill="{col}"/>'
 s+=text(640,25,'marketplace / product / everyday-shampoo',10,'#c2c8ce',400,'middle')
 s+=bottle(207,150,.63)+text(249,76,'Everyday Shampoo',23,INK,600)
 active=[i for i in [0,1,3,4] if t>=ARRIVAL[i]]
 s+=text(249,106,'One product page.',15,'#64716d')+text(249,132,f'{len(active)} seller offer'+('s' if len(active)!=1 else ''),15,'#64716d',600)
 seller_names={0:'Quail Supply',1:'Quick Flip',3:'Night Market',4:'Value Outlet'}
 for row,i in enumerate(active):
  yy=40+row*29;elapsed=t-ARRIVAL[i];flash=max(0,1-elapsed/.55) if i else 0
  s+=rect(650,yy,455,26,'#e8dfcc' if flash>.1 else '#faf6ed',4)
  s+=f'<circle cx="667" cy="{yy+13}" r="4" fill="{PALETTES[i][0]}"/>'
  s+=text(681,yy+18,seller_names[i],12,INK,500)+text(1087,yy+18,PRICES[i],14,INK,600,'end')
 # A single shared rail ties all offers back to the one catalog page.
 s+=f'<path d="M640 166 V178 M90 178 H1190" stroke="#9f9a89" stroke-width="2" fill="none"/>'
 # Main shelf and its near face sit at different depths from the rear shelves.
 s+=rect(-700,535,2700,39,'#73776f')+rect(-700,535,2700,3,'#505e62')+rect(-700,574,2700,7,'#c0af8e')+rect(-700,581,2700,12,'#535453')
 s+=rect(-700,593,2700,127,'#202b37')
 for xx in range(-600,1800,330):
  s+=f'<path d="M{xx} 594 v47 l63 -47Z" fill="#18212c" stroke="#3d4750" stroke-width="1"/>'
 for i in [0,1,3,4]:
  if t<ARRIVAL[i]:continue
  elapsed=t-ARRIVAL[i];q=clamp(elapsed/.36) if i else 1
  x=X[i]+(65*(1-out(elapsed/.4)) if i else 0)
  y=[555,548,555,568,551][i];sz=[1.16,1.04,1,1.14,1.03][i]
  s+=f'<ellipse cx="{x}" cy="{y}" rx="65" ry="5" fill="#101721" opacity="{.48*q}"/>'
  if i:s+=portal(x,y,elapsed/.52)
  alpha=out(elapsed/.16) if i else 1
  face=FACING[i]
  look=face*glance(t,i)
  s+=f'<g opacity="{alpha}">'+bird(i,t,x,y,sz,face,look*face,ease((t-NOTICE[i])/.35),q)+'</g>'
  # Prices hang from the marketplace shelf, not from an unexplained floating rail.
  s+=tag(x,178,PRICES[i],t,i)
 # Sparse foreground detail frames the action rather than boxing it in UI.
 s+=f'<path d="M-200 685 H1480" stroke="#111a25" stroke-width="30"/>'
 return s

def closeup(t,which):
 i=[0,1,3,4][which];s=rect(0,0,1280,720,BG)
 s+=rect(0,60,1280,590,'#29303c')
 # Directional streaks stay behind faces, and only exist during the comic showdown.
 for k in range(9):
  yy=86+k*65;xx=(k*127+t*240)%1100-200
  s+=f'<path d="M{xx} {yy} h{150+k*22}" stroke="#6a6869" stroke-opacity=".2" stroke-width="{1+(k%2)}"/>'
 face=FACING[i];look=glance(t,i)
 # Face sits exactly in the eye band; no clipping through the eyes.
 s+=bird(i,t,620,1295,5.25,face,look,1,portrait=True)
 s+=rect(0,0,1280,60,BG)+rect(0,650,1280,70,BG)
 s+=rect(0,60,1280,3,'#be7666')+rect(0,647,1280,3,'#be7666')
 
 
 return s

def split(t):
 s=rect(0,0,1280,720,BG)
 for k,i in enumerate([0,1,3,4]):
  x=k*320
  pts=f'{x+25},85 {x+337},85 {x+295},635 {x-17},635'
  s+=f'<defs><clipPath id="clip{k}"><polygon points="{pts}"/></clipPath></defs><g clip-path="url(#clip{k})">'+rect(x-30,85,390,550,['#52442c','#2c4d46','#4f3439','#384956'][k])
  face=FACING[i]
  s+=bird(i,t,x+(110 if face==1 else 210),895,3.0,face,1,1,portrait=True)
  s+='</g>'+f'<path d="M{x+337} 85 L{x+295} 635" stroke="#d87865" stroke-width="3"/>'
 
 return s

def frame_svg(t):
 # Original editorial beats are restored. The close-ups are cuts, not random camera motion.
 if t<1.8:body=listing(t);zoom=1+.025*ease(t/1.8);cx,cy=640,360
 elif t<2.25:
  a=ease((t-1.8)/.45);body=f'<g opacity="{1-a}">{listing(t)}</g><g opacity="{a}">{wide(2.25)}</g>';zoom=1;cx,cy=640,360
 elif t<5.15:
  q=ease((t-2.25)/2.5);body=wide(t);zoom=mix(1.6,1,q);cx=mix(286,640,q);cy=mix(365,360,q)
 elif t<7.55:
  which=min(3,int((t-5.15)/.6));body=closeup(t,which);zoom=1;cx,cy=640,360
 elif t<8.25:body=split(t);zoom=1;cx,cy=640,360
 else:body=wide(t,True);zoom=1+.025*ease((t-8.25)/1.75);cx,cy=640,360
 return f'<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720"><defs><clipPath id="frame"><rect width="1280" height="720"/></clipPath></defs><g clip-path="url(#frame)"><g transform="translate(640 360) scale({zoom}) translate({-cx} {-cy})">{body}</g></g></svg>'

def render_still(t):
 svg=frame_svg(t);(R/f'frame-{round(t*24):03d}.svg').write_text(svg)
 return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=svg.encode(),output_width=W,output_height=H))).convert('RGB')
def audio():
 rate=48000;rng=np.random.default_rng(812);data=np.zeros((rate*DURATION,2),dtype=np.float64)
 def add(t,sound,pan=0,gain=1):
  n=int(t*rate);a=np.array([math.sqrt((1-pan)/2),math.sqrt((1+pan)/2)])
  m=min(len(sound),len(data)-n)
  if m>0:data[n:n+m]+=sound[:m,None]*a*gain
 def tone(dur,f):
  ts=np.arange(int(dur*rate))/rate
  return ts,np.sin(2*np.pi*f*ts)
 # Gentle, short transaction chime; silence is intentional during the standoff.
 ts,_=tone(.42,880);ch=(np.sin(2*np.pi*880*ts)*.7+np.sin(2*np.pi*1320*ts)*.2)*np.exp(-ts*12)*np.minimum(1,ts*180)
 add(.96,ch,-.55,.15)
 for k,t in enumerate(ARRIVAL[1:]):
  ts=np.arange(int(.24*rate))/rate;noise=rng.normal(0,1,len(ts));noise=np.convolve(noise,np.ones(18)/18,mode='same');env=np.sin(np.pi*ts/.24)**2
  whoosh=(noise*.8+np.sin(2*np.pi*(440*ts-440*ts**2))*.12)*env
  add(t-.04,whoosh,(-.4+.28*k),.17)
  ts=np.arange(int(.09*rate))/rate;add(t+.25,np.sin(2*np.pi*(120*ts-220*ts**2))*np.exp(-ts*42),-.4+.28*k,.055)
 for t in [5.15,5.75,6.35,6.95]:
  ts=np.arange(int(.08*rate))/rate;add(t,rng.normal(0,1,len(ts))*np.exp(-ts*75),0,.015)
 ts=np.arange(int(.6*rate))/rate;add(7.55,(np.sin(2*np.pi*73.4*ts)+.25*np.sin(2*np.pi*110*ts))*np.exp(-ts*7)*np.minimum(1,ts*80),0,.065)
 ts=np.arange(int(.12*rate))/rate;add(8.25,np.sin(2*np.pi*(450*ts-1000*ts**2))*np.exp(-ts*28),.3,.035)
 peak=float(np.max(abs(data)));data=np.tanh(data);data*=.35/max(float(np.max(abs(data))),1e-9)
 with wave.open(str(R/'sound-design.wav'),'wb') as wf:wf.setnchannels(2);wf.setsampwidth(2);wf.setframerate(rate);wf.writeframes((data*32767).astype('<i2').tobytes())
 return peak

def render_frame_file(t):
 im=render_still(t)
 folder=R/'render-frames';folder.mkdir(exist_ok=True)
 path=folder/f'frame-{round(t*FPS):03d}.png'
 im.save(path,compress_level=1)
 return str(path)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--stills',action='store_true');ap.add_argument('--preview',action='store_true');a=ap.parse_args()
 stamps=[.2,1.2,2.35,3.15,4.7,5.45,6.55,7.2,7.9,9.3]
 if a.stills:
  ims=[]
  for t in stamps:
   im=render_still(t);im.save(R/f'frame-{round(t*24):03d}.png');ims.append(im)
  sheet=Image.new('RGB',(1920,540*5),BG)
  for k,im in enumerate(ims):sheet.paste(im.resize((960,540)),((k%2)*960,(k//2)*540))
  sheet.save(R/'contact-sheet.jpg',quality=94);return
 # Return filenames rather than full images from workers. This bounds memory
 # on the laptop and prevents eager executor results from buffering ~1.5GB.
 with ProcessPoolExecutor(max_workers=2,mp_context=multiprocessing.get_context('spawn')) as workers:
  for n,path in enumerate(workers.map(render_frame_file,[n/FPS for n in range(FPS*DURATION)],chunksize=2)):
   if n%48==0:print(f'Rendered {n}/{FPS*DURATION}',flush=True)
 subprocess.run(['ffmpeg','-v','error','-y','-framerate',str(FPS),'-i',str(R/'render-frames/frame-%03d.png'),'-frames:v',str(FPS*DURATION),'-an','-c:v','libx264','-crf','17','-preset','medium','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(R/'picture.mp4')],check=True)
 peak=audio()
 subprocess.run(['ffmpeg','-v','error','-y','-i',str(R/'picture.mp4'),'-i',str(R/'sound-design.wav'),'-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',str(R/'listing-standoff-v6.mp4')],check=True)
 (R/'manifest.json').write_text(json.dumps({'duration_seconds':DURATION,'fps':FPS,'native_resolution':[W,H],'artwork':'original vector layers; reference video used for visual comparison only','reference':'/home/sean/Kurzgesagt-animation-style-dark-navy-ba.mp4','render':'CairoSVG at native 1080p; articulated body, wings, eyes, feet; deterministic cut timeline','sound':'locally synthesized original stereo effects; no voiceover','credits_used':{'higgsfield':0},'audio_peak_before_soft_limit':peak,'status':'unapproved revised motion proof; not the full opening film'},indent=2))
 print(R/'listing-standoff-v6.mp4')
if __name__=='__main__':main()
