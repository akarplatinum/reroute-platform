"""Native1080p adapter for original SVG/Pillow scenes; does not upscale the720p videos."""
from pathlib import Path
import sys,io,re,math,json,subprocess,time,importlib.util,hashlib,base64
from html import unescape
from PIL import Image as PI,ImageDraw as PD,ImageFont as PF
from functools import lru_cache
import cairosvg as CS
R=Path(__file__).parent;B=R.parent;sys.path.insert(0,str(B));S=1.5
AUDIT={'native_svg_calls':0,'native_text_calls':0,'panel_shadow_layers':0}
class Canvas:
 def __init__(self,image):self.image=image
 @property
 def size(self):return (round(self.image.width/S),round(self.image.height/S))
 def copy(self):return Canvas(self.image.copy())
 def convert(self,*args,**kwargs):return Canvas(self.image.convert(*args,**kwargs))
 def paste(self,image,box=None,mask=None):
  if isinstance(image,Canvas):image=image.image
  if isinstance(mask,Canvas):mask=mask.image
  box=tuple(round(v*S) for v in box) if box is not None else None
  self.image.paste(image,box,mask)
 def getchannel(self,c):return Canvas(self.image.getchannel(c))
 def putalpha(self,alpha):self.image.putalpha(alpha.image if isinstance(alpha,Canvas) else alpha)
 def point(self,*args,**kwargs):return Canvas(self.image.point(*args,**kwargs))
 def crop(self,box):return Canvas(self.image.crop(tuple(round(v*S) for v in box)))
 def save(self,*args,**kwargs):return self.image.save(*args,**kwargs)
 def tobytes(self):return self.image.tobytes()
class Images:
 @staticmethod
 def new(mode,size,color=0):return Canvas(PI.new(mode,tuple(round(v*S) for v in size),color))
 @staticmethod
 def open(*args,**kwargs):return Canvas(PI.open(*args,**kwargs))
def coords(x):
 if isinstance(x,(list,tuple)):return type(x)(coords(v) for v in x)
 return x*S
@lru_cache(maxsize=64)
def native_font(path,size):return PF.truetype(path,round(size*S))
class Pen:
 def __init__(self,canvas):self.pen=PD.Draw(canvas.image)
 def text(self,xy,text,*args,**kwargs):
  AUDIT['native_text_calls']+=1
  if kwargs.get('font') is not None:
   f=kwargs['font'];kwargs['font']=native_font(f.path,f.size)
  if 'stroke_width' in kwargs:kwargs['stroke_width']=round(kwargs['stroke_width']*S)
  return self.pen.text(coords(xy),text,*args,**kwargs)
 def shape(self,name,xy,*args,**kwargs):
  if 'width' in kwargs:kwargs['width']=max(1,round(kwargs['width']*S))
  if 'radius' in kwargs:kwargs['radius']*=S
  if name=='rounded_rectangle' and args:args=(args[0]*S,*args[1:])
  return getattr(self.pen,name)(coords(xy),*args,**kwargs)
 def rectangle(self,xy,*args,**kwargs):return self.shape('rectangle',xy,*args,**kwargs)
 def rounded_rectangle(self,xy,*args,**kwargs):return self.shape('rounded_rectangle',xy,*args,**kwargs)
 def ellipse(self,xy,*args,**kwargs):return self.shape('ellipse',xy,*args,**kwargs)
 def line(self,xy,*args,**kwargs):return self.shape('line',xy,*args,**kwargs)
 def polygon(self,xy,*args,**kwargs):return self.shape('polygon',xy,*args,**kwargs)
class Pens:
 @staticmethod
 def Draw(im,*args,**kwargs):return Pen(im) if isinstance(im,Canvas) else PD.Draw(im,*args,**kwargs)
