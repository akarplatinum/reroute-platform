from pathlib import Path
from collections import deque
from PIL import Image,ImageFilter,ImageDraw
import numpy as np,json,hashlib,io,cairosvg
R=Path(__file__).parent
im=Image.open(R/'source-late.png').convert('RGB');a=np.array(im);h,w=a.shape[:2]
# Preserve the reference pixels. Segment the connected green foreground bird,
# then fill enclosed holes so the eye whites/beak remain part of the asset.
color=np.median(a[625:675,595:665].reshape(-1,3),axis=0)
candidate=np.linalg.norm(a.astype(float)-color,axis=2)<40
seen=np.zeros((h,w),bool);todo=deque([(650,650)]);seen[650,650]=True
while todo:
 y,x=todo.popleft()
 for yy,xx in [(y-1,x),(y+1,x),(y,x-1),(y,x+1)]:
  if 470<=yy<h and 430<=xx<850 and not seen[yy,xx] and candidate[yy,xx]:seen[yy,xx]=True;todo.append((yy,xx))
# Dilation closes subpixel compression gaps; flood from the border excludes background.
body=np.asarray(Image.fromarray(seen.astype('uint8')*255).filter(ImageFilter.MaxFilter(3)))>0
outside=np.zeros((h,w),bool);q=deque()
for x in range(430,850):
 if not body[470,x]:q.append((470,x));outside[470,x]=True
 if not body[h-1,x]:q.append((h-1,x));outside[h-1,x]=True
for y in range(470,h):
 for x in [430,849]:
  if not body[y,x]:q.append((y,x));outside[y,x]=True
while q:
 y,x=q.popleft()
 for yy,xx in [(y-1,x),(y+1,x),(y,x-1),(y,x+1)]:
  if 470<=yy<h and 430<=xx<850 and not body[yy,xx] and not outside[yy,xx]:outside[yy,xx]=True;q.append((yy,xx))
