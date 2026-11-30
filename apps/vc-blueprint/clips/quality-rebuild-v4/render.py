"""ReRoute listing story. Vector layers, articulated poses and an explicit edit timeline.
No generation API, reference video pixels, or storyboard raster input are used.
"""
from pathlib import Path
import math,json,io,subprocess,argparse,wave
from html import escape
import numpy as np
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
def blink(t,i):
 return max(max(0,1-abs(t-b)/.095) for b in [.7+i*.31,4.7+i*.19,8.8+i*.12])
def bird(i,t,x,y,scale=1,face=1,look=0,emotion=0,arrive=1,portrait=False):
 base,breast,wing=PALETTES[i]; closed=blink(t,i)
 # Feet stay in world coordinates. A separate torso group leans around the hips.
 hop=0;squash=1;tilt=0;flap=0
 if i==0:
  q=(t-.95)/.48
  if 0<q<1:hop=22*math.sin(math.pi*q);flap=-27*math.sin(math.pi*q)
  if .78<t<.95:squash=1-.09*math.sin(math.pi*(t-.78)/.17)
  if 1.43<t<1.64:squash=1-.06*math.sin(math.pi*(t-1.43)/.21)
 if emotion:tilt=(2 if i%2==0 else -3)*emotion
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
 svg+=f'<path d="M-66 -135 C-53 -170 -25 -185 4 -180" fill="none" stroke="{breast}" stroke-opacity=".22" stroke-width="2" stroke-linecap="round"/>'
 if i==0:
  svg+=f'<path d="M-17 -177 Q-30 -202 -14 -207 Q-6 -194 -8 -180" fill="{base}"/>'
 if i==1:
  svg+=f'<path d="M-14 -178 Q-26 -204 -5 -192 Q3 -209 10 -189 Q25 -199 21 -178" fill="{wing}"/>'
 if i==2:
  svg+=f'<path d="M-14 -176 Q-4 -191 5 -177" fill="{breast}"/>'
 # Face can move independently of body, making a glance read as acting.
 gaze=look*4.6; faceShift=look*1.5
 svg+=f'<g transform="translate({faceShift:.3f} 0)">'
 if i==3:
  svg+='<path d="M-64 -141 C-61 -181 -27 -189 3 -180 C37 -172 54 -152 58 -123 C34 -110 1 -113 -28 -114 C-49 -116 -61 -127 -64 -141Z" fill="#24232d"/>'
  svg+='<path d="M-59 -137 Q-20 -149 38 -130" fill="none" stroke="#48424a" stroke-width="2"/>'
 for eye,ex in enumerate([12,32]):
  ey=-150+(3 if i==1 and eye==1 else 0);ry=max(.8,8.5*(1-closed))
  if closed>.85:svg+=f'<path d="M{ex-7} {ey} q7 3 14 0" stroke="{INK}" stroke-width="2" fill="none"/>'
  else:
   svg+=f'<ellipse cx="{ex}" cy="{ey}" rx="7.2" ry="{ry}" fill="{CREAM}"/>'
   pupil=2.7 if i!=1 else 2.3
   svg+=f'<circle cx="{ex+gaze}" cy="{ey+(1 if i==1 else 0)}" r="{pupil}" fill="{INK}"/>'
 # Distinct beaks: quail compact, arbitrage chicken broader and a little derpy.
 bx=23;by=-132;bw=10 if i!=1 else 14
 svg+=f'<path d="M{bx-bw} {by} L{bx+bw} {by} L{bx+1} {by+11}Z" fill="#b8813c"/><path d="M{bx} {by+3} L{bx+bw} {by} L{bx+1} {by+11}Z" fill="#85542f"/>'
 if emotion>.2 and i in [0,2,3,4]:
  svg+=f'<path d="M4 -163 l13 {3*emotion} M27 {-160+2*emotion} l13 {-4*emotion}" stroke="{INK}" stroke-width="2.3" stroke-linecap="round"/>'
 if i==3:
  svg+='<path d="M-13 -130 Q7 -137 15 -129 Q13 -115 2 -113 Q-13 -116 -13 -130Z" fill="#151922"/><path d="M-47 -169 l6 3 m-1 -10 l5 4" stroke="#72606a" stroke-width="1.6"/>'
 if i==4:
  svg+='<path d="M-30 -175 C-30 -206 31 -209 42 -177 L63 -172 Q35 -160 -30 -175Z" fill="#ae9473"/><path d="M-22 -179 Q3 -187 39 -177" stroke="#d1b792" stroke-width="2" fill="none"/>'
 svg+='</g>'
 # Articulated wing, independent pivot and overlapping forearm/feather crease.
 wingRot=flap+(4*math.sin(t*2.1+i) if i==1 else 1.3*math.sin(t*1.9+i))
 svg+=f'<g transform="rotate({wingRot:.3f} 56 -94)"><path d="M49 -107 C72 -113 91 -95 85 -79 C79 -62 55 -70 51 -84" fill="{breast}" stroke="{base}" stroke-width="2.2" stroke-linecap="round"/><path d="M61 -78 q9 5 17 0" fill="none" stroke="{base}" stroke-width="1.3" stroke-opacity=".5"/></g>'
 # Counterfeit seller has a flat paper badge, not a box or a substitute character.
 if i==4:svg+='<g transform="rotate(-9 -35 -70)"><rect x="-58" y="-100" width="44" height="38" rx="3" fill="#e8dcc3"/><path d="M-49 -89 l24 17 m-24 0 l24 -17" stroke="#b86159" stroke-width="3"/></g>'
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
 s+=text(530,250,'Everyday Shampoo',26,INK,700)+text(530,279,'The product belongs to the brand.',16,'#677176')
 s+=text(530,317,'The offer belongs to the seller.',16,'#677176')
 s+=rect(530,345,263,114,'#faf6ec',9, '#d2d0c4')+text(550,373,'SOLD BY',11,'#85867e',700)+text(550,401,'Helpful reseller',18,INK,700)+text(550,435,'$35',25,INK,700)
 s+=rect(822,345,204,114,'#334d47',9)+text(924,393,'Buy this offer',18,CREAM,700,'middle')+text(924,424,'Illustrative order',12,'#a9c1ad',400,'middle')
 s+=bird(0,t,282,626,.67,1,0)
 s+=text(396,547,'Create listing',14,'#687678')+text(396,576,'Price · stock · fulfillment',14,'#687678')
 if .55<t<1.05:
  q=ease((t-.55)/.5);xx=mix(924,300,q);yy=mix(403,480,q)-60*math.sin(q*math.pi)
  s+=f'<circle cx="{xx}" cy="{yy}" r="13" fill="#dfb452"/>'+text(xx,yy+5,'$',16,INK,700,'middle')
 if .95<t<1.7:s+=pill(374,594,135,'Order received','#d7e4cf','#42604b')
 s+=text(1140,674,'FICTIONAL PRODUCT · ILLUSTRATIVE OFFERS',10,'#959ba5',400,'end')
 return s

