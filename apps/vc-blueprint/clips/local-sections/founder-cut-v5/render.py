"""Latest founder-story rendered draft. Original vector cast; no model/provider calls."""
from pathlib import Path
from functools import lru_cache
import sys,importlib.util,math,io,json,time,subprocess,hashlib,wave,textwrap,concurrent.futures
from PIL import Image,ImageDraw
import numpy as np
import cairosvg
import kurzgesagt_characters as K
R=Path(__file__).resolve().parent;B=R.parent
def load(name,path):
 sp=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
# Legacy scene modules import their listing dependency as `render`. Scope that alias
# during loading so this driver can also be imported by tests and preview tools.
_previous_render=sys.modules.get('render')
L=load('listing_art',B/'listing-performance/render.py')
sys.modules['render']=L
A=L.u
V=load('native_v3',B/'current-v3/scenes.py');O=V.O
Q=load('queue_v4',B/'queue-waterfall-v4/sequence.py')
C=load('classroom_v2',B/'section-02/render.py')
FX=load('sound_v5',B/'polished-1080/sound-design/build.py')
if _previous_render is None:sys.modules.pop('render',None)
else:sys.modules['render']=_previous_render
K.install(L,C,Q,O,V)
W,H,FPS=1920,1080,24
NAVY=K.KURZGESAGT_PALETTE['navy_dark'];PAPER=L.PAPER;INK=L.INK;RED='#ed5d5e';GREEN=L.GREEN;GOLD=L.GOLD
T=A.text;E=A.ease
DATA=json.loads((R/'story.json').read_text());BEATS=DATA['beats']

def title(im,s,kicker='ReRoute / rendered draft v5'):
 d=ImageDraw.Draw(im);d.rectangle((0,0,W,153),fill=NAVY);T(im,(80,30),kicker.upper(),18,'#b6c7bd',True);T(im,(80,76),s,42,PAPER,True)
def panel(im,box):A.rounded(im,box,PAPER,18)
def copylines(im,xy,s,width=70,size=29,color=PAPER):
 for j,line in enumerate(textwrap.wrap(s,width)):T(im,(xy[0],xy[1]+j*(size+12)),line,size,color)
def drawbird(im,i,x,y,s=1,face=1,look=0,glare=0):
 sprite=L.actor(i,round(look*4)/4,False,face,round(glare*4)/4)
 sprite=sprite.resize((round(sprite.width*s),round(sprite.height*s)),Image.Resampling.LANCZOS);A.paste(im,sprite,x-sprite.width/2,y-sprite.height)
def founder(which,face):
 return K.sprite('founder' if which==0 else 'cofounder',face)
def founder_at(im,which,x,y,s=1,face=1):
 p=founder(which,face);p=p.resize((round(p.width*s),round(p.height*s)),Image.Resampling.LANCZOS);A.paste(im,p,x-p.width/2,y-p.height)
def zoom(im,q,center=(960,540),amount=.09):
 factor=1+q*amount;cw=W/factor;ch=H/factor;cx,cy=center
 left=max(0,min(W-cw,cx-cw/2));top=max(0,min(H-ch,cy-ch/2))
 return im.crop((round(left),round(top),round(left+cw),round(top+ch))).resize((W,H),Image.Resampling.LANCZOS)
def generated_svg(s):return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=s.encode(),output_width=W,output_height=H))).convert('RGB')

def opening(t):
 if t<2.2:return zoom(O.clouds(t),E(t/2.2),amount=.18)
 if t<5.2:
  im=zoom(O.exterior(3+(t-2.2)*1.2),E((t-2.2)/3),center=(960,610),amount=.2)
  if t<2.55:im=Image.blend(zoom(O.clouds(2.2),1,amount=.18),im,E((t-2.2)/.35))
  return im
 if t<8.8:return O.interior(8+(t-5.2)*1.5)
 return O.boardroom(14+(t-8.8)*1.25)

