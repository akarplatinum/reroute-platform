"""Bounded acting test: connected low wings, eye-led reactions, weighted landing.
Native authored vectors, not trained weights or storyboard art conditioning.
"""
from pathlib import Path
from html import escape
import math,io,json,subprocess,wave,hashlib,importlib.util,sys
from PIL import Image,ImageDraw
import cairosvg,numpy as np
R=Path(__file__).resolve().parent;B=R.parent;W,H,FPS,SECONDS=1920,1080,24,10
BG='#13202d';INK='#26313a';PAPER='#f7f3e9';RED='#ed665b';GREEN='#507d70';GOLD='#e2b16c'
sp=importlib.util.spec_from_file_location('sound_lab',B/'polished-1080/sound-design/build.py');FX=importlib.util.module_from_spec(sp);sp.loader.exec_module(FX)
def clamp(x):return max(0,min(1,x))
def ease(x):x=clamp(x);return x*x*(3-2*x)
def lerp(a,b,q):return a+(b-a)*q
def rect(x,y,w,h,fill,rx=0,stroke='none',sw=1):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
def path(d,fill='none',stroke='none',sw=2):return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'
def ell(x,y,rx,ry,fill,opacity=1):return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" opacity="{opacity}"/>'
def text(x,y,s,size=24,color=INK,bold=False,anchor='start'):return f'<text x="{x}" y="{y}" font-family="DejaVu Sans" font-size="{size}" fill="{color}" font-weight="{700 if bold else 400}" text-anchor="{anchor}">{escape(s)}</text>'
def reach(t):return ease((t-.62)/.5)*(1-ease((t-2.25)/.65))
def wing_chain(q):
 # Shoulder fixed below the neck; both arm segments keep constant lengths.
 shoulder=(29.,-94.);target=(lerp(46,77,q),lerp(-48,-117,q));dx=target[0]-shoulder[0];dy=target[1]-shoulder[1];upper,lower=39.,39.;dist=min(77.9,max(.1,math.hypot(dx,dy)));angle=math.atan2(dy,dx);alpha=math.acos(dist/(2*upper));elbow=(shoulder[0]+upper*math.cos(angle+alpha),shoulder[1]+upper*math.sin(angle+alpha));wrist=(shoulder[0]+dist*math.cos(angle),shoulder[1]+dist*math.sin(angle));return shoulder,elbow,wrist

