#!/usr/bin/env python3
"""Run in Sean's normal terminal: live schema + media validation, cost guard, one paid submission."""
from pathlib import Path
import subprocess,json,re,sys,os,fcntl,datetime
ROOT=Path(__file__).resolve().parent
CLI=Path('/home/sean/.local/bin/higgsfield')
MODEL='seedance_2_5'
STATE=ROOT/'generation-state.json'
lock=(ROOT/'.generation.lock').open('w')
try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:sys.exit('A generation runner is already active. No second job was submitted.')
def record(stage,**kwargs):
 d={'stage':stage,'updated_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),**kwargs}
 STATE.write_text(json.dumps(d,indent=2));print(stage.replace('_',' ').capitalize(),flush=True)
def call(args,filename,timeout=180):
 p=subprocess.run([str(CLI),*args],capture_output=True,text=True,timeout=timeout)
 (ROOT/filename).write_text(p.stdout)
 if p.returncode:
  (ROOT/(filename+'.error.txt')).write_text(p.stderr)
  raise RuntimeError((p.stderr or p.stdout or 'Higgsfield request failed').strip()[:700])
 return p.stdout
if STATE.exists():
 old=json.loads(STATE.read_text())
 if old.get('stage') in ['submitting','submission_unknown','complete']:
  sys.exit('A previous submission exists or may have been accepted. No duplicate job submitted. Check generation-state.json and Higgsfield history.')
try:
 record('checking_live_model',model=MODEL)
 # Unfiltered discovery is deliberate: do not silently choose a weaker/different model.
 models=call(['model','list','--json'],'live-models.json')
 if MODEL not in models:raise RuntimeError('The requested model is not present in the live catalog. No fallback was submitted.')
 schema=call(['model','get',MODEL,'--json'],'live-model-schema.json')
 json.loads(schema)
 # The CLI's cost call validates exactly the same params and media roles used by create.
 refs=[ROOT.parent.parent/'assets'/'characters'/(id+'.png') for id in ['CH01','CH02','CH03A','CH03B']]
 video=Path('/home/sean/Kurzgesagt-animation-style-dark-navy-ba.mp4')
 for p in [*refs,video]:
  if not p.is_file():raise RuntimeError('Missing reference file: '+str(p))
 prompt=(ROOT/'GENERATION-PROMPT.txt').read_text()
 # Explicit reference ordering is part of the prompt; footage is not replaced by a still.
 prompt='Reference Video1 is the supplied dark-navy animation: use its animation finish and staging. Reference Image1=CH01 helpful quail; Image2=CH02 derpy chicken; Image3=CH03A masked bird; Image4=CH03B counterfeit bird. Images identify characters, not white-background presentation. Preserve silhouettes while rendering them at Video1 quality.\n\n'+prompt
 args=[MODEL,'--prompt',prompt,'--mode','omni_reference','--duration','10','--resolution','1080p','--aspect_ratio','16:9','--generate_audio','false']
 for p in refs:args+=['--image-references',str(p)]
 args+=['--video-references',str(video)]
 (ROOT/'submitted-request.json').write_text(json.dumps({'model':MODEL,'mode':'omni_reference','duration':10,'resolution':'1080p','aspect_ratio':'16:9','generate_audio':False,'image_references':[str(p) for p in refs],'video_references':[str(video)],'prompt':prompt},indent=2))
 record('validating_params_and_credit_cost',model=MODEL)
 quote=call(['generate','cost',*args,'--json'],'live-cost.json',timeout=300)
 data=json.loads(quote)
 values=[]
 def credit_amounts(v):
  if isinstance(v,dict):
   for k,x in v.items():
    if k.lower() in ['credits','credit_cost','credits_cost','cost_credits','total_credits'] and isinstance(x,(int,float)) and not isinstance(x,bool):values.append(float(x))
   if str(v.get('currency','')).lower() in ['credit','credits'] and isinstance(v.get('amount'),(int,float)):values.append(float(v['amount']))
   for x in v.values():credit_amounts(x)
  elif isinstance(v,list):
   for x in v:credit_amounts(x)
 credit_amounts(data)
 if not values:
  # Some CLI versions serialize the unit in a human-readable cost string.
  for match in re.findall(r'([0-9]+(?:\.[0-9]+)?)\s*credits?',quote,re.I):values.append(float(match))
 if not values:raise RuntimeError('Cost quote saved but credit unit could not be verified. Stopping before paid submission so the quote can be inspected.')
 cost=max(values)
 if cost<0 or cost>300:raise RuntimeError('Credit quote exceeds the300-credit cap for this first render. No submission made.')
 print('Verified quote: '+str(cost)+' credits',flush=True)
 record('submitting',model=MODEL,quoted_credits=cost,request_file='submitted-request.json')
 # Never automatically retry create: an interrupted request may already have charged credits.
 try:result=call(['generate','create',*args,'--wait','--wait-timeout','20m','--wait-interval','5s','--json'],'generation-result.json',timeout=1300)
 except Exception as error:
  record('submission_unknown',model=MODEL,quoted_credits=cost,error=str(error),instruction='Inspect Higgsfield history before any retry; do not create a duplicate.')
  raise
 record('complete',model=MODEL,quoted_credits=cost,result_file='generation-result.json')
 print(result,flush=True)
except Exception as e:
 if not STATE.exists() or json.loads(STATE.read_text()).get('stage')!='submission_unknown':record('blocked_before_submission',error=str(e))
 print('Stopped: '+str(e),file=sys.stderr);sys.exit(1)