def depth(svg):
 def change(match):
  item=match.group(0);props=dict(re.findall(r'([\w-]+)="([^"]*)"',item))
  try:x=float(props.get('x',0));y=float(props.get('y',0));w=float(props['width']);h=float(props['height']);radius=float(props.get('rx',0))
  except (KeyError,ValueError):return item
  if radius<7 or w*h<22000 or props.get('fill') in [None,'none']:return item
  AUDIT['panel_shadow_layers']+=2
  return f'<rect x="{x}" y="{y+5}" width="{w}" height="{h}" rx="{radius}" fill="#08121a" opacity=".13"/><rect x="{x}" y="{y+2}" width="{w}" height="{h}" rx="{radius}" fill="#08121a" opacity=".09"/>'+item
 return re.sub(r'<rect\b[^>]*/>',change,svg)
@lru_cache(maxsize=512)
def glyph_image(label,size,bold,color):
 # Oversampled source glyphs avoid repeated SVG text layout while preserving native detail.
 factor=4;f=PF.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',max(1,round(size*factor)))
 box=f.getbbox(label,anchor='ls');pad=4;im=PI.new('RGBA',(max(1,box[2]-box[0]+pad*2),max(1,box[3]-box[1]+pad*2)))
 PD.Draw(im).text((pad-box[0],pad-box[1]),label,font=f,fill=color,anchor='ls')
 stream=io.BytesIO();im.save(stream,format='PNG',compress_level=1)
 return base64.b64encode(stream.getvalue()).decode(),(box[0]-pad)/factor,(box[1]-pad)/factor,im.width/factor,im.height/factor,f.getlength(label)/factor
def cache_svg_text(svg):
 def change(match):
  props=dict(re.findall(r'([\w-]+)="([^"]*)"',match.group(1)));label=unescape(match.group(2))
  if not label:return ''
  try:x=float(props.get('x',0));y=float(props.get('y',0));size=float(props.get('font-size',16));bold=int(props.get('font-weight',400))>=600
  except ValueError:return match.group(0)
  data,dx,dy,w,h,advance=glyph_image(label,size,bold,props.get('fill','#f2e7ce'));anchor=props.get('text-anchor','start')
  x-=advance/2 if anchor=='middle' else advance if anchor=='end' else 0
  opacity=props.get('opacity','1');AUDIT['native_text_calls']+=1
  return f'<image x="{x+dx}" y="{y+dy}" width="{w}" height="{h}" opacity="{opacity}" href="data:image/png;base64,{data}"/>'
 return re.sub(r'<text\b([^>]*)>([^<]*)</text>',change,svg)

class SVG:
 @staticmethod
 def svg2png(*args,**kwargs):
  data=kwargs.get('bytestring');s=data.decode() if isinstance(data,bytes) else data
  if s:
   root=s[:s.index('>')+1];size=dict(re.findall(r'(width|height)="([\d.]+)"',root));view=re.search(r'viewBox="([^"]+)"',root)
   dims=list(map(float,view.group(1).split())) if view else [0,0,1280,720]
   w=kwargs.get('output_width') or float(size.get('width',dims[2]));h=kwargs.get('output_height') or float(size.get('height',dims[3]))
   kwargs['output_width']=round(w*S);kwargs['output_height']=round(h*S);kwargs['bytestring']=cache_svg_text(depth(s)).encode();AUDIT['native_svg_calls']+=1
  return CS.svg2png(*args,**kwargs)
modules=[];seen=set()
def install(mod):
 if id(mod) in seen:return
 seen.add(id(mod));modules.append(mod)
 if hasattr(mod,'Image'):mod.Image=Images
 if hasattr(mod,'ImageDraw'):mod.ImageDraw=Pens
 if hasattr(mod,'cairosvg'):mod.cairosvg=SVG
 for name in ['m','a','rig']:
  if hasattr(mod,name):install(getattr(mod,name))
def load(name,path):
 sp=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(sp);sp.loader.exec_module(mod);return mod
