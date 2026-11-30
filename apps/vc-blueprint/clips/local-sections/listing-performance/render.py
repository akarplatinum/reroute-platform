"""One continuous shared-listing shot. Native vectors and one settlement event."""
from pathlib import Path
from functools import lru_cache
import sys,importlib.util,math,io,json,time,subprocess,hashlib,wave,re
import numpy as np
from PIL import Image,ImageDraw
import cairosvg
R=Path(__file__).resolve().parent;B=R.parent
sp=importlib.util.spec_from_file_location('art',B/'ending-art/render.py');u=importlib.util.module_from_spec(sp);sp.loader.exec_module(u)
sys.path.insert(0,str(B));import next_three as story
W,H,FPS,DURATION=1920,1080,24,13
INK='#243442';NAVY='#142131';PAPER='#f5f0e2';MUTED='#6a7b73';RED='#df745f';GREEN='#5b7f69';GOLD='#dfbb73'
SELLERS=[dict(i=0,name='Quail Supply',source='Wholesale stock',price=35,at=-1,x=305),dict(i=1,name='Quick Flip',source='Retail clearance',price=33,at=1.4,x=740),dict(i=3,name='Night Market',source='Stolen inventory',price=30,at=3.2,x=1175),dict(i=4,name='Fake Outlet',source='Counterfeit product',price=29,at=5.0,x=1610)]
E=u.ease;txt=u.text
def bird_art(i,look,blink,face,expression=0):
 t={0:.7,1:3.16,3:3.84,4:4.18}[i] if blink and expression==0 else 2.5
 art=story.a.rig.bird(i,t,0,0,1,face,look,0)
 if i==4:
  art=re.sub(r'<g transform="rotate\(-9 -35 -70\)">.*?</g>','<path d="M-47 -86 l25 19 m-25 0 l25 -19" stroke="#b86159" stroke-width="4"/>',art)
 if expression:
  brows=''
  for eye,ex in enumerate([9,36]):
   ey=-150+(3 if i==1 and eye==1 else 0)
   left=ey-10.5+(6.5 if eye==0 else 12.5)*expression
   right=ey-10.5+(12.5 if eye==0 else 6.5)*expression
   bottom=ey+10.5-5.5*expression
   shape=f'M{ex-10} {left} L{ex+10} {right} Q{ex+9} {bottom} {ex} {bottom} Q{ex-9} {bottom} {ex-10} {left}Z'
   old=f'<ellipse cx="{ex}" cy="{ey}" rx="10" ry="10.5" fill="{story.a.CREAM}"/>'
   assert old in art,(i,eye)
   art=art.replace(old,f'<path d="{shape}" fill="{story.a.CREAM}"/>')
   art=art.replace(f'<ellipse cx="{ex}" cy="{ey}" rx="10" ry="10.5"/>',f'<path d="{shape}"/>')
   brows+=f'<path d="M{ex-11} {left-3} L{ex+11} {right-3}" fill="none" stroke="#172630" stroke-width="{2.6*expression}" stroke-linecap="round"/>'
  # Add brows inside the face/body transforms so mirrored birds keep coherent eyes.
  art=art.replace('</g>',brows+'</g>',1)
 return art
@lru_cache(maxsize=20)
def actor(i,look,blink,face,expression=0):
 art=bird_art(i,look,blink,face,expression)
 return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-120 -235 240 260">'+art+'</svg>').encode(),output_width=324,output_height=351))).convert('RGBA')
@lru_cache(maxsize=16)
def portrait(i,look,expression,face):
 art=bird_art(i,look,False,face,expression)
 return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=('<svg xmlns="http://www.w3.org/2000/svg" viewBox="-110 -240 220 213">'+art+'</svg>').encode(),output_width=420,output_height=407))).convert('RGBA')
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

def listing_frame(t):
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
  expression=round(E((t-(7.45 if i==0 else 8.15))/.65)*4)/4 if i!=1 else 0
  p=actor(i,look,blink,face,expression)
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

@lru_cache(maxsize=1)
def glare_background():
 im=listing_frame(8.99);d=ImageDraw.Draw(im)
 d.rectangle((0,0,W,90),fill=NAVY)
 txt(im,(83,35),'ONE LISTING. FOUR RIVALS.',30,u.WHITE,True)
 d.rectangle((0,524,W,994),fill='#faf7ee')
 return im