def boardroom(t):
 im=V.outsource(t*.5)
 if 3.1<t<6.0:
  d=ImageDraw.Draw(im);panel(im,(105,220,1200,910));T(im,(165,270),'REWIND / Q4 1999',30,INK,True)
  d.rounded_rectangle((170,405,1110,490),12,fill='#d7ddcf');d.rectangle((170,405,176,490),fill=GREEN)
  T(im,(170,555),'0.6% of U.S. retail',49,INK,True);T(im,(170,640),'A tiny channel. A lot to learn.',29,L.MUTED)
  T(im,(170,820),'Census / FRED · seasonally adjusted historical series',19,L.MUTED)
 return im

def helpful(t):
 if t<4:return generated_svg(C.frame_svg(t*2.25))
 im=Image.new('RGB',(W,H),NAVY);title(im,'The small channel kept growing.');panel(im,(100,205,1810,945));d=ImageDraw.Draw(im)
 rows=json.loads((R/'data/ecommerce-growth.json').read_text())['observations']
 T(im,(165,248),'U.S. RETAIL E-COMMERCE SALES / QUARTERLY',26,INK,True)
 x0,y0,ww,hh=255,768,1300,405
 for val in [0,100,200,300]:
  y=y0-val/350*hh;d.line((x0,y,x0+ww,y),fill='#d2d8cc',width=2);T(im,(x0-20,y-10),f'${val}B',21,L.MUTED,False,'rt')
 pts=[(x0+i/(len(rows)-1)*ww,y0-r['usd_millions']/350000*hh) for i,r in enumerate(rows)]
 q=E((t-4)/6);count=max(2,min(len(pts),int(q*(len(pts)-1))+1))
 d.line(pts[:count],fill=RED,width=6,joint='curve');x,y=pts[count-1];d.ellipse((x-7,y-7,x+7,y+7),fill=RED)
 for year in [2000,2005,2010,2015,2020,2026]:
  i=next(i for i,r in enumerate(rows) if r['date'].startswith(str(year)));T(im,(pts[i][0],793),str(year),21,L.MUTED,False,'mt')
 T(im,(255,845),'Q4 1999: $4.5B',25,INK,True)
 if q>.99:T(im,(1565,310),'$340.2B',34,INK,True,'rt');T(im,(1565,352),'Q2 2026',23,L.MUTED,False,'rt')
 T(im,(165,905),'Census / FRED ECOMSA · seasonally adjusted · nominal USD billions per quarter',20,L.MUTED)
 return im

def classes(t):
 # Shared geometric mentor and learner cast; original scene clock retained.
 s=C.frame_svg(min(23.8,10+t*.87)).replace('LEARN TO SELL ONLINE!','YOUTUBE: HOW TO SELL ON AMAZON')
 im=generated_svg(s)
 if t>13:
  d=ImageDraw.Draw(im);x=850-220*E((t-13)/.3);y=625
  d.polygon([(x,y),(x+8,y+34),(x+18,y+22),(x+34,y+20)],fill=PAPER)
 return im

def queue(t):return generated_svg(Q.frame_svg(t/20*9.2))
def war(t):
 qt=9.2+t/14*8.15;im=generated_svg(Q.frame_svg(qt));d=ImageDraw.Draw(im)
 if .25<t<1.25:
  q=(t-.25);cx=960;cy=796
  for k in range(9):
   a=k*math.tau/9+q*2;x=cx+math.cos(a)*200;y=cy+math.sin(a)*60
   d.ellipse((x-68,y-48,x+68,y+48),fill='#cdd1c7',outline='#9fa99c',width=3)
  T(im,(960,765),'SERIOUSLY?!',27,INK,True,'mt')
 return im