def bird(which,t,x,y,scale=2.05,face=1):
 primary='#a67639' if which==0 else '#477c72';breast='#e6bb6e' if which==0 else '#a7c9a5';dark='#77502e' if which==0 else '#31594f'
 age=t-4.7;compression=0
 if which==1 and 0<=age<.2:compression=.9*math.sin(age/.2*math.pi/2)
 elif which==1 and .2<=age<.65:compression=.9*(1-ease((age-.2)/.45))
 if which==0:
  gaze=.5*ease((t-.2)/.15)*(1-ease((t-2.8)/.2))+ease((t-5.04)/.13)
  turn=-9*ease((t-.38)/.3)*(1-ease((t-2.85)/.3))+9*ease((t-5.2)/.25)
  q=reach(t);bodyshift=-4*ease((t-.8)/.3)*(1-ease((t-2.4)/.5))+3*ease((t-5.36)/.3)
 else:
  gaze=-.65+ease((t-6.28)/.15)*1.4;turn=6+6*ease((t-6.46)/.28);q=.08*ease((t-5.5)/.3);bodyshift=0
 c=compression*16;sy=1-.105*compression;sx=1+.05*compression
 s=f'<g transform="translate({x:.3f} {y:.3f}) scale({scale*face} {scale})">'
 # Two visibly planted feet; knees flex while torso compresses.
 for xx in [-23,23]:
  s+=path(f'M{xx} {-39+c*.6} Q{xx+(-6 if xx<0 else 6)} -16 {xx+2} -3 L{xx+15} -3',stroke=dark,sw=5)
 s+=f'<g transform="translate({bodyshift:.3f} {c:.3f}) translate(0 -35) scale({sx:.3f} {sy:.3f}) translate(0 35)">'
 tail=2*ease((t-4.82)/.3)*(1-ease((t-5.2)/.3)) if which else 0
 s+=path(f'M-42 -62 Q-88 {-94-tail*4} -73 -55 Q-64 -29 -39 -38Z',dark)
 s+=path('M-39 -113 Q-59 -82 -46 -43 Q-30 -14 9 -23 Q57 -25 54 -75 Q53 -116 16 -124 Q-19 -132 -39 -113Z',primary)
 s+=path('M3 -111 Q33 -117 42 -80 Q49 -45 18 -31 Q-3 -22 -12 -42 Q-22 -81 3 -111Z',breast)
 # Feather details describe the torso; they do not look like protruding anatomy.
 for j in range(3):s+=path(f'M{-23+j*13} -61 q4 6 9 0',stroke=dark,sw=1.6)
 # Separate neck and head: face never shares the breast/wing contour.
 s+=path('M-17 -117 Q-10 -132 12 -128 L25 -110 Q5 -101 -17 -117Z',primary)
 s+=f'<g transform="rotate({turn:.3f} 0 -128)">'
 s+=path('M-39 -151 C-48 -191 -22 -212 8 -207 C39 -204 53 -183 47 -157 C40 -132 22 -116 -2 -119 C-22 -121 -34 -132 -39 -151Z',primary)
 s+=path('M-21 -192 Q-9 -204 9 -200',stroke=breast,sw=3)
 if which==0:s+=path('M-7 -205 Q-27 -241 -11 -246 Q2 -242 1 -208Z',dark)
 else:s+=path('M-12 -205 Q-18 -225 -3 -215 Q9 -234 15 -212 Q31 -222 29 -202Z',dark)
 blink=abs(t-(2.95 if which==0 else 5.45))<.065
 glare=ease((t-(7 if which==0 else 7.48))/.25)
 for j,(ex,ey) in enumerate([(8,-171),(31,-169+(3 if which else 0))]):
  if blink:s+=path(f'M{ex-8} {ey}q8 3 16 0',stroke=INK,sw=2.2)
  else:
   pupil_y=ey+.5+(-3*ease((t-.2)/.15)*(1-ease((t-2.8)/.2)) if which==0 else 0)
   s+=ell(ex,ey,9,10,PAPER)+ell(ex+gaze*3.2,pupil_y,2.7,3.5,INK)+ell(ex+gaze*3.2-.7,pupil_y-1.2,.6,.8,'white')
  if glare:s+=path(f'M{ex-9} {ey-15+glare*(3 if j==0 else 7)}l17 {glare*(-4 if j else 4)}',stroke=dark,sw=2.4)
 s+=path('M31 -155 Q46 -160 54 -150 L38 -140Z','#d09a52')+path('M38 -147l15-3',stroke=dark,sw=1.3)
 s+='</g>'
 shoulder,elbow,wrist=wing_chain(q)
 # Broad upper wing overlaps a tapered forewing, with visible feather tips.
 s+=path(f'M{shoulder[0]-7} {shoulder[1]-4} Q{elbow[0]+13} {elbow[1]-13} {elbow[0]+9} {elbow[1]+4} L{elbow[0]-7} {elbow[1]+10} Q{shoulder[0]-5} {shoulder[1]+16} {shoulder[0]-7} {shoulder[1]-4}Z',dark)
 s+=path(f'M{elbow[0]-5} {elbow[1]-6} Q{wrist[0]+6} {wrist[1]-9} {wrist[0]+9} {wrist[1]} Q{wrist[0]+3} {wrist[1]+11} {elbow[0]+1} {elbow[1]+9}Z',breast,primary,1.3)
 s+=path(f'M{wrist[0]+1} {wrist[1]-3}l4 5 m-8 -1l4 5',stroke=primary,sw=1.3)
 s+='</g></g>'
 return s