mask=np.zeros((h,w),np.uint8);mask[470:h,430:850]=(~outside[470:h,430:850])*255
# Overlapping background birds share the same green and defeated pure color
# segmentation. A conservative rotoscope trims only the outer silhouette.
shape='<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720"><path d="M478 720 C490 650 527 560 562 523 C587 498 615 491 647 498 C733 506 796 613 805 720Z" fill="white"/></svg>'
alpha=Image.open(io.BytesIO(cairosvg.svg2png(bytestring=shape.encode()))).convert('RGBA').getchannel('A')
rgba=im.convert('RGBA');rgba.putalpha(alpha)
box=(445,475,835,720);sprite=rgba.crop(box)
canvas=Image.new('RGB',(1280,704),(26,28,38));s=2.8;sw,sh=round(sprite.width*s),round(sprite.height*s)
pos=((1280-sw)//2,704-sh);scaled=sprite.resize((sw,sh),Image.Resampling.LANCZOS);canvas.paste(scaled,pos,scaled)
canvas.save(R/'face-input.png');canvas.save(R/'face-input.jpg',quality=97)
# Locate eye sclera components in the source portrait. Derive their actual shapes,
# rather than substituting different eyes or reusing rough storyboard art.
f=np.array(canvas);cream=(f[:,:,0]>175)&(f[:,:,1]>165)&(f[:,:,2]>145)&(f[:,:,0]-f[:,:,2]>8)
visited=np.zeros(cream.shape,bool);parts=[]
for y,x in zip(*np.nonzero(cream)):
 if visited[y,x]:continue
 q=deque([(int(y),int(x))]);visited[y,x]=True;ys=[];xs=[]
 while q:
  yy,xx=q.popleft();ys.append(yy);xs.append(xx)
  for ny,nx in [(yy-1,xx),(yy+1,xx),(yy,xx-1),(yy,xx+1)]:
   if 0<=ny<704 and 0<=nx<1280 and cream[ny,nx] and not visited[ny,nx]:visited[ny,nx]=True;q.append((ny,nx))
 if len(xs)>1500:parts.append((len(xs),min(xs),min(ys),max(xs)+1,max(ys)+1))
parts=sorted(parts,reverse=True)[:2];parts=sorted(parts,key=lambda p:p[1]);assert len(parts)==2,parts
base=canvas.copy();bd=ImageDraw.Draw(base);eyes=[]
for i,(_,x0,y0,x1,y1) in enumerate(parts):
 # Eye asset keeps the reference's white silhouette and subtle source texture.
 eye=canvas.crop((x0-3,y0-3,x1+3,y1+3)).convert('RGBA');ea=np.array(eye);white=(ea[:,:,0]>175)&(ea[:,:,1]>165)&(ea[:,:,2]>145)
 em=Image.fromarray(white.astype('uint8')*255).filter(ImageFilter.MaxFilter(3));m=np.array(em)>0
 # Fill only enclosed pupil holes in the white eye shape.
 ext=np.zeros(m.shape,bool);qq=deque()
 for xx in range(m.shape[1]):
  for yy in [0,m.shape[0]-1]:
   if not m[yy,xx]:qq.append((yy,xx));ext[yy,xx]=True
 for yy in range(m.shape[0]):
  for xx in [0,m.shape[1]-1]:
   if not m[yy,xx] and not ext[yy,xx]:qq.append((yy,xx));ext[yy,xx]=True
 while qq:
  yy,xx=qq.popleft()
  for ny,nx in [(yy-1,xx),(yy+1,xx),(yy,xx-1),(yy,xx+1)]:
   if 0<=ny<m.shape[0] and 0<=nx<m.shape[1] and not m[ny,nx] and not ext[ny,nx]:ext[ny,nx]=True;qq.append((ny,nx))
 full=~ext;dark=(ea[:,:,0]<70)&(ea[:,:,1]<70)&(ea[:,:,2]<70)&full
 py,px=np.nonzero(dark);pupil=[float(px.mean()),float(py.mean()),float((len(px)/np.pi)**.5)]
 holes=full&(~white);creamcolor=np.median(ea[:,:,:3][white],axis=0).astype('uint8');ea[:,:,:3][holes]=creamcolor
 ea[:,:,3]=np.array(Image.fromarray(full.astype('uint8')*255).filter(ImageFilter.GaussianBlur(1.4)))
 Image.fromarray(ea).save(R/f'eye-{i}.png')
 # Replace the eye area with locally sampled head color; original body retained.
 pad=5;local=f[max(0,y0-18):y0-5,x0:x1];bodycolor=tuple(np.median(local.reshape(-1,3),axis=0).astype('uint8'))
 erase=Image.new('L',canvas.size);erase.paste(Image.fromarray(full.astype('uint8')*255),(x0-3,y0-3));erase=erase.filter(ImageFilter.MaxFilter(31)).filter(ImageFilter.GaussianBlur(3))
 er=np.array(erase);beak=(f[:,:,0].astype(float)>f[:,:,1]*1.3)&(f[:,:,1].astype(float)>f[:,:,2]*1.3);yy,xx=np.indices(beak.shape);beak&=(xx>590)&(xx<710)&(yy>260)&(yy<430);er[beak]=0
 base.paste(Image.new('RGB',canvas.size,bodycolor),(0,0),Image.fromarray(er))
 eyes.append({'x':x0-3,'y':y0-3,'w':eye.width,'h':eye.height,'color':[int(v) for v in creamcolor],'pupil':pupil})
base.save(R/'face-eyeless.png')
(R/'face-rig.json').write_text(json.dumps({'source':'actual supplied video at4.8s','source_video_sha256':'55adea3ae06befac7ed142713157e8920622712e1b47b2e39ec7fd3e8e40e27d','method':'original pixels inside a conservative hand-cleaned rotoscope; no redrawn character art','crop':box,'scale':s,'position':pos,'eyes':eyes,'status':'internal reference-derived performance test; not original ReRoute character art'},indent=2))
print('Body source color:',color,'eye assets:',eyes)
