from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import json,math,subprocess
R=Path(__file__).parent
meta=json.loads((R/'bird-rig.json').read_text()); sprites=[Image.open(R/f'bird-assets/bird-{i}-smooth-2x.png').convert('RGBA') for i in range(4)]
font='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
F=ImageFont.truetype(font,28);SM=ImageFont.truetype(font,18);PRICE=ImageFont.truetype(font,26)
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r','24','-i','-','-an','-c:v','libx264','-crf','18','-preset','medium','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(R/'bird-motion-proof.mp4')],stdin=subprocess.PIPE)
def smooth(v):v=max(0,min(1,v));return v*v*(3-2*v)
for frame in range(144):
 t=frame/24;im=Image.new('RGB',(1280,720),(26,28,38));d=ImageDraw.Draw(im)
 d.text((640,72),'One listing. More sellers arrive.',font=F,fill=(235,225,204),anchor='mm')
 d.rectangle((90,240,1190,245),fill=(98,96,91))
 d.rectangle((0,614,1280,620),fill=(154,143,120));d.rectangle((0,621,1280,626),fill=(69,69,73))
 for j,m in enumerate(meta):
  arrival=[-1,1.75,2.15,2.55][j]
  if t<arrival:continue
  reveal=smooth((t-arrival)/.22) if j else 1
  sp=sprites[j].copy();sd=ImageDraw.Draw(sp)
  # Each pair deliberately looks toward its neighbour, with independent reaction timing.
  gaze=(1 if j%2==0 else -1)*smooth((t-2.85-j*.12)/.4)
  blink_centers=[1.1+j*.24,4.35+j*.18]
  close=max(max(0,1-abs(t-b)/.105) for b in blink_centers)
  for ex,ey in m['eyes']:
   x,y=ex*2,ey*2;ry=max(1,20*(1-close))
   sd.ellipse((x-16,y-ry,x+16,y+ry),fill=(245,237,211,255))
   if close<.8:
    px=x+gaze*6;sd.ellipse((px-6,y-6,px+6,y+6),fill=(35,38,43,255))
  # Only the seller receiving the illustrative sale hops; all others stay planted.
  hop=0;sy=1
  if j==0:
   u=(t-1.05)/.65
   if 0<=u<=1:hop=29*math.sin(math.pi*u)
   if 0.9<t<1.05:sy=1-.045*math.sin(math.pi*(t-.9)/.15)
   if 1.7<t<1.93:sy=1-.035*math.sin(math.pi*(t-1.7)/.23)
  w,h=m['size'];sp=sp.resize((max(1,round(w*reveal)),max(1,round(h*sy*reveal))),Image.Resampling.LANCZOS)
  cx=250+260*j;im.paste(sp,(cx-sp.width//2,round(614-sp.height-hop)),sp)
  # Composited tags remain independent of the characters and cannot become faces.
  tag=Image.new('RGBA',(130,100));td=ImageDraw.Draw(tag)
  td.line((65,0,65,24),fill=(151,145,131),width=2)
  td.rounded_rectangle((12,24,118,80),radius=5,fill=(231,217,184))
  td.text((65,53),['$35','$33','$31','$29'][j],font=PRICE,fill=(43,44,48),anchor='mm')
  angle=3*math.exp(-max(0,t-1.8)*1.3)*math.sin((t-1.8)*7+j) if t>1.8 else 0
  tag=tag.rotate(angle,resample=Image.Resampling.BICUBIC,expand=False,center=(65,0))
  im.paste(tag,(cx-65,245),tag)
 if .4<t<1.1:
  q=smooth((t-.4)/.7);x=round(640-390*q);y=round(155+150*q)
  d=ImageDraw.Draw(im);d.ellipse((x-15,y-15,x+15,y+15),fill=(218,163,62),outline=(246,216,143),width=2);d.text((x,y),'$',font=SM,fill=(65,53,35),anchor='mm')

 if .85<t<1.7:
  d=ImageDraw.Draw(im);d.text((250,343),'Order received',font=SM,fill=(235,225,204),anchor='mm')
 if frame in [0,32,48,60,83,120]:im.save(R/f'bird-motion-{frame:03d}.png')
 p.stdin.write(im.tobytes())
p.stdin.close();assert p.wait()==0
sheet=Image.new('RGB',(1280,1080))
for k,n in enumerate([0,32,48,60,83,120]):sheet.paste(Image.open(R/f'bird-motion-{n:03d}.png').resize((640,360)),((k%2)*640,(k//2)*360))
sheet.save(R/'bird-motion-contact.jpg',quality=94)
(R/'BIRD-MOTION-MANIFEST.json').write_text(json.dumps({'status':'internal unapproved quality study','duration_seconds':6,'fps':24,'resolution':[1280,720],'audio':False,'method':'cleaned generated artwork with deterministic facial, tag and sale-reaction animation','sequence':'original seller receives illustrative sale; three new sellers appear; reciprocal standoff', 'not_complete':['full opener','voiceover','distinct cast identities','full-speed human playback review'],'reference':'original navy video; rough storyboard excluded'},indent=2))
print(R/'bird-motion-proof.mp4')
