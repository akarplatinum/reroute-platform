from pathlib import Path
import json,subprocess,sys,importlib.util,wave,math,textwrap
import numpy as np
from PIL import Image,ImageDraw
R=Path(__file__).resolve().parent;B=R.parent;P=B/'polished-1080';END=B/'ending-art/ending-rebuild.mp4'
spec=importlib.util.spec_from_file_location('sfx',P/'sound-design/build.py');sfx=importlib.util.module_from_spec(spec);spec.loader.exec_module(sfx)
spec=importlib.util.spec_from_file_location('scenes',R/'scenes.py');S=importlib.util.module_from_spec(spec);spec.loader.exec_module(S)
def run(cmd):subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-filter_threads','1']+cmd,check=True)
# Sparse events tied to visible gestures in the new native scenes.
CUES={
 'outsource':[(3,'swish',.25),(3.6,'click',.07),(3.8,'paper',1),(6.1,'knock',.12),(6.3,'knock',.12),(6.6,'servo',.4)],
 'counterfeit':[(.6,'stamp',.2)],
 'pricewar':[(1.25,'drop',.16),(3,'drop',.16),(3.12,'impact',.32),(4.8,'drop',.2),(6.25,'click',.08)],
 'invidica':[(1.2,'pop',.1),(3.1,'pop',.1),(5,'pop',.1),(6.9,'pop',.1),(11,'swish',.3),(13,'click',.08),(16,'confirm',.24),(20,'swish',.3)],
 'brand':[(.3,'servo',.45),(2.0,'ui',.2),(4,'confirm',.2)],
 'retail':[(.8,'confirm',.2),(2.4,'swish',.2),(3.2,'paper',.2),(6.25,'scanner',.12),(7.2,'printer',.65),(10.2,'paper',.3),(11,'door',.35)]}
def audio(name):
 dur=S.SCENES[name][1];arr=np.zeros((dur*48000,2),dtype=np.float32)
 for at,kind,duration in CUES[name]:
  signal=sfx.synth(kind,duration)*(.17 if kind!='impact' else .23);i=round(at*48000);signal=signal[:len(arr)-i]
  arr[i:i+len(signal),:]+=signal[:,None]*.707
 out=R/(name+'.wav')
 with wave.open(str(out),'wb') as w:w.setnchannels(2);w.setsampwidth(2);w.setframerate(48000);w.writeframes((np.clip(arr,-.9,.9)*32767).astype('<i2').tobytes())
 return out

def seg(src,start,source_duration,duration,name,new=False,owner=False,hold=False):
 out=R/('edit-'+name+'.mp4');args=['-ss',str(start),'-t',str(source_duration),'-i',str(src)]
 if new:args+=['-i',str(audio(name))]
 scale=duration/source_duration
 vf=f'setpts=(PTS-STARTPTS)*{scale:.10f},fps=24,scale=1920:1080,setsar=1'
 if hold:vf=f'setpts=PTS-STARTPTS,fps=24,tpad=stop_mode=clone:stop_duration={duration-source_duration},scale=1920:1080,setsar=1'
 # Explicitly label the seller-account owner without hiding the central robot/UI.
 if owner:
  vf+=",drawbox=x=1290:y=160:w=535:h=72:color=0x202c35:t=fill,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='ACCOUNT OWNER - THE BRAND':x=1310:y=176:fontsize=23:fontcolor=white"
 rate=1/scale
 af='asetpts=PTS-STARTPTS'
 if abs(rate-1)>.001 and not hold:af+=f',atempo={rate:.10f}'
 af+=f',apad,atrim=duration={duration},afade=t=in:d=0.015,afade=t=out:st={duration-.05}:d=0.05'
 args+=['-vf',vf,'-map','0:v:0','-map','1:a:0' if new else '0:a:0','-af',af,'-t',str(duration),'-frames:v',str(round(duration*24)),'-r','24','-c:v','libx264','-preset','veryfast','-crf','18','-threads','1','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-ar','48000','-ac','2',str(out)]
 run(args);print('ASSEMBLED',name,flush=True);return out

