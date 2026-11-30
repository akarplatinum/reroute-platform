#!/usr/bin/env python3
"""Approved Cinema Studio render. Hard70-credit ceiling. Original VIDEO reference only."""
from pathlib import Path
import subprocess,json,sys,datetime,fcntl,urllib.request,urllib.parse
ROOT=Path(__file__).resolve().parent
CLI='/home/sean/.local/bin/higgsfield'
MODEL='cinematic_studio_video_4_0'
VIDEO=Path('/home/sean/Kurzgesagt-animation-style-dark-navy-ba.mp4')
STATE=ROOT/'generation-state.json'
lock=(ROOT/'.generation.lock').open('w')
try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:sys.exit('Studio runner already active. No duplicate submitted.')
if STATE.exists():
 old=json.loads(STATE.read_text())
 if old.get('stage') in ['submitting','submission_unknown','complete','converting','render_complete']:
  sys.exit('A Studio submission exists or may have been accepted. Check generation-state.json; no duplicate submitted.')
def save(stage,**extra):
 d={'stage':stage,'time':datetime.datetime.now(datetime.timezone.utc).isoformat(),'model':MODEL,'credit_ceiling':70,**extra};STATE.write_text(json.dumps(d,indent=2));print(stage.replace('_',' ').capitalize(),flush=True)
def call(args,name,timeout=180):
 r=subprocess.run([CLI,*args],capture_output=True,text=True,timeout=timeout);(ROOT/name).write_text(r.stdout)
 if r.returncode:(ROOT/(name+'.error.txt')).write_text(r.stderr);raise RuntimeError((r.stderr or r.stdout).strip()[:700])
 return json.loads(r.stdout)
def find_credit_cost(v):
 out=[]
 if isinstance(v,dict):
  for k,x in v.items():
   if k in ['credits','credit_cost','credits_cost','total_credits','cost_credits'] and isinstance(x,(int,float)) and not isinstance(x,bool):out.append(float(x))
  if str(v.get('currency','')).lower() in ['credit','credits'] and isinstance(v.get('amount'),(int,float)):out.append(float(v['amount']))
  for x in v.values():out+=find_credit_cost(x)
 elif isinstance(v,list):
  for x in v:out+=find_credit_cost(x)
 return out
submitted=False
try:
 save('checking_live_studio_schema')
 call(['model','list','--json'],'live-models.json')
 schema=call(['model','get',MODEL,'--json'],'live-schema.json')
 params={p['name']:p for p in schema.get('params',[])}
 for key in ['mode','duration','resolution','aspect_ratio','generate_audio','video_references']:
  if key not in params:raise RuntimeError('Live Studio schema lacks required field '+key)
 if 'omni_reference' not in params['mode'].get('enum',[]):raise RuntimeError('Required video-reference mode unsupported.')
 if '720p' not in params['resolution'].get('enum',[]):raise RuntimeError('720p unsupported by current Studio schema.')
 if not VIDEO.is_file():raise RuntimeError('Original dark-navy VIDEO reference is missing.')
 prompt=(ROOT/'PROMPT.txt').read_text()
 args=[MODEL,'--mode','omni_reference','--duration','10','--resolution','720p','--aspect_ratio','16:9','--generate_audio','true','--video-references',str(VIDEO),'--prompt',prompt]
 # Explicit native Studio controls only when discoverable enum values exist in the live schema.
 native={}
 for names,desired in [(['genre','genre_id'],'comedy'),(['tempo','tempo_id','pacing','pacing_id'],'dynamic')]:
  for name in names:
   if name not in params:continue
   for value in params[name].get('enum',[]):
    if isinstance(value,str) and desired in value.lower():
     args+=['--'+name,value];native[name]=value;break
   if name in native:break
 request={'model':MODEL,'duration':10,'resolution':'720p','aspect_ratio':'16:9','generate_audio':True,'mode':'omni_reference','video_references':[str(VIDEO)],'image_references':[],'native_controls':native,'prompt':prompt,'max_credits':70}
 (ROOT/'submitted-request.json').write_text(json.dumps(request,indent=2))
 assert len(request['video_references'])==1 and request['image_references']==[]
 assert not any(flag in args for flag in ['--image','--image-references','--start-image','--end-image'])
 save('getting_exact_quote',reference_policy='Only original video; no sketch images or failed render')
 cost=call(['generate','cost',*args,'--json'],'approved-cost.json',timeout=300)
 amounts=find_credit_cost(cost)
 if not amounts:raise RuntimeError('Cannot verify the quote unit; no generation submitted.')
 amount=max(amounts)
 if amount<0 or amount>70.00000001:raise RuntimeError('Live quote '+str(amount)+' exceeds the approved70-credit ceiling. No generation submitted.')
 print('Quote verified: '+str(amount)+' credits. Sound on. Video-only reference.',flush=True)
 save('submitting',quoted_credits=amount,reference_policy='One original video; zero images; zero failed renders')
 submitted=True
 try:result=call(['generate','create',*args,'--wait','--wait-timeout','20m','--wait-interval','5s','--json'],'generation-result.json',timeout=1300)
 except Exception as e:save('submission_unknown',quoted_credits=amount,error=str(e),instruction='Check Higgsfield history; do not blindly retry.');raise
 jobs=result if isinstance(result,list) else [result]
 job=next((j for j in jobs if isinstance(j,dict) and j.get('result_url')),None)
 if not job:raise RuntimeError('Result saved but no completed media URL found. Inspect generation-result.json before retrying.')
 url=job['result_url'];save('render_complete',quoted_credits=amount,media_url=url,job_id=job.get('id'))
 print('Video: '+url,flush=True)
 parsed=urllib.parse.urlparse(url)
 if parsed.scheme!='https' or not parsed.hostname:raise RuntimeError('Unexpected media URL; result retained, download stopped.')
 urllib.request.urlretrieve(url,ROOT/'studio-original.mp4')
 save('converting',quoted_credits=amount,media_url=url)
 cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-threads','2','-i',str(ROOT/'studio-original.mp4'),'-t','10','-c:v','libx264','-preset','ultrafast','-crf','18','-pix_fmt','yuv420p','-tag:v','avc1','-threads','2','-r','24','-c:a','aac','-b:a','192k','-movflags','+faststart','-y',str(ROOT/'studio-browser.mp4')]
 converted=subprocess.run(cmd,capture_output=True,text=True,timeout=180)
 if converted.returncode:(ROOT/'conversion-error.txt').write_text(converted.stderr);raise RuntimeError('Render complete; browser conversion needs inspection. No rerender needed.')
 save('complete',quoted_credits=amount,media_url=url,browser_file='studio-browser.mp4')
 print('Browser-ready copy: '+str(ROOT/'studio-browser.mp4'),flush=True)
except Exception as e:
 current=json.loads(STATE.read_text()) if STATE.exists() else {}
 if submitted:
  if current.get('stage') not in ['submission_unknown','render_complete','converting']:save('submission_unknown',error=str(e))
 else:save('blocked_before_submission',error=str(e))
 print('Stopped: '+str(e),file=sys.stderr);sys.exit(1)