ready=False
def install_all():
 global ready,intro,second,story,final
 if ready:return
 import next_three,final_batch,workflow_revision
 intro=load('intro1080',B/'section-01-market-context/render.py');second=load('second1080',B/'section-02/render.py');story=next_three;final=final_batch
 for mod in [intro,second,story,final,workflow_revision]:install(mod)
 ready=True

def picture(n,t):
 install_all()
 if n==1:result=Canvas(PI.open(io.BytesIO(SVG.svg2png(bytestring=intro.frame_svg(t).encode()))).convert('RGB'))
 elif n==2:result=Canvas(PI.open(io.BytesIO(SVG.svg2png(bytestring=second.frame_svg(t).encode()))).convert('RGB'))
 elif n<=5:result=story.frame(n,t)
 else:result=final.frame(n,t)
 im=result.image if isinstance(result,Canvas) else result
 # Gentle camera drift in illustrative shots only; desktop interfaces and numbers stay stable.
 if (n==1 and t<14) or n in [2,3] or (n==4 and t<5):
  duration=34 if n==1 else 24;z=1+.012*math.sin(math.pi*min(1,t/duration))
  plate=im.crop((0,0,1920,999));nw,nh=round(1920*z),round(999*z);plate=plate.resize((nw,nh),PI.Resampling.LANCZOS);x=(nw-1920)//2;y=(nh-999)//2;im=im.copy();im.paste(plate.crop((x,y,x+1920,y+999)),(0,0))
 return im.convert('RGB')
def duration(n):return 34 if n==1 else 24 if n<=5 else 10
def folder(n):return B/('section-01-market-context' if n==1 else f'section-{n:02d}')
def clear():
 for mod in modules:
  for obj in list(vars(mod).values()):
   if callable(obj) and hasattr(obj,'cache_clear'):obj.cache_clear()
def render(n):
 install_all();start=time.monotonic();target=R/f'section-{n:02d}-1080.mp4';temp=R/f'section-{n:02d}-rendering.mp4';dur=duration(n);audio=folder(n)/('section-01-effects.wav' if n==1 else 'effects.wav')
 cmd=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1920x1080','-framerate','24','-i','pipe:0','-i',str(audio),'-c:v','libx264','-preset','veryfast','-crf','17','-threads','1','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-ac','2','-movflags','+faststart',str(temp)]
 with (R/f'section-{n:02d}-encode.log').open('w') as log:
  p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=log)
  try:
   for k in range(dur*24):
    im=picture(n,k/24);assert im.size==(1920,1080);p.stdin.write(im.tobytes())
    if k%192==0:print(json.dumps({'section':n,'frame':k,'total':dur*24,'elapsed':round(time.monotonic()-start,1)}),flush=True)
   p.stdin.close()
   if p.wait()!=0:raise RuntimeError('FFmpeg failed')
  except BaseException:p.kill();p.wait();raise
 temp.replace(target);record={'section':n,'dimensions':[1920,1080],'fps':24,'seconds':dur,'native_vector_rasterization':True,'native_font_rasterization':True,'source':'current local scene sources; not an upscale of720p videos','render_seconds':round(time.monotonic()-start,2),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'audit':dict(AUDIT),'higgsfield_calls':0,'creative_approval':'pending'};(R/f'section-{n:02d}-manifest.json').write_text(json.dumps(record,indent=2));print(json.dumps({'complete':n,'seconds':record['render_seconds']}),flush=True);clear()
if __name__=='__main__':
 import argparse
 ap=argparse.ArgumentParser();ap.add_argument('--stills',action='store_true');ap.add_argument('--sections',nargs='+',type=int,default=list(range(1,11)));args=ap.parse_args()
 if args.stills:
  for n,t in [(1,10.5),(4,23),(5,8.5),(7,4.5),(8,8.5),(9,4.5)]:picture(n,t).save(R/f'preview-{n:02d}.png')
 else:
  for n in args.sections:render(n)
