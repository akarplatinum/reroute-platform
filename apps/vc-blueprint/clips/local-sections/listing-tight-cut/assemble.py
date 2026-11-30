from pathlib import Path
import subprocess,json,hashlib,re,sys
R=Path(__file__).parent;B=R.parent;old=B/'polished-1080'
def run(args):subprocess.run(['ffmpeg','-v','error','-nostdin','-y']+args,check=True)
full=R/'reroute-tight-story.mp4'
if '--verify-only' not in sys.argv:
 # Only two bounded trims need encoding; completed artwork stays untouched.
 run(['-i',str(old/'section-03-1080-sfx.mp4'),'-an','-frames:v','456','-c:v','libx264','-preset','veryfast','-crf','17','-threads','1','-pix_fmt','yuv420p',str(R/'theft-no-repeat.mp4')])
 run(['-ss','20','-i',str(old/'section-04-1080-sfx.mp4'),'-an','-frames:v','96','-c:v','libx264','-preset','veryfast','-crf','17','-threads','1','-pix_fmt','yuv420p',str(R/'standoff.mp4')])
 parts=[(old/'section-01-1080-sfx.mp4',34),(old/'section-02-1080-sfx.mp4',24),(R/'theft-no-repeat.mp4',19),(R/'shared-listing.mp4',9),(R/'standoff.mp4',4),(old/'section-05-1080-sfx.mp4',24),(B/'ending-art/ending-rebuild.mp4',50)]
 assert sum(d for p,d in parts)==164 and all(p.exists() for p,d in parts)
 listing=R/'story.ffconcat';listing.write_text('ffconcat version 1.0\n'+''.join("file '"+str(p)+"'\nduration "+str(d)+"\n" for p,d in parts))
 run(['-i',str(old/'sound-design/effects-master.wav'),'-i',str(R/'listing-effects.wav'),'-filter_complex','[0:a]atrim=start=0:end=77,asetpts=PTS-STARTPTS[a];[0:a]atrim=start=102:end=180,asetpts=PTS-STARTPTS[c];[a][1:a][c]concat=n=3:v=0:a=1[out]','-map','[out]','-c:a','pcm_s24le',str(R/'tight-story-effects.wav')])
 run(['-f','concat','-safe','0','-i',str(listing),'-i',str(R/'tight-story-effects.wav'),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k','-t','164','-movflags','+faststart',str(full)])
 run(['-ss','77','-i',str(full),'-vf','setpts=PTS-STARTPTS','-af','asetpts=PTS-STARTPTS','-r','24','-frames:v','312','-t','13','-c:v','libx264','-preset','veryfast','-crf','17','-threads','1','-c:a','aac','-b:a','192k','-movflags','+faststart',str(R/'listing-and-standoff.mp4')])
checks=[]
for path,duration in [(R/'shared-listing.mp4',9),(R/'listing-and-standoff.mp4',13),(full,164)]:
 run(['-threads','1','-i',str(path),'-f','null','-'])
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_name,width,height,r_frame_rate,nb_frames,sample_rate,channels','-of','json',str(path)]))
 v=next(s for s in probe['streams'] if s.get('codec_name')=='h264');assert [v['width'],v['height']]==[1920,1080];assert v['r_frame_rate']=='24/1';assert int(v['nb_frames'])==duration*24
 assert abs(float(probe['format']['duration'])-duration)<.1
 assert any(s.get('codec_name')=='aac' for s in probe['streams'])
 checks.append(dict(file=path.name,full_decode='passed',probe=probe,sha256=hashlib.sha256(path.read_bytes()).hexdigest()));print(path.name,'verified',flush=True)
(R/'verification.json').write_text(json.dumps(checks,indent=2))
# Timed captions follow the edit; no duplicated offers/payout passage remains.
def sec(s):
 h,m,z=s.split(':');return int(h)*3600+int(m)*60+float(z)
def stamp(t):
 n=round(t*1000);return f'{n//3600000:02}:{n//60000%60:02}:{n//1000%60:02}.{n%1000:03}'
raw=(old/'captions.vtt').read_text();caps=[]
for match in re.finditer(r'(\d\d:\d\d:\d\d\.\d{3}) --> (\d\d:\d\d:\d\d\.\d{3})[^\n]*\n([^\n]+)',raw):
 a,z=map(sec,match.group(1,2));text=match.group(3)
 for lo,hi,offset in [(0,77,0),(102,180,-16)]:
  left,right=max(a,lo),min(z,hi)
  if right>left:caps.append((left+offset,right+offset,text))
caps += [(77,79.6,'One product page. Separate seller offers.'),(79.6,83.3,'New sellers join the existing listing with their own inventory and prices.'),(83.3,86,'The selected seller receives the marketplace payout, after deductions.')]
(R/'captions.vtt').write_text('WEBVTT\n\n'+'\n\n'.join(f'{stamp(a)} --> {stamp(z)}\n{text}' for a,z,text in sorted(caps))+'\n')
(R/'EDIT.md').write_text('''# Tighter story cut · 2:44\n\n0:00–1:17: original retail, brand outsourcing, helpful reseller, tools, YouTube classes and theft sequence.\n1:17–1:26: new continuous shared-listing shot. Three newcomers arrive; exactly one order/settlement goes to Quick Flip. Sources/prices are illustrative.\n1:26–1:30: original four-way glare.\n1:30–1:54: fixed MSRP versus falling online offers, seller/brand economics, retail pressure.\n1:54–2:44: latest redesigned ReRoute desktop and retail-orchestration ending.\n\nRemoved original1:17–1:42: repeated offers-table transition, repeated single-offer purchase, and repeated rotating payout examples. Replaced25seconds with9seconds. Net reduction16seconds.\n\nSound effects were retimed to the edit. No narration, external generation or credits spent. Previous3:00cut preserved.\n''')
print('TIGHT CUT COMPLETE: 164 seconds / 3936 frames',flush=True)
