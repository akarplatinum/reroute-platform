from PIL import Image,ImageDraw
from pathlib import Path
import numpy as np,cairosvg,json
root=Path(__file__).parent;meta=json.loads((root/'bird-rig.json').read_text())
def path_for(contour):
 raw=np.array(contour,dtype=float)
 raw=np.mean(np.stack([np.roll(raw,k,axis=0) for k in range(-5,6)]),axis=0) if len(raw)>30 else raw
 pts=simplify_closed(raw,1.25)
 if len(pts)<3:return ''
 p=[f'M {pts[0,0]:.2f} {pts[0,1]:.2f}']
 for i in range(len(pts)):
  a,b,c,d=pts[(i-1)%len(pts)],pts[i],pts[(i+1)%len(pts)],pts[(i+2)%len(pts)]
  c1=b+(c-a)/6;c2=c-(d-b)/6
  p.append(f'C {c1[0]:.2f} {c1[1]:.2f} {c2[0]:.2f} {c2[1]:.2f} {c[0]:.2f} {c[1]:.2f}')
 return ' '.join(p)+' Z'
def rdp(pts,eps):
 if len(pts)<3:return pts
 v=pts[-1]-pts[0];norm=float(np.linalg.norm(v))
 if norm<1e-9:return pts[[0,-1]]
 distances=np.abs(v[0]*(pts[:,1]-pts[0,1])-v[1]*(pts[:,0]-pts[0,0]))/norm
 i=int(np.argmax(distances))
 if distances[i]<=eps:return pts[[0,-1]]
 return np.concatenate([rdp(pts[:i+1],eps)[:-1],rdp(pts[i:],eps)])
def simplify_closed(pts,eps):
 if len(pts)<5:return pts
 i=int(np.argmax(((pts-pts[0])**2).sum(1)))
 return np.concatenate([rdp(pts[:i+1],eps)[:-1],rdp(np.concatenate([pts[i:],pts[:1]]),eps)[:-1]])
def paths(mask):
 h,w=mask.shape;edges={}
 def add(a,b):edges.setdefault(a,[]).append(b)
 for y,x in zip(*np.nonzero(mask)):
  x=int(x);y=int(y)
  if y==0 or not mask[y-1,x]:add((x,y),(x+1,y))
  if x==w-1 or not mask[y,x+1]:add((x+1,y),(x+1,y+1))
  if y==h-1 or not mask[y+1,x]:add((x+1,y+1),(x,y+1))
  if x==0 or not mask[y,x-1]:add((x,y+1),(x,y))
 result=[]
 while edges:
  start=next(iter(edges));cur=start;pts=[]
  for _ in range(100000):
   pts.append(cur)
   if cur not in edges:break
   nxt=edges[cur].pop()
   if not edges[cur]:del edges[cur]
   cur=nxt
   if cur==start:break
  if len(pts)<4:continue
  area=sum(pts[i][0]*pts[(i+1)%len(pts)][1]-pts[(i+1)%len(pts)][0]*pts[i][1] for i in range(len(pts)))/2
  if area>9:result.append(path_for(pts))
 return result

for m in meta:
 src=Image.open(root/m['clean']).convert('RGBA');a=np.array(src);fg=a[:,:,3]>128;rgb=a[:,:,:3].astype(float);pal=np.array(m['palette'],dtype=float);classes=((rgb[:,:,None,:]-pal[None,None,:,:])**2).sum(3).argmin(2)
 body=''.join(f'<path d="{p}" fill="rgb{tuple(m["palette"][0])}"/>' for p in paths(fg))
 for i in [1,2,3]:body+=''.join(f'<path d="{p}" fill="rgb{tuple(m["palette"][i])}"/>' for p in paths(fg&(classes==i)))
 svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{src.width}" height="{src.height}" viewBox="0 0 {src.width} {src.height}">{body}</svg>'
 (root/f'bird-assets/bird-{m["id"]}-clean.svg').write_text(svg)
 cairosvg.svg2png(bytestring=svg.encode(),write_to=str(root/f'bird-assets/bird-{m["id"]}-smooth-2x.png'),output_width=src.width*2,output_height=src.height*2)
 im=Image.open(root/f'bird-assets/bird-{m["id"]}-smooth-2x.png').convert('RGBA');d=ImageDraw.Draw(im)
 ex,ey=m['eyes'][0]; bx=(ex+11)*2; by=(ey+24)*2
 d.ellipse((bx-40,by-40,bx+40,by+42),fill=tuple(m['palette'][0])+ (255,))
 d.polygon([(bx-20,by-16),(bx+20,by-16),(bx,by+15)],fill=tuple(m['palette'][3])+(255,))
 alpha_pixels=np.array(im.getchannel('A'))
 for yy in range(int(im.height*.78),im.height-10):
  xs=np.flatnonzero(alpha_pixels[yy]>128);runs=[]
  for xx in xs:
   if not runs or xx>runs[-1][-1]+1:runs.append([int(xx)])
   else:runs[-1].append(int(xx))
  if len(runs)==2 and all(3<len(r)<65 for r in runs) and sum(map(len,runs))<100 and runs[1][0]-runs[0][-1]>10:
   centers=[(r[0]+r[-1])/2 for r in runs];d.rectangle((0,yy,im.width,im.height),fill=(0,0,0,0));ground=im.height-4
   for cx in centers:
    d.line((cx,yy-1,cx,ground-4),fill=tuple(m['palette'][3])+(255,),width=6)
    d.line((cx-10,ground,cx+14,ground),fill=tuple(m['palette'][3])+(255,),width=5)
    d.line((cx,ground-5,cx-10,ground),fill=tuple(m['palette'][3])+(255,),width=5)
   break
 im.save(root/f'bird-assets/bird-{m["id"]}-smooth-2x.png')
 for x,y in m['eyes']:
  x*=2;y*=2;d.ellipse((x-16,y-20,x+16,y+20),fill=(243,235,213,255));d.ellipse((x-6,y-6,x+6,y+6),fill=(29,28,33,255))
 im.resize(src.size,Image.Resampling.LANCZOS).save(root/f'bird-assets/bird-{m["id"]}-preview.png')
canvas=Image.new('RGB',(1280,720),(26,28,38));d=ImageDraw.Draw(canvas);d.rectangle((0,614,1280,622),fill=(162,143,119));d.rectangle((0,622,1280,628),fill=(78,72,67))
for i,cx in enumerate([250,510,770,1030]):
 im=Image.open(root/f'bird-assets/bird-{i}-preview.png');canvas.paste(im,(cx-im.width//2,614-im.height),im)
canvas.save(root/'bird-lineup-refined.png');print('Traced generated shapes into smooth reusable curves; rasterized at 2x')