def theft(t):
 im=Image.new('RGB',(W,H),NAVY);d=ImageDraw.Draw(im);title(im,'The store sees more than a price war.')
 if t<4:
  panel(im,(110,230,1800,910));T(im,(240,290),'LOCAL SHELF',27,INK,True);T(im,(1100,290),'ONLINE OFFER',27,INK,True)
  O.bottle(im,410,670,1.5);T(im,(390,750),'$35',64,INK,True,'mt');T(im,(1290,430),'$26',87,RED,True,'mt');T(im,(1290,560),'Same product.',30,INK,True,'mt')
  O.draw_person(im,t,1580,850,1.3,1,'think',look=-1)
 elif t<8:
  im.paste(O.aisle(),(0,0));title(im,'A different inventory source.','Theft / illustrative staging')
  u=t-4;x=600+E(u/3)*850;drawbird(im,3,x,855,1.5,1,0)
  O.bottle(im,x+85,726,.65);O.bottle(im,x+115,755,.55)
  if u>1.5:
   r=E((u-1.5)/1.5);d.ellipse((1450-95*r,520,1450+95*r,910),outline=RED,width=7)
 else:
  im=L.listing_frame(6.2).copy();title(im,'Stolen stock and counterfeits can join the same page.','Illustrative offers / separate inventory sources')
  d=ImageDraw.Draw(im);d.rectangle((1625,240,1775,454),fill='#e7e8db')
  for j,value in enumerate([26,28,27,26]):T(im,(1717,249+j*53),f'${value:.2f}',25,INK,True,'rt')
 return im

def history(t):
 im=Image.new('RGB',(W,H),NAVY);d=ImageDraw.Draw(im);title(im,'Sean Bovell / ten years inside the business.','Founder experience / chronology supplied by Sean')
 founder_at(im,0,430,900,.9)
 labels=['10+ YEARS RESELLING','BUILT A CPG BRAND','SOLD THE BRAND']
 for j,label in enumerate(labels):
  at=j*4.0;q=E((t-at)/.65);x=820;y=285+j*190
  if q:
   A.rounded(im,(x+40*(1-q),y,1785,y+120),'#233c45',14);T(im,(x+40,y+38),label,30,PAPER,True)
   d.ellipse((740,y+45,760,y+65),fill=RED if j==min(2,int(t/4)) else GREEN)
 d.line((750,350,750,730),fill='#6c867d',width=3)
 T(im,(430,930),'SEAN BOVELL',22,GOLD,True,'mt')
 return im

def invidica(t):
 im=Image.new('RGB',(W,H),NAVY);d=ImageDraw.Draw(im);title(im,'We knew how to equip the resellers.','Invidica / founder-reported company history')
 founder_at(im,0,200,843,.57);founder_at(im,1,510,843,.57)
 T(im,(200,877),'Sean',24,PAPER,True,'mt');T(im,(510,877),'Benjamin',24,PAPER,True,'mt')
 panel(im,(765,215,1820,900));T(im,(820,258),'INVIDICA',47,INK,True)
 if t<6:
  T(im,(820,345),'Tools → decisions → seller operations',26,INK,True)
  for j in range(3):
   q=E((t-.6-j*1.2)/.5)
   if q:drawbird(im,0 if j%2==0 else 1,960+j*300,750,.75*q,1,0)
  T(im,(820,830),'Sellers competed for existing marketplace orders.',22,L.MUTED)
 else:
  T(im,(820,365),'OVER $1M RAISED',45,INK,True)
  T(im,(820,455),'1517 Fund  /  500 Global',31,GREEN,True)
  if t>7.6:T(im,(820,600),'OVER $20M',66,INK,True)
  if t>8.2:T(im,(820,695),'in sales routed to our sellers',29,INK,True)
  T(im,(820,830),'Historical Invidica results; not ReRoute revenue.',20,L.MUTED)
 return im

def grandma(t):
 # Existing grandmother identity and email scene, compressed around the actual anecdote.
 im=V.founder(11+t*.95 if t<6 else 20+(t-6)*.7)
 title(im,'She was looking for her email. An order arrived.','Founder anecdote / the operating system was doing the work')
 return im

def product(t):
 # Keep exact task data authored and clearly simulated, rather than generated text.
 im=A.product(10+t/22*19.9)
 d=ImageDraw.Draw(im);d.rectangle((285,150,1830,245),fill='#17212b')
 T(im,(292,170),'THE BRAND’S OWN SELLER ACCOUNT',31,A.WHITE,True)
 T(im,(292,215),'Forecast / shipment plan / label drafts / tasks / records',21,A.MUTED)
 # No simulated document acknowledgement implies inventory was received by Amazon.
 d.rectangle((277,973,1845,994),fill=NAVY)
 return im

