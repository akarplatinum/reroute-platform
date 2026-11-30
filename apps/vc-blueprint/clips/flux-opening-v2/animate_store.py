from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import subprocess,math,json
root=Path(__file__).parent
W,H,FPS,SECONDS=1280,720,24,6
navy=(26,28,38)
base=Image.open(root/'retail-keyframe-refined.png').convert('RGB')
d=ImageDraw.Draw(base)
for box in [(255,75,410,153),(985,160,1155,235)]:d.rectangle(box,fill=navy)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17)
d.text((642,246),'CORNER MARKET',font=font,fill=(49,57,61),anchor='mm')
left=Image.open(root/'cloud-left.png').convert('RGBA');right=Image.open(root/'cloud-right.png').convert('RGBA')
out=root/'retail-motion-proof.mp4'
cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-crf','18','-preset','medium','-threads','2','-pix_fmt','yuv420p','-movflags','+faststart',str(out)]
p=subprocess.Popen(cmd,stdin=subprocess.PIPE)
for i in range(FPS*SECONDS):
 t=i/(FPS*SECONDS-1);ease=t*t*(3-2*t)
 im=base.copy().convert('RGBA')
 im.alpha_composite(left,(round(255+26*t),75));im.alpha_composite(right,(round(985-18*t),160))
 z=1+.065*ease;cx,cy=640,420
 im=im.convert('RGB').transform((W,H),Image.Transform.AFFINE,(1/z,0,cx*(1-1/z),0,1/z,cy*(1-1/z)),resample=Image.Resampling.BICUBIC)
 if i in [0,48,96,143]:im.save(root/f'motion-frame-{i:03d}.png')
 p.stdin.write(im.tobytes())
p.stdin.close()
if p.wait()!=0:raise SystemExit('Video encode failed')
(root/'MOTION-MANIFEST.json').write_text(json.dumps({'duration':SECONDS,'fps':FPS,'native_size':[W,H],'frames':FPS*SECONDS,'method':'generated raster scene with corrected palette, independent clouds, eased camera push; no generative video','character_animation':False,'audio':False,'reference':'original navy animation; storyboard sketches excluded','status':'unapproved internal quality test'},indent=2))
print(out)