def frame_svg(t):
 s=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}">'
 s+='<defs><linearGradient id="wall" x2="0" y2="1"><stop stop-color="#f0eee5"/><stop offset="1" stop-color="#deded3"/></linearGradient><linearGradient id="floor" x2="0" y2="1"><stop stop-color="#d0d4c7"/><stop offset="1" stop-color="#b3bfb2"/></linearGradient><radialGradient id="portal"><stop stop-color="#e78a6f" stop-opacity=".45"/><stop offset="1" stop-color="#e78a6f" stop-opacity="0"/></radialGradient></defs>'
 s+=rect(0,0,W,H,BG)+text(100,62,'Same product. A new seller.',35,PAPER,True)+text(1820,60,'REROUTE / ACTING TEST',17,'#a9bcb3',False,'end')
 # Catalog above, an internal marketplace stage beneath: same spatial layout throughout.
 s+=rect(100,100,1720,265,PAPER,18)+rect(120,119,180,226,'#dce2d4',12)
 s+=rect(174,177,73,135,'#8bafa1',15)+rect(189,148,43,33,'#c0b895',5)+rect(183,222,55,48,PAPER,4)+text(210,243,'EVERY',10,INK,True,'middle')+text(210,258,'DAY',10,INK,True,'middle')
 s+=text(340,155,'EVERYDAY ESSENTIAL',27,INK,True)+text(340,190,'One product page / separate seller offers',20,'#62776f')
 s+=rect(337,214,1420,56,'#d2ddcc',8)+text(365,250,'Quail Supply',24,INK,True)+text(915,250,'Wholesale inventory',20,'#617369')+text(1714,252,'$35.00',29,INK,True,'end')
 if t>4.7:
  a=ease((t-4.7)/.35);s+=f'<g opacity="{a}">'+rect(337,280,1420,56,'#e1e3d7',8)+text(365,317,'Quick Flip',24,INK,True)+text(915,317,'Retail clearance',20,'#617369')+text(1714,319,'$33.00',29,INK,True,'end')+'</g>'
 s+=rect(100,394,1720,566,'url(#wall)',17)
 # Environmental depth uses a fixed perspective and subdued structural details.
 for x in [135,1770]:s+=rect(x,412,15,415,'#b9c4b7',6)
 s+=path('M100 825 L1820 825 L1820 960 L100 960Z','url(#floor)')
 s+=path('M100 825h1720 M280 960l110-135 M1620 960l-110-135',stroke='#97ac9f',sw=2)
 s+=rect(163,433,231,45,'#e1e5d9',6)+text(278,463,'SELLER FLOOR',17,'#6c8074',True,'middle')
 # Sparse catalog routing lines add purpose without decorative motion noise.
 s+=path('M520 366v26 m810-26v26',stroke='#c2ccbf',sw=3)
 sx,ny=520,908
 # Contact shadow changes only with arrival height; no idle pulse.
 s+=ell(sx,912,121,16,'#839c8b',.3)
 if t>3.75:
  age=t-4.15
  if t<4.7:drop=-36*(1-clamp(age/.55)**2)
  else:drop=0
  q=ease((t-3.75)/.35)*(1-ease((t-5.15)/.4))
  s+=ell(1330,873,230,135,'url(#portal)',q)
  if q:
   s+=f'<ellipse cx="1330" cy="910" rx="{135*q}" ry="{28*q}" fill="none" stroke="#c97760" stroke-width="{4*q}"/>'
   for k in range(7):
    yy=846-(t-3.75)*105-k*15;s+=path(f'M{1245+k*28} {yy}v-16',stroke='#d9b87e',sw=2)
  if t>=4.15:
   s+=ell(1330,912,112+drop*.25,15+drop*.02,'#839c8b',.28)
   opacity=ease((t-4.15)/.16)
   s+=f'<g opacity="{opacity}">'+bird(1,t,1330,ny+drop,2.05,-1)+'</g>'
 s+=bird(0,t,sx,ny)
 # One payout travels from this offer to the reaching wing, then stays attached.
 if .98<t<2.5:
  q=clamp((t-.98)/.85);_,_,wrist=wing_chain(reach(t));tx=sx+(wrist[0]-4*ease((t-.8)/.3)*(1-ease((t-2.4)/.5)))*2.05;ty=ny+wrist[1]*2.05
  if q<1:x=lerp(1500,tx,q);y=lerp(242,ty,q)-math.sin(q*math.pi)*140
  else:x,y=tx,ty
  opacity=1-ease((t-2.3)/.2)
  s+=f'<g opacity="{opacity}" transform="translate({x} {y}) rotate({-12+q*12})">'+rect(-29,-17,58,34,'#a7bd8b',4,stroke='#5d7b59',sw=1.5)+text(0,9,'$',25,'#385e43',True,'middle')+'</g>'
 # One loose feather trails landing, rather than making all body parts oscillate.
 if 4.7<t<6.0:
  q=(t-4.7)/1.3;x=1425+math.sin(q*math.pi)*33;y=700+q*q*175
  s+=f'<g transform="translate({x} {y}) rotate({-40+q*80})">'+path('M-10 0Q0 -19 12 -1Q2 11 -10 0Z','#6f9b85')+'</g>'
 s+=text(520,947,'QUAIL SUPPLY',20,'#496353',True,'middle')
 if t>4.7:s+=text(1330,947,'QUICK FLIP',20,'#496353',True,'middle')
 s+=rect(0,985,1920,95,'#0f1923')
 cap='The original reseller receives a marketplace settlement.' if t<3.65 else 'A new seller joins the same product page.' if t<6.6 else 'The original seller notices. The newcomer catches the look.'
 s+=text(960,1035,cap,27,PAPER,False,'middle')
 return s+'</svg>'