def future(t):
 if t<9:return V.retail(t/9*11.9)
 im=Image.new('RGB',(W,H),NAVY);d=ImageDraw.Draw(im);title(im,'The order reaches a home.','Future vision / participating retail fulfillment')
 panel(im,(110,245,1810,910));d.polygon([(1300,510),(1490,355),(1680,510)],fill='#c6b78f');d.rectangle((1320,510,1660,810),fill='#d9d6bf');d.rectangle((1450,645,1530,810),fill='#516a70')
 d.line((200,835,1720,835),fill='#8b9e91',width=5)
 q=E((t-9)/3);x=420+q*650
 O.draw_person(im,t,x,821,1.1,2,'walk',look=1)
 d.rounded_rectangle((x+25,705,x+77,773),7,fill='#c0a174');T(im,(240,310),'A new customer order, fulfilled through the store.',30,INK,True)
 return im

def closing(t):
 im=Image.new('RGB',(W,H),NAVY);d=ImageDraw.Draw(im)
 T(im,(960,200),'ReRoute',100,PAPER,True,'mt');T(im,(960,350),'Marketplace autopilots for legacy brands.',35,'#bdcfc0',False,'mt')
 T(im,(960,510),'2 brands granted Amazon controls',38,PAPER,True,'mt')
 T(im,(960,590),'Next 30 brands / 18-month target',32,PAPER,False,'mt')
 T(im,(960,715),'RAISING $5M',64,GOLD,True,'mt')
 T(im,(960,860),'Learn more below / follow the money',29,PAPER,True,'mt')
 return im

FUNCS=[opening,boardroom,helpful,classes,queue,war,theft,history,invidica,grandma,product,future,closing]
CUES={0:[(.2,'air',1.4),(2.2,'swish',.4),(5.3,'door',.4),(7,'scanner',.12),(8.9,'click',.07)],1:[(.1,'projector',2),(3,'swish',.3),(6,'paper',.7),(11.9,'knock',.12),(12.2,'knock',.12),(13,'servo',.4)],2:[(.4,'typing',1),(3,'confirm',.2),(5,'paper',.3),(9,'swish',.3)],3:[(.3,'ui',.2),(5.7,'play',.2),(9,'boing',.3),(13.3,'click',.07)],4:[(.8,'paper',.25),(1.5,'coin',.3),(6.8,'portal',.5),(10.4,'portal',.5),(14.1,'portal',.5),(17.7,'standoff',2.0)],5:[(.3,'click',.06),(.7,'impact',.4),(2.3,'drop',.2),(5,'drop',.2),(8.2,'stamp',.2)],6:[(1,'drop',.15),(4.2,'scanner',.12),(5,'step',.15),(5.6,'step',.15),(6.2,'step',.15),(7.4,'portal',.5),(8.3,'stamp',.18)],7:[(.2,'swish',.3),(4,'paper',.25),(8,'confirm',.2)],8:[(1,'pop',.1),(2.3,'pop',.1),(3.5,'pop',.1),(6,'swish',.3),(8,'confirm',.2)],9:[(1,'click',.07),(2.4,'click',.07),(5.6,'confirm',.2)],10:[(.3,'typing',.8),(2,'servo',.4),(5,'ui',.2),(8,'confirm',.2),(12,'typing',.8),(15.4,'paper',.3),(19,'confirm',.25)],11:[(.6,'confirm',.2),(2,'paper',.3),(4.8,'scanner',.12),(6,'printer',.6),(8,'door',.3),(9.5,'step',.15),(10.2,'step',.15)],12:[(.2,'confirm',.3)]}
def audio(index,duration):
 signal=np.zeros((round(duration*48000),2),np.float32)
 for at,kind,dur in CUES[index]:
  samples=FX.synth(kind,dur)*(.13 if kind!='standoff' else .09);start=round(at*48000);samples=samples[:len(signal)-start]
  signal[start:start+len(samples)]+=samples[:,None]*.707
 p=R/f'{index:02}.wav'
 with wave.open(str(p),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(48000);w.writeframes((np.clip(signal,-.8,.8)*32767).astype('<i2').tobytes())
 return p

def frame(index,t):
 im=FUNCS[index](t).convert('RGB');d=ImageDraw.Draw(im)
 d.rectangle((0,994,W,H),fill='#101925')
 # Draft narration appears as captions; no voiceover is synthesized.
 lines=textwrap.wrap(BEATS[index]['vo_draft'],width=108)
 for j,line in enumerate(lines):T(im,(960,1008+j*32),line,25,PAPER,False,'mt')
 return im

def render_scene(index):
 b=BEATS[index];dur=b['end']-b['start'];tmp=R/f'{index:02}-picture.mp4';out=R/f'{index:02}.mp4';start=time.monotonic()
 proc=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','24','-i','pipe:0','-an','-c:v','libx264','-preset','slow','-b:v','8M','-maxrate','10M','-bufsize','16M','-profile:v','high','-level','4.1','-threads','2','-pix_fmt','yuv420p',str(tmp)],stdin=subprocess.PIPE)
 try:
  for k in range(dur*FPS):
   proc.stdin.write(frame(index,k/FPS).tobytes())
   if k%(FPS*4)==0:print(json.dumps({'scene':index+1,'frame':k,'total':dur*FPS}),flush=True)
  proc.stdin.close()
  if proc.wait()!=0:raise RuntimeError('encode failed')
 except BaseException:proc.kill();proc.wait();raise
 wav=audio(index,dur)
 subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-i',str(tmp),'-i',str(wav),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','160k','-af',f'apad,atrim=duration={dur}','-t',str(dur),str(out)],check=True)
 tmp.unlink();wav.unlink();print('COMPLETE',index+1,round(time.monotonic()-start,1),flush=True);return str(out)

