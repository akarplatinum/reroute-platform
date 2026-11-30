from pathlib import Path
import sys,importlib.util,subprocess,json,hashlib,datetime
R=Path(__file__).resolve().parent;B=R.parent
sys.path.insert(0,str(R));import sequence,rigging

def load(name,p):
 sp=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
V=load('v3scenes',B/'current-v3/scenes.py');C=load('assembler',B/'current-v3/assemble.py')

def ff(args):subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-filter_threads','1']+args,check=True)
def build():
 rigging.install(V.O)
 V.R=R
 print('Rerendering connected human arm rig on server',flush=True)
 V.O.R=R/'opening-fixed';V.O.R.mkdir(exist_ok=True)
 picture=V.O.R/'opening-picture.mp4'
 proc=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','24','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','18','-threads','1','-pix_fmt','yuv420p',str(picture)],stdin=subprocess.PIPE)
 for k in range(14*24):
  proc.stdin.write(V.O.frame(k/24).tobytes())
  if k%96==0:print('opening arm-rig revision',k,'/',336,flush=True)
 proc.stdin.close();assert proc.wait()==0
 ff(['-i',str(picture),'-i',str(B/'opening-motion/retail-opening.mp4'),'-map','0:v','-map','1:a','-c','copy','-t','14',str(V.O.R/'retail-opening.mp4')]);picture.unlink()
 for name in ['outsource','invidica','brand','retail']:V.render(name)
 sequence.render()
 # Reuse approved encoded action, class, theft and desktop scenes; remove repeated economics.
 src=B/'current-v3/reroute-v3.mp4';assert src.exists(),src
 specs=[(V.O.R/'retail-opening.mp4',0,3,'logo'),(V.O.R/'retail-opening.mp4',3,4,'exterior'),(V.O.R/'retail-opening.mp4',8,3,'interior'),(R/'outsource.mp4',0,8,'outsource'),(src,18,41,'helpful-classes-abuse'),(R/'queue-waterfall.mp4',0,20,'queue-waterfall'),(R/'invidica.mp4',0,25,'invidica'),(R/'brand.mp4',0,7,'brand'),(src,131,20,'desktop'),(R/'retail.mp4',0,12,'retail'),(src,163,6,'network'),(src,169,11,'close')]
 parts=[]
 for source,start,duration,name in specs:
  extra=[];new=name in ['outsource','invidica','brand','retail']
  if new:
   # Existing v3 sound cues retain their action times and are built on the server.
   C.R=R
  if new:
   aud=C.audio(name)
   extra=['-i',str(aud)]
  out=R/('edit-'+name+'.mp4')
  ff(['-ss',str(start),'-t',str(duration),'-i',str(source)]+extra+['-map','0:v:0','-map','1:a:0' if new else '0:a:0','-vf','setpts=PTS-STARTPTS,fps=24','-af',f'asetpts=PTS-STARTPTS,apad,atrim=duration={duration}','-c:v','libx264','-crf','18','-preset','veryfast','-threads','1','-c:a','aac','-ar','48000','-ac','2','-t',str(duration),str(out)])
  parts.append(out);print('v4 assembled',name,flush=True)
 (R/'concat.txt').write_text(''.join(f"file '{p.name}'\n" for p in parts))
 ff(['-f','concat','-safe','0','-i',str(R/'concat.txt'),'-c','copy',str(R/'joined.mp4')])
 script=json.loads((B.parent.parent/'handoff/SCRIPT-TIGHTENING-V3.json').read_text());beats=script['beats']
 merged=dict(start=59,end=79,title='One queue, one payout, one waterfall',vo='One seller receives the payout. Then tools bring more sellers to the same listing. They compete for existing demand. Prices fall. The waterfall shrinks: payout after fees, minus inventory cost. Below break-even, this sale loses money. Local stores face that same online price.')
 newbeats=beats[:4]+[merged]
 for b in beats[6:]:
  b=b.copy();b['start']-=20;b['end']-=20;newbeats.append(b)
 script.update(beats=newbeats,seconds=160,status='v4 remote render script; no voiceover');(R/'script.json').write_text(json.dumps(script,indent=2))
 C.R=R;C.captions(script)
 ff(['-i',str(R/'joined.mp4'),'-vf',f'drawbox=x=0:y=994:w=iw:h=86:color=0x101925:t=fill,ass={R}/captions.ass','-c:v','libx264','-crf','18','-preset','veryfast','-threads','1','-c:a','aac','-af','apad,atrim=duration=160','-t','160','-movflags','+faststart',str(R/'reroute-v4.mp4')])
 # Remux separately, without a video-frame cap, to drain the complete audio tail.
 ff(['-i',str(R/'reroute-v4.mp4'),'-map','0:v','-map','0:a','-c:v','copy','-af','apad,atrim=duration=160,asetpts=PTS-STARTPTS','-c:a','aac','-t','160','-movflags','+faststart',str(R/'verified-candidate.mp4')])
 candidate=R/'verified-candidate.mp4'
 ff(['-i',str(candidate),'-f','null','-'])
 data=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries','stream=codec_type,width,height,r_frame_rate,duration,nb_read_frames','-of','json',str(candidate)]));v=next(x for x in data['streams'] if x['codec_type']=='video');a=next(x for x in data['streams'] if x['codec_type']=='audio')
 assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_read_frames']))==(1920,1080,'24/1',3840),v
 assert abs(float(a['duration'])-160)<.15,a
 candidate.replace(R/'reroute-v4.mp4')
 (R/'verification.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),seconds=160,streams=data['streams'],full_decode='passed',rendered_remotely=True,training=False,provider_calls=0,sha256=hashlib.sha256((R/'reroute-v4.mp4').read_bytes()).hexdigest()),indent=2))
 print('V4 COMPLETE',flush=True)
if __name__=='__main__':build()
