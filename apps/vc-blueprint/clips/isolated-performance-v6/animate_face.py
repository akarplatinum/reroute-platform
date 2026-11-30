from pathlib import Path
from PIL import Image,ImageDraw,ImageChops
import json,math,subprocess
R=Path(__file__).parent;meta=json.loads((R/'face-rig.json').read_text());W,H,FPS=1280,704,24
base=Image.open(R/'face-eyeless.png').convert('RGBA').resize((W*2,H*2),Image.Resampling.LANCZOS)
eyes=[Image.open(R/f'eye-{i}.png').convert('RGBA').resize((m['w']*2,m['h']*2),Image.Resampling.LANCZOS) for i,m in enumerate(meta['eyes'])]
def ease(x):x=max(0,min(1,x));return x*x*(3-2*x)
def render(t,long=False):
 im=base.copy()
 if long:
  left=ease((t-.32)/.095)*(1-ease((t-2.1)/.13));right=ease((t-2.1)/.13)
 else:left=ease((t-.32)/.095);right=0
 def blink_phase(x):
  if x<.68:return 0
  if x<.78:return ease((x-.68)/.10)
  if x<.86:return 1
  if x<.99:return 1-ease((x-.86)/.13)
  return 0
 close=blink_phase(t)
 if long:close=max(close,blink_phase(t-2.15))
 for i,m in enumerate(meta['eyes']):
  eye=eyes[i];w,h=eye.size
  if close>=.96:
   d=ImageDraw.Draw(im);cx=(m['x']+m['w']*.5)*2;cy=(m['y']+m['h']*.5)*2
   d.arc((cx-w*.39,cy-10,cx+w*.39,cy+10),0,180,fill=(28,56,48,255),width=6)
   continue
  op=max(.005,1-close);hh=max(1,round(h*op))
  layer=Image.new('RGBA',(w,h));white=eye.resize((w,hh),Image.Resampling.LANCZOS);layer.alpha_composite(white,(0,(h-hh)//2))
  pupil=Image.new('RGBA',(w,h));d=ImageDraw.Draw(pupil);px,py,pr=m['pupil'];tx=m['w']*.5-21;rx=m['w']*.5+21
  x=(px*(1-left-right)+tx*left+rx*right)*2;y=py*2;r=pr*2
  d.ellipse((x-r,y-r,x+r,y+r),fill=(25,15,14,255));pupil.putalpha(ImageChops.multiply(pupil.getchannel('A'),layer.getchannel('A')));layer.alpha_composite(pupil)
  im.alpha_composite(layer,(m['x']*2,m['y']*2))
 return im.convert('RGB').resize((W,H),Image.Resampling.LANCZOS)
def video(name,count,long):
 p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-crf','17','-preset','medium','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(R/name)],stdin=subprocess.PIPE)
 for n in range(count):
  frame=render(n/FPS,long)
  if not long and n in [0,8,10,19,23,32]:frame.save(R/f'controlled-{n:03d}.png')
  p.stdin.write(frame.tobytes())
 p.stdin.close();assert p.wait()==0
video('controlled-glance.mp4',33,False);video('controlled-performance.mp4',96,True)
sheet=Image.new('RGB',(1280,1056))
for k,n in enumerate([0,8,10,19,23,32]):sheet.paste(Image.open(R/f'controlled-{n:03d}.png').resize((640,352)),((k%2)*640,(k//2)*352))
sheet.save(R/'controlled-contact.jpg',quality=94)
print('Controlled source-face performances rendered.')
