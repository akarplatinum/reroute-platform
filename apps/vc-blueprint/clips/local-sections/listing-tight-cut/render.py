"""One continuous shared-listing shot. Native vectors and one settlement event."""
from pathlib import Path
from functools import lru_cache
import sys,importlib.util,math,io,json,time,subprocess,hashlib,wave
import numpy as np
from PIL import Image,ImageDraw
import cairosvg
R=Path(__file__).resolve().parent;B=R.parent
sp=importlib.util.spec_from_file_location('art',B/'ending-art/render.py');u=importlib.util.module_from_spec(sp);sp.loader.exec_module(u)
sys.path.insert(0,str(B));import next_three as story
W,H,FPS,DURATION=1920,1080,24,9
INK='#243442';NAVY='#142131';PAPER='#f5f0e2';MUTED='#6a7b73';RED='#df745f';GREEN='#5b7f69';GOLD='#dfbb73'
SELLERS=[dict(i=0,name='Quail Supply',source='Wholesale stock',price=35,at=-1,x=305),dict(i=1,name='Quick Flip',source='Retail clearance',price=33,at=1.4,x=740),dict(i=3,name='Night Market',source='Stolen inventory',price=30,at=3.2,x=1175),dict(i=4,name='Fake Outlet',source='Counterfeit product',price=29,at=5.0,x=1610)]
E=u.ease;txt=u.text
@lru_cache(maxsize=24)
def actor(i,look,blink,face):
 t={0:.7,1:3.16,3:3.84,4:4.18}[i] if blink else 2.5
 art=story.a.rig.bird(i,t,0,0,1,face,look,.3)
 # A counterfeit marker stays on a visible bird, never becomes a separate box.
 if i==4:
  import re
  art=re.sub(r'<g transform="rotate\(-9 -35 -70\)">.*?</g>','<path d="M-47 -86 l25 19 m-25 0 l25 -19" stroke="#b86159" stroke-width="4"/>',art)
 return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-120 -235 240 260">'+art+'</svg>').encode(),output_width=324,output_height=351))).convert('RGBA')
@lru_cache(maxsize=1)
def stage():
 im=Image.new('RGB',(W,H),NAVY);d=ImageDraw.Draw(im)
 txt(im,(83,35),'ONE PRODUCT PAGE. SEPARATE SELLER OFFERS.',30,u.WHITE,True)
 u.rounded(im,(82,100,1838,493),PAPER,22)
 u.rounded(im,(108,123,423,467),'#dce1cd',15)
 art=story.a.bottle(0,0,1)
 bottle=Image.open(io.BytesIO(cairosvg.svg2png(bytestring=('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-60 -155 120 170">'+art+'</svg>').encode(),output_width=171,output_height=242))).convert('RGBA')
 u.paste(im,bottle,181,167)
 txt(im,(457,126),'EVERYDAY ESSENTIAL',29,INK,True)
 txt(im,(457,167),'Same catalog entry. Each seller controls its own offer.',21,MUTED)
 txt(im,(479,215),'SELLER',15,MUTED,True);txt(im,(947,215),'ILLUSTRATIVE INVENTORY SOURCE',15,MUTED,True);txt(im,(1717,215),'PRICE',15,MUTED,True,'rt')
 d.rectangle((0,524,W,994),fill='#faf7ee')
 d.line((144,950,1776,950),fill='#d8ded1',width=2)
 txt(im,(1803,963),'Sources shown for explanation; not marketplace disclosures.',14,MUTED,False,'rt')
 return im

