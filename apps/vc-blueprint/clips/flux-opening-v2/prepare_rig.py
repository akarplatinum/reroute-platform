from PIL import Image,ImageDraw,ImageFilter
from pathlib import Path
from collections import deque
import json,math
root=Path(__file__).parent;out=root/'bird-assets';out.mkdir(exist_ok=True)
src=Image.open(root/'bird-lineup.jpg').convert('RGB');box=(145,325,383,625);c=src.crop(box);w,h=c.size;px=c.load();mask=bytearray(w*h)
for y in range(h):
 for x in range(w):
  r,g,b=px[x,y];on=max(abs(r-26),abs(g-48),abs(b-61))>23
  if y+box[1]>=605:on=on and r>140 and r>g*1.5 and g>b*1.4
  mask[y*w+x]=on
q=deque([(260-box[0],470-box[1])]);seen=set()
while q:
 x,y=q.popleft()
 if x<0 or y<0 or x>=w or y>=h:continue
 k=y*w+x
 if k in seen or not mask[k]:continue
 seen.add(k);q.extend(((x-1,y),(x+1,y),(x,y-1),(x,y+1)))
rgba=Image.new('RGBA',(w,h))
for k in seen:
 y,x=divmod(k,w);rgba.putpixel((x,y),(*px[x,y],255))
bbox=rgba.getbbox();rgba=rgba.crop(bbox);origin=(box[0]+bbox[0],box[1]+bbox[1]);rgba.save(out/'source-gold.png')
# Color roles are measured from the generated gold bird, not traced from the reference.
protos=[(226,130,70),(249,208,152),(167,96,54),(249,141,32)]
palettes=[[(141,99,43),(218,163,62),(157,113,43),(174,116,57)],[(63,100,87),(119,157,134),(64,104,87),(174,116,57)],[(139,73,61),(210,116,90),(148,77,64),(174,116,57)],[(91,88,109),(143,137,158),(89,84,106),(174,116,57)]]
meta=[]
for i,palette in enumerate(palettes):
 im=rgba.copy();ip=im.load()
 for y in range(im.height):
  for x in range(im.width):
   r,g,b,a=ip[x,y]
   if not a:continue
   j=min(range(4),key=lambda j:sum((v-u)**2 for v,u in zip((r,g,b),protos[j])))
   if y+origin[1]>=586:j=3
   ip[x,y]=(*palette[j],a)
 alpha=im.getchannel('A').filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(.55)); d=ImageDraw.Draw(im)
 for eb in [(202,359,249,412),(284,358,330,409)]:d.rectangle(tuple([eb[0]-origin[0],eb[1]-origin[1],eb[2]-origin[0],eb[3]-origin[1]]),fill=(*palette[0],255))
 rgb=im.convert('RGB');rp=rgb.load();ap=alpha.load()
 for yy in range(im.height):
  for xx in range(im.width):
   if ap[xx,yy]<100:rp[xx,yy]=tuple(palette[3] if yy+origin[1]>=586 else palette[0])
 rgb=rgb.filter(ImageFilter.MedianFilter(5));im=rgb.convert('RGBA');im.putalpha(alpha);im.save(out/f'bird-{i}-clean.png')
 eyes=[(254-origin[0],374-origin[1]),(276-origin[0],374-origin[1])]
 preview=im.copy();d=ImageDraw.Draw(preview)
 for ex,ey in eyes:
  d.ellipse((ex-8,ey-10,ex+8,ey+10),fill=(243,235,213,255));d.ellipse((ex-3,ey-3,ex+3,ey+3),fill=(29,28,33,255))
 preview.save(out/f'bird-{i}-preview.png');meta.append({'id':i,'clean':f'bird-assets/bird-{i}-clean.png','eyes':eyes,'size':im.size,'palette':palette})
(root/'bird-rig.json').write_text(json.dumps(meta,indent=2))
canvas=Image.new('RGB',(1280,720),(26,28,38));d=ImageDraw.Draw(canvas);d.rectangle((0,614,1280,622),fill=(162,143,119));d.rectangle((0,622,1280,628),fill=(78,72,67))
for i,cx in enumerate([250,510,770,1030]):
 im=Image.open(out/f'bird-{i}-preview.png');canvas.paste(im,(cx-im.width//2,614-im.height),im)
canvas.save(root/'bird-lineup-refined.png');print('Prepared four original-color variants with clustered small eyes and consistent silhouettes')