def main():
 R.mkdir(exist_ok=True);(R/'state.json').write_text(json.dumps({'status':'rendering','seconds':180,'provider_calls':0,'voiceover':False}))
 with concurrent.futures.ProcessPoolExecutor(max_workers=4) as pool:list(pool.map(render_scene,range(13)))
 (R/'concat.txt').write_text(''.join(f"file '{i:02}.mp4'\n" for i in range(13)))
 target=R/'reroute-founder-v5.mp4'
 subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-f','concat','-safe','0','-i',str(R/'concat.txt'),'-map','0:v','-map','0:a','-c:v','copy','-af','apad,atrim=duration=180,asetpts=PTS-STARTPTS','-c:a','aac','-b:a','160k','-t','180','-movflags','+faststart',str(target)],check=True)
 subprocess.run(['ffmpeg','-v','error','-nostdin','-i',str(target),'-f','null','-'],check=True)
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries','stream=codec_type,width,height,r_frame_rate,nb_read_frames,duration','-of','json',str(target)]));v=next(s for s in probe['streams'] if s['codec_type']=='video');a=next(s for s in probe['streams'] if s['codec_type']=='audio')
 assert(v['width'],v['height'],v['r_frame_rate'],int(v['nb_read_frames']))==(1920,1080,'24/1',4320),v
 assert abs(float(a['duration'])-180)<.15,a
 receipt={'status':'complete','seconds':180,'provider_calls':0,'training':False,'rendered_remotely':True,'voiceover':False,'sound':'procedural effects','sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'bytes':target.stat().st_size,'streams':probe['streams'],'full_decode':'passed','creative_status':'rendered draft; not a Higgsfield-quality or final-art claim'}
 (R/'verification.json').write_text(json.dumps(receipt,indent=2));(R/'state.json').write_text(json.dumps(receipt,indent=2));print('V5 COMPLETE',flush=True)
if __name__=='__main__':
 if '--stills' in sys.argv:
  for i,b in enumerate(BEATS):frame(i,(b['end']-b['start'])*.65).save(R/f'review-{i+1:02}.jpg',quality=88)
 else:
  try:main()
  except BaseException as e:(R/'state.json').write_text(json.dumps({'status':'failed','error':str(e)}));raise