def frame(t):
 im=stage().copy();d=ImageDraw.Draw(im);winner=t>=6.3
 for row,s in enumerate(SELLERS):
  i=s['i'];elapsed=t-s['at'];q=1 if s['at']<0 else E(elapsed/.4)
  if elapsed<0:continue
  yy=245+row*53
  if winner and i==1:u.rounded(im,(459,yy-4,1778,yy+44),'#cedfca',9)
  elif q:u.rounded(im,(459,yy-4,1778,yy+44),'#e7e8db',9)
  layer=Image.new('RGBA',(1310,47));txt(layer,(19,5),s['name'],22,INK,True);txt(layer,(489,7),s['source'],19,'#98574e' if i in [3,4] else MUTED)
  txt(layer,(1261,4),f"${s['price']:.2f}",25,INK,True,'rt')
  u.paste(im,layer,459+18*(1-q),yy,q)
  x=s['x'];floor=899
  # Portal anticipation, damped landing and gaze changes play in one anchored world.
  if 0<=elapsed<.78:
   v=elapsed/.78;rx=80+55*math.sin(v*math.pi);ry=11+12*math.sin(v*math.pi)
   d.ellipse((x-rx,floor-ry,x+rx,floor+ry),outline=RED,width=3)
   for k in range(5):
    xx=x-85+k*42;d.line((xx,640-v*42,xx,620-v*42),fill=GOLD,width=2)
  a=1 if s['at']<0 else E(elapsed/.3)
  land=0 if s['at']<0 else -44*(1-E(elapsed/.45))+7*math.sin(min(1,elapsed/.7)*math.pi*2)*max(0,1-elapsed/.7)
  face=1 if i in [0,1] else -1
  look=round(E((t-5.9)/.45)*6)/6
  blink=abs((t+s['i']*.31)%3.1-1.7)<.065
  p=actor(i,look,blink,face)
  # Quick Flip reacts once, when this single order is awarded.
  hop=13*math.sin(math.pi*(t-6.6)/.55) if i==1 and 6.6<t<7.15 else 0
  if a:
   shadow=95*(.8+.2*a);d.ellipse((x-shadow,floor+1,x+shadow,floor+16),fill='#e2e4d6')
   u.paste(im,p,x-162,floor-317+land-hop,a)
  txt(im,(x,915),s['name'],23,INK,True,'mt')
  if winner and i==1:
   u.rounded(im,(x-112,544,x+112,582),GREEN,19);txt(im,(x,554),'ORDER RECEIVED' if t>8.15 else 'THIS ORDER',17,u.WHITE,True,'mt')
 # Exactly one order and one net-settlement animation, awarded to the same seller.
 if winner:
  txt(im,(478,458),'SELECTED FOR THIS ORDER: QUICK FLIP',16,GREEN,True)
 if 6.6<=t<=8.15:
  q=E((t-6.6)/1.55);x=(1-q)**2*1518+2*(1-q)*q*1160+q*q*740;y=(1-q)**2*324+2*(1-q)*q*491+q*q*721
  d.ellipse((x-22,y-22,x+22,y+22),fill=GOLD,outline='#b99d61',width=2);txt(im,(x,y-13),'$',28,INK,True,'mt')
  txt(im,(1126,552),'PAYOUT AFTER FEES',17,GREEN,True,'mt')
 d.rectangle((0,994,W,H),fill='#0d131b')
 cap='One product page. Separate seller offers.' if t<2.6 else 'New sellers join the existing listing with their own inventory and prices.' if t<6.3 else 'The selected seller receives the marketplace payout, after deductions.'
 txt(im,(960,1024),cap,27,u.WHITE,False,'mt')
 return im

def sound():
 sp=importlib.util.spec_from_file_location('fx',B/'polished-1080/sound-design/build.py');fx=importlib.util.module_from_spec(sp);sp.loader.exec_module(fx)
 out=np.zeros((DURATION*fx.SR,2),dtype=np.float32)
 events=[(.05,'swish',.3,.13,0),(1.4,'portal',.55,.18,-.25),(1.78,'land',.18,.13,-.25),(3.2,'portal',.55,.18,.3),(3.58,'land',.18,.13,.3),(5,'portal',.55,.18,.7),(5.38,'land',.18,.13,.7),(6.3,'click',.065,.15,-.2),(6.6,'coin',.32,.18,-.25),(8.15,'confirm',.19,.12,-.25)]
 for at,kind,dur,amp,pan in events:
  v=fx.synth(kind,dur)*amp;start=round(at*fx.SR);angle=(pan+1)*math.pi/4;out[start:start+len(v),0]+=v*math.cos(angle);out[start:start+len(v),1]+=v*math.sin(angle)
 with wave.open(str(R/'listing-effects.wav'),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(fx.SR);w.writeframes((out*32767).astype('<i2').tobytes())
 (R/'cues.json').write_text(json.dumps(events,indent=2))

def render():
 sound();start=time.monotonic();target=R/'shared-listing.mp4';tmp=R/'listing-picture.mp4'
 cmd=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1920x1080','-framerate','24','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','17','-threads','1','-pix_fmt','yuv420p',str(tmp)]
 with (R/'encode.log').open('w') as log:
  p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=log)
  try:
   for k in range(216):
    p.stdin.write(frame(k/24).tobytes())
    if k%48==0:print(json.dumps({'frame':k,'total':216,'elapsed':round(time.monotonic()-start,1)}),flush=True)
   p.stdin.close();assert p.wait()==0
  except BaseException:p.kill();p.wait();raise
 subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-i',str(tmp),'-i',str(R/'listing-effects.wav'),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-t','9','-movflags','+faststart',str(target)],check=True)
 tmp.unlink();(R/'manifest.json').write_text(json.dumps(dict(seconds=9,fps=24,dimensions=[1920,1080],settlement_events=1,voiceover=False,provider_calls=0,sha256=hashlib.sha256(target.read_bytes()).hexdigest(),render_seconds=round(time.monotonic()-start,1)),indent=2));print('shared listing complete',flush=True)
if __name__=='__main__':
 if '--stills' in sys.argv:
  for t in [.7,2,4,5.7,7.2,8.7]:frame(t).save(R/f'frame-{t:04.1f}.png')
 else:render()
