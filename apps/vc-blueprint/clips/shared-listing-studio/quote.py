#!/usr/bin/env python3
"""Read-only quote retrieval. No generation/create command exists in this script."""
from pathlib import Path
import subprocess,json,sys,datetime
ROOT=Path(__file__).resolve().parent
CLI='/home/sean/.local/bin/higgsfield'
MODEL='cinematic_studio_video_4_0'
VIDEO=Path('/home/sean/Kurzgesagt-animation-style-dark-navy-ba.mp4')
report={'stage':'querying','model':MODEL,'generation_submitted':False,'image_references':[],'video_references':[str(VIDEO)],'generate_audio':True,'duration':10,'quotes':{}}
state=ROOT/'quote-status.json'
def save():state.write_text(json.dumps(report,indent=2))
def call(args,name,timeout=180):
 r=subprocess.run([CLI,*args],capture_output=True,text=True,timeout=timeout)
 (ROOT/name).write_text(r.stdout)
 if r.returncode:
  (ROOT/(name+'.error.txt')).write_text(r.stderr)
  raise RuntimeError((r.stderr or r.stdout).strip()[:700])
 return json.loads(r.stdout)
try:
 save()
 catalog=call(['model','list','--json'],'live-models.json')
 schema=call(['model','get',MODEL,'--json'],'live-schema.json')
 params={p['name']:p for p in schema.get('params',[])}
 for name in ['duration','resolution','aspect_ratio','generate_audio','mode','video_references']:
  if name not in params:raise RuntimeError('Live Studio schema lacks '+name+'; stopped before quoting wrong settings.')
 if 'omni_reference' not in params['mode'].get('enum',[]):raise RuntimeError('Live Studio does not expose the expected video-reference mode.')
 prompt=(ROOT/'PROMPT.txt').read_text()
 for resolution in ['720p','1080p']:
  if resolution not in params['resolution'].get('enum',[]):
   report['quotes'][resolution]={'unavailable':'Not supported by this live schema'};save();continue
  args=['generate','cost',MODEL,'--mode','omni_reference','--duration','10','--resolution',resolution,'--aspect_ratio','16:9','--generate_audio','true','--video-references',str(VIDEO),'--prompt',prompt,'--json']
  quote=call(args,'quote-'+resolution+'.json',timeout=300)
  report['quotes'][resolution]=quote;save();print(resolution+': '+json.dumps(quote),flush=True)
 report['stage']='quotes_ready';report['quoted_at']=datetime.datetime.now(datetime.timezone.utc).isoformat();save()
 print('Quotes only. No video or image was generated.',flush=True)
except Exception as e:
 report['stage']='quote_blocked';report['error']=str(e);save();print('Quote stopped: '+str(e),file=sys.stderr);sys.exit(1)