X=[212,423,634,845,1056];ARRIVAL=[-1,2.52,2.96,3.4,3.84]
def wide(t,finish=False):
 s=rect(0,0,1280,720,BG)
 # Repeating structural lines add a clear marketplace environment, not neon decoration.
 s+=rect(0,0,1280,105,'#242b38')+text(74,49,'ONE PRODUCT PAGE',12,'#a9b6b8',700)+text(74,82,'Multiple sellers. Competing offers.',25,CREAM,600)
 s+=bottle(1160,94,.42)
 s+=rect(70,167,1140,4,'#8f8d82')+rect(70,171,1140,6,'#3e4750')
 for xx in [90,389,688,987,1190]:s+=f'<path d="M{xx} 177 v26 l24 -26Z" fill="#303945" stroke="#51575c" stroke-width="1"/>'
 s+=rect(70,551,1140,7,'#c0af8e')+rect(70,558,1140,6,'#545452')
 for xx in [90,389,688,987,1190]:s+=f'<path d="M{xx} 564 v27 l24 -27Z" fill="#2b3440" stroke="#4a525a" stroke-width="1"/>'
 for i,x in enumerate(X):
  if t<ARRIVAL[i]:continue
  elapsed=t-ARRIVAL[i];q=clamp(elapsed/.36) if i else 1
  s+=f'<ellipse cx="{x}" cy="550" rx="67" ry="6" fill="#111721" opacity="{.5*q}"/>'
  if i:s+=portal(x,550,elapsed/.52)
  alpha=out(elapsed/.18) if i else 1
  if i==0:look=ease((t-4.2)/.23)
  elif i%2:look=-ease((t-4.3-i*.04)/.22)
  else:look=ease((t-4.3-i*.04)/.22)
  face=-1 if i in [1,3] else 1
  s+=f'<g opacity="{alpha}">'+bird(i,t,x,551,1.13,face,look*face,ease((t-4.5)/.4),q)+'</g>'
  s+=tag(x,171,PRICES[i],t,i)
  labelAlpha=ease(elapsed/.22) if i else 1
  s+=text(x,603,NAMES[i],13,'#eee3ca',500,'middle',labelAlpha)
  s+=text(x,626,SOURCES[i],11,'#9faab1',400,'middle',labelAlpha)
  # A small source icon and tether explicitly distinguish source from seller identity.
  if i==1:s+=f'<path d="M{x-10} 656 h20 v13 h-20z M{x-14} 656 l4 -6 h20 l4 6" fill="none" stroke="#6e9088" stroke-width="1.5"/>'
 if finish:
  s+=pill(469,665,342,'One listing. Multiple sellers.','#35404d','#eee3ca')
 return s