def standoff_frame(t):
 v=t-9;im=glare_background().copy();d=ImageDraw.Draw(im)
 colors=['#e6ddc6','#d4dfcd','#e7d2c1','#d9e0dd']
 for j,s in enumerate(SELLERS):
  q=E((v-j*.11)/.25)
  if q<=0:continue
  face=1 if j%2==0 else -1
  # A small anticipatory glance becomes a held, narrowed-eye confrontation.
  look=round((.65+.35*E((v-.18-j*.06)/.5))*8)/8
  expression=round((.45+.55*E((v-.1-j*.07)/.65))*8)/8
  layer=Image.new('RGBA',(420,410));u.rounded(layer,(0,0,419,409),colors[j],16)
  pic=portrait(s['i'],look,expression,face)
  u.paste(layer,pic,0,13+round(math.sin(v*1.5+j)*1.2))
  u.rounded(layer,(0,348,419,409),INK,14)
  txt(layer,(25,365),s['name'],23,u.WHITE,True);txt(layer,(394,364),f"${s['price']}",25,'#ead3a2',True,'rt')
  x=82+j*445
  u.paste(im,layer,x,552+round(15*(1-q)),q)
 # Price-column emphasis motivates the immediate cut into price pressure.
 q=E((v-2.7)/.45)
 if q:
  d.rounded_rectangle((1620,239,1761,450),11,outline=RED,width=2)
  # A short line clarifies the causal turn, with no second sale or payout.
  txt(im,(1802,500),'Same demand. More competing offers.',18,RED,True,'rt')
 d.rectangle((0,994,W,H),fill='#0d131b')
 txt(im,(960,1024),'One listing. Competing sellers. Pressure on the same sale.',27,u.WHITE,False,'mt')
 return im

def frame(t):return listing_frame(t) if t<9 else standoff_frame(t)

def sound():
 sp=importlib.util.spec_from_file_location('fx',B/'polished-1080/sound-design/build.py');fx=importlib.util.module_from_spec(sp);sp.loader.exec_module(fx)
 out=np.zeros((DURATION*fx.SR,2),dtype=np.float32)
 events=[(.05,'swish',.3,.13,0),(1.4,'portal',.55,.18,-.25),(1.78,'land',.18,.13,-.25),(3.2,'portal',.55,.18,.3),(3.58,'land',.18,.13,.3),(5,'portal',.55,.18,.7),(5.38,'land',.18,.13,.7),(6.3,'click',.065,.15,-.2),(6.6,'coin',.32,.18,-.25),(8.15,'confirm',.19,.12,-.25)]
 for at,kind,dur,amp,pan in events:
  v=fx.synth(kind,dur)*amp;start=round(at*fx.SR);angle=(pan+1)*math.pi/4;out[start:start+len(v),0]+=v*math.cos(angle);out[start:start+len(v),1]+=v*math.sin(angle)
 with wave.open(str(B/'polished-1080/sound-design/effects-master.wav'),'rb') as original:
  assert original.getframerate()==fx.SR and original.getnchannels()==2 and original.getsampwidth()==3
  original.setpos(102*fx.SR);raw=np.frombuffer(original.readframes(4*fx.SR),dtype=np.uint8).reshape(-1,3)
  signed=raw[:,0].astype(np.int32)|(raw[:,1].astype(np.int32)<<8)|(raw[:,2].astype(np.int32)<<16)
  signed=(signed^0x800000)-0x800000
  out[9*fx.SR:13*fx.SR]+=signed.reshape(-1,2)/8388608
 assert np.isfinite(out).all() and np.max(np.abs(out))<1
 with wave.open(str(R/'listing-effects.wav'),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(fx.SR);w.writeframes((out*32767).astype('<i2').tobytes())
 (R/'cues.json').write_text(json.dumps(dict(listing_cues=events,glare_bed=dict(source='approved effects-master.wav',source_start=102,source_end=106,new_start=9),peak=float(np.max(np.abs(out)))),indent=2))

def render():
 sound();start=time.monotonic();target=R/'shared-listing.mp4';tmp=R/'listing-picture.mp4'
 cmd=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1920x1080','-framerate','24','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','17','-threads','1','-pix_fmt','yuv420p',str(tmp)]
 with (R/'encode.log').open('w') as log:
  p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=log)
  try:
   for k in range(DURATION*24):
    p.stdin.write(frame(k/24).tobytes())
    if k%48==0:print(json.dumps({'frame':k,'total':DURATION*24,'elapsed':round(time.monotonic()-start,1)}),flush=True)
   p.stdin.close();assert p.wait()==0
  except BaseException:p.kill();p.wait();raise
 subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-i',str(tmp),'-i',str(R/'listing-effects.wav'),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-t',str(DURATION),'-movflags','+faststart',str(target)],check=True)
 tmp.unlink();(R/'manifest.json').write_text(json.dumps(dict(seconds=DURATION,fps=24,dimensions=[1920,1080],settlement_events=1,voiceover=False,provider_calls=0,sha256=hashlib.sha256(target.read_bytes()).hexdigest(),render_seconds=round(time.monotonic()-start,1)),indent=2));print('shared listing complete',flush=True)
if __name__=='__main__':
 if '--stills' in sys.argv:
  for t in [.7,2,4,5.7,7.2,8.7,9.4,10.5,12.5]:frame(t).save(R/f'frame-{t:04.1f}.png')
 else:render()
