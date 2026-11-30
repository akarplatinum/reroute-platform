from pathlib import Path
from PIL import Image
from collections import deque
import numpy as np,subprocess,json,hashlib
R=Path(__file__).parent
ACTORS=[('quail',5.30,1),('arbitrageur',6.02,-1),('masked',6.62,1),('counterfeit',7.24,-1)]
def components(m):
 seen=np.zeros(m.shape,bool);out=[];h,w=m.shape
 for y,x in zip(*np.nonzero(m)):
  if seen[y,x]:continue
  q=deque([(int(y),int(x))]);seen[y,x]=True;n=0;x0=x1=int(x);y0=y1=int(y)
  while q:
   yy,xx=q.popleft();n+=1;x0=min(x0,xx);x1=max(x1,xx);y0=min(y0,yy);y1=max(y1,yy)
   for ny,nx in [(yy-1,xx),(yy+1,xx),(yy,xx-1),(yy,xx+1)]:
    if 0<=ny<h and 0<=nx<w and m[ny,nx] and not seen[ny,nx]:seen[ny,nx]=True;q.append((ny,nx))
  if n>50:out.append((n,x0,y0,x1+1,y1+1))
 return sorted(out,reverse=True)
def offsets(im,roi=None):
 a=np.array(im.convert('RGB')).astype(float)
 if roi is not None:
  x0,y0,x1,y1=roi;a=a[y0:y1,x0:x1]
 white=np.linalg.norm(a-np.array([242,231,206]),axis=2)<22
 cs=components(white)[:2];assert len(cs)==2,cs
 result=[]
 for _,x0,y0,x1,y1 in sorted(cs,key=lambda c:c[1]):
  patch=a[y0:y1,x0:x1];h,w=patch.shape[:2];yy,xx=np.indices((h,w));cx=(w-1)/2;cy=(h-1)/2
  inner=((xx-cx)/max(1,cx-3))**2+((yy-cy)/max(1,cy-3))**2<1
  dark=(np.linalg.norm(patch-np.array([38,49,66]),axis=2)<23)&inner
  ys,xs=np.nonzero(dark);assert len(xs)>5,(_,x0,y0,x1,y1)
  result.append(round(float(xs.mean()-cx),2))
 return result
def frame(video,t,name):
 p=R/f'qa-{name}.png';subprocess.run(['ffmpeg','-v','error','-y','-ss',str(t),'-i',str(video),'-frames:v','1','-update','1',str(p)],check=True);return Image.open(p)
report={}
for label,video in [('previous',R/'../quality-rebuild-v5/listing-standoff-v5.mp4'),('revised',R/'listing-standoff-v6.mp4')]:
 rows=[]
 for actor,t,expected in ACTORS:
  dx=offsets(frame(video,t,f'{label}-{actor}'))
  rows.append({'actor':actor,'seconds':t,'expected_screen_direction':'right' if expected>0 else 'left','pupil_offsets_pixels':dx,'matches_gaze_plan':all(v*expected>3 for v in dx)})
 split=frame(video,7.90,f'{label}-split')
 for k,(actor,_,expected) in enumerate(ACTORS):
  dx=offsets(split,(480*k,0,480*(k+1),1080));rows.append({'actor':actor,'shot':'split','pupil_offsets_pixels':dx,'matches_gaze_plan':all(v*expected>3 for v in dx)})
 report[label]=rows
assert all(row['matches_gaze_plan'] for row in report['revised']),report['revised']
assert not all(row['matches_gaze_plan'] for row in report['previous']), 'Expected old continuity error to reproduce'
contract={'version':1,'criterion':'sampled_eyeline_direction','actors':ACTORS,'split_seconds':7.90,'minimum_pupil_offset_pixels':3,'limitation':'Eight sampled eyelines only; not a full temporal, narrative or style-fidelity evaluation.'}
(R/'EYELINE-CONTRACT.json').write_text(json.dumps(contract,indent=2))
report['provenance']={'inputs':{label:hashlib.sha256(video.read_bytes()).hexdigest() for label,video in [('previous',R/'../quality-rebuild-v5/listing-standoff-v5.mp4'),('revised',R/'listing-standoff-v6.mp4')]},'evaluator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'contract_sha256':hashlib.sha256((R/'EYELINE-CONTRACT.json').read_bytes()).hexdigest(),'limitations':contract['limitation']}
(R/'EYELINE-VERIFICATION.json').write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