def closeup(t,which):
 i=[0,1,3,4][which];s=rect(0,0,1280,720,BG)
 s+=rect(0,164,1280,380,'#29303c')
 # Directional streaks stay behind faces, and only exist during the comic showdown.
 for k in range(9):
  yy=182+k*40;xx=(k*127+t*240)%1100-200
  s+=f'<path d="M{xx} {yy} h{150+k*22}" stroke="#6a6869" stroke-opacity=".2" stroke-width="{1+(k%2)}"/>'
 face=-1 if i in [1,3] else 1; local=(t-5.15-which*.6)/.6;look=((-1 if i in [1,3] else 1)*face)*ease((local-.18)/.25)
 # Face sits exactly in the eye band; no clipping through the eyes.
 s+=bird(i,t,620,1295,5.25,face,look,1,portrait=True)
 s+=rect(0,0,1280,160,BG)+rect(0,544,1280,176,BG)
 s+=rect(0,160,1280,3,'#be7666')+rect(0,541,1280,3,'#be7666')
 s+=text(74,99,'THE COMPETITION NOTICES.',23,CREAM,600)
 s+=text(1204,622,NAMES[i].upper(),14,'#b0b7bd',600,'end')
 return s

def split(t):
 s=rect(0,0,1280,720,BG)+text(640,92,'All competing for the same sale.',28,CREAM,600,'middle')
 for k,i in enumerate([0,1,3,4]):
  x=k*320
  pts=f'{x+25},177 {x+337},177 {x+295},533 {x-17},533'
  s+=f'<defs><clipPath id="clip{k}"><polygon points="{pts}"/></clipPath></defs><g clip-path="url(#clip{k})">'+rect(x-30,177,390,356,['#52442c','#2c4d46','#4f3439','#384956'][k])
  face=-1 if k%2 else 1
  s+=bird(i,t,x+155,1030,3.95,face,(-1 if k%2 else 1)*face,1)
  s+='</g>'+f'<path d="M{x+337} 177 L{x+295} 533" stroke="#d87865" stroke-width="3"/>'
 s+=text(640,629,'Different sellers. Different sources. One shared product page.',17,'#b8bec4',400,'middle')
 return s

def frame_svg(t):
 # Original editorial beats are restored. The close-ups are cuts, not random camera motion.
 if t<1.8:body=listing(t);zoom=1+.025*ease(t/1.8);cx,cy=640,360
 elif t<2.25:
  a=ease((t-1.8)/.45);body=f'<g opacity="{1-a}">{listing(t)}</g><g opacity="{a}">{wide(2.25)}</g>';zoom=1;cx,cy=640,360
 elif t<5.15:
  body=wide(t);zoom=1+.012*ease((t-2.25)/2.9);cx,cy=640,360
 elif t<7.55:
  which=min(3,int((t-5.15)/.6));body=closeup(t,which);zoom=1;cx,cy=640,360
 elif t<8.25:body=split(t);zoom=1;cx,cy=640,360
 else:body=wide(t,True);zoom=1;cx,cy=640,360
 return f'<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720"><defs><clipPath id="frame"><rect width="1280" height="720"/></clipPath></defs><g clip-path="url(#frame)"><g transform="translate({cx} {cy}) scale({zoom}) translate({-cx} {-cy})">{body}</g></g></svg>'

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
 peak=float(np.max(abs(data)));data=np.tanh(data)*.75
 with wave.open(str(R/'sound-design.wav'),'wb') as wf:wf.setnchannels(2);wf.setsampwidth(2);wf.setframerate(rate);wf.writeframes((data*32767).astype('<i2').tobytes())
 return peak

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
 p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-crf','17','-preset','medium','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(R/'picture.mp4')],stdin=subprocess.PIPE)
 for n in range(FPS*DURATION):
  im=render_still(n/FPS);p.stdin.write(im.tobytes())
  if n%48==0:print(f'Rendered {n}/{FPS*DURATION}',flush=True)
 p.stdin.close();assert p.wait()==0;peak=audio()
 subprocess.run(['ffmpeg','-v','error','-y','-i',str(R/'picture.mp4'),'-i',str(R/'sound-design.wav'),'-c:v','copy','-c:a','aac','-b:a','192k','-movflags','+faststart','-shortest',str(R/'listing-standoff-v4.mp4')],check=True)
 (R/'manifest.json').write_text(json.dumps({'duration_seconds':DURATION,'fps':FPS,'native_resolution':[W,H],'artwork':'original vector layers; reference video used for visual comparison only','reference':'/home/sean/Kurzgesagt-animation-style-dark-navy-ba.mp4','render':'CairoSVG at native 1080p; articulated body, wings, eyes, feet; deterministic cut timeline','sound':'locally synthesized original stereo effects; no voiceover','credits_used':{'higgsfield':0},'audio_peak_before_soft_limit':peak,'status':'unapproved revised motion proof; not the full opening film'},indent=2))
 print(R/'listing-standoff-v4.mp4')
if __name__=='__main__':main()