def ts(seconds):
 cs=round(seconds*100);return f'{cs//360000}:{cs//6000%60:02}:{cs//100%60:02}.{cs%100:02}'
def captions(data=None):
 if data is None:data=json.loads((B.parent.parent/'handoff/SCRIPT-TIGHTENING-V3.json').read_text())
 header='''[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 0\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\nStyle: Default,DejaVu Sans,28,&H00EFEFF5,&H000000FF,&H00101925,&H00101925,0,0,0,0,100,100,0,0,1,0,0,2,100,100,15,1\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n'''
 lines=[];vtt=['WEBVTT','']
 for beat in data['beats']:
  words=beat['vo'].split();chunks=[];chunk=[]
  for word in words:
   chunk.append(word)
   if len(' '.join(chunk))>95 or (word.endswith('.') and len(chunk)>=7):chunks.append(chunk);chunk=[]
  if chunk:chunks.append(chunk)
  at=beat['start']
  for chunk in chunks:
   end=at+(beat['end']-beat['start'])*len(chunk)/len(words);text=' '.join(chunk)
   wrapped='\\N'.join(textwrap.wrap(text,105))
   lines.append(f'Dialogue: 0,{ts(at)},{ts(end)},Default,,0,0,0,,{wrapped}')
   def vt(t):
    ms=round(t*1000);return f'{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02}.{ms%1000:03}'
   vtt += [f'{vt(at)} --> {vt(end)}',text,''];at=end
 (R/'captions.ass').write_text(header+'\n'.join(lines));(R/'captions.vtt').write_text('\n'.join(vtt))
 return data
if __name__=='__main__':
 parts=[]
 def add(*args,**kw):parts.append(seg(*args,**kw))
 opening=B/'opening-motion/retail-opening.mp4'
 add(opening,0,3,3,'logo');add(opening,3,4,4,'store');add(opening,8,3,3,'inside')
 add(R/'outsource.mp4',0,8,8,'outsource',new=True)
 add(P/'section-02-1080-sfx.mp4',0,10,13,'helpful')
 add(P/'section-02-1080-sfx.mp4',10,14,16,'classes')
 add(P/'section-03-1080-sfx.mp4',0,2,2,'legit');add(P/'section-03-1080-sfx.mp4',6,2,2,'tools')
 add(P/'section-03-1080-sfx.mp4',12,5,5,'theft');add(R/'counterfeit.mp4',0,3,3,'counterfeit',new=True)
 add(B/'listing-performance/shared-listing.mp4',0,13,13,'listing')
 add(R/'pricewar.mp4',0,8,8,'pricewar',new=True)
 add(P/'section-05-1080-sfx.mp4',6,6,8,'waterfall');add(P/'section-05-1080-sfx.mp4',12,6,6,'direct');add(P/'section-05-1080-sfx.mp4',18,5,5,'retail-pressure')
 add(R/'invidica.mp4',0,25,25,'invidica',new=True);add(R/'brand.mp4',0,7,7,'brand',new=True)
 add(END,10,20,20,'desktop',owner=True)
 add(R/'retail.mp4',0,12,12,'retail',new=True);add(END,34,6,6,'network')
 add(END,40,10,11,'closing',hold=True)
 (R/'concat.txt').write_text(''.join(f"file '{p.name}'\n" for p in parts))
 run(['-f','concat','-safe','0','-i',str(R/'concat.txt'),'-c','copy',str(R/'picture-concat.mp4')])
 captions()
 run(['-i',str(R/'picture-concat.mp4'),'-vf',f'drawbox=x=0:y=994:w=iw:h=86:color=0x101925:t=fill,ass={R}/captions.ass','-frames:v','4320','-r','24','-c:v','libx264','-preset','veryfast','-crf','18','-threads','1','-pix_fmt','yuv420p','-c:a','aac','-b:a','192k','-af','alimiter=limit=0.88:level=false','-t','180','-movflags','+faststart',str(R/'reroute-v3.mp4')])
 subprocess.run([sys.executable,str(R/'repair-audio.py')],check=True)
 print('FINAL FILM COMPLETE',flush=True)