def frame(t):return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=frame_svg(t).encode(),output_width=W,output_height=H))).convert('RGB')
def sound():
 sr=48000;arr=np.zeros((SECONDS*sr,2),np.float32)
 cues=[(.05,'click',.06,.10),(.85,'paper',.18,.11),(1.86,'coin',.22,.12),(3.77,'portal',.7,.16),(4.7,'land',.2,.16),(5.4,'paper',.17,.055)]
 for at,kind,dur,amp in cues:
  a=FX.synth(kind,dur)*amp;i=round(at*sr);a=a[:len(arr)-i];arr[i:i+len(a)]+=a[:,None]*.707
 with wave.open(str(R/'effects.wav'),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(sr);w.writeframes((np.clip(arr,-.9,.9)*32767).astype('<i2').tobytes())
 (R/'cues.json').write_text(json.dumps(cues,indent=2))
def render():
 p=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','24','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','17','-threads','2','-pix_fmt','yuv420p',str(R/'picture.mp4')],stdin=subprocess.PIPE)
 try:
  for k in range(FPS*SECONDS):
   p.stdin.write(frame(k/FPS).tobytes())
   if k%48==0:print('FRAME',k,'/',FPS*SECONDS,flush=True)
  p.stdin.close();assert p.wait()==0
 except BaseException:p.kill();p.wait();raise
 sound();out=R/'reroute-motion-test-v1.mp4'
 subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-i',str(R/'picture.mp4'),'-i',str(R/'effects.wav'),'-map','0:v','-map','1:a','-c:v','copy','-af','apad,atrim=duration=10','-c:a','aac','-b:a','160k','-t','10','-movflags','+faststart',str(out)],check=True)
 subprocess.run(['ffmpeg','-v','error','-nostdin','-i',str(out),'-f','null','-'],check=True)
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries','stream=codec_type,width,height,r_frame_rate,nb_read_frames,duration','-of','json',str(out)]));v=next(s for s in probe['streams'] if s['codec_type']=='video');a=next(s for s in probe['streams'] if s['codec_type']=='audio');assert(v['width'],v['height'],v['r_frame_rate'],int(v['nb_read_frames']))==(1920,1080,'24/1',240);assert abs(float(a['duration'])-10)<.1
 receipt={'status':'complete','seconds':10,'sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'bytes':out.stat().st_size,'streams':probe['streams'],'provider_calls':0,'training':False,'full_decode':'passed','creative_approval':'pending Sean review'};(R/'verification.json').write_text(json.dumps(receipt,indent=2));print('COMPLETE',json.dumps(receipt),flush=True)
def check_geometry():
 for i in range(101):
  shoulder,elbow,wrist=wing_chain(i/100)
  assert abs(math.dist(shoulder,elbow)-39)<1e-6
  assert abs(math.dist(elbow,wrist)-39)<1e-6
 assert wing_chain(0)[0][1]>-119+20
 assert 908-2.05*240-36>365+12  # conservative crest-to-catalog clearance
 return {'connected_limb_samples':101,'fixed_segment_length':39,'resting_shoulder_below_head':True}

if __name__=='__main__':
 print('GEOMETRY',json.dumps(check_geometry()),flush=True)
 if '--stills' in sys.argv:
  times=[0,.7,1.85,2.4,4.4,4.74,5.05,5.4,6.6,8.5]
  for i,t in enumerate(times):frame(t).save(R/f'still-{i:02}.jpg',quality=90)
  (R/'sample-times.json').write_text(json.dumps(times))
 else:render()
