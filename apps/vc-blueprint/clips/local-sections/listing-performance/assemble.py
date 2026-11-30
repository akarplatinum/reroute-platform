from pathlib import Path
import subprocess,json,hashlib,re,shutil
R=Path(__file__).parent;B=R.parent;old=B/'polished-1080'
def run(args):subprocess.run(['ffmpeg','-v','error','-nostdin','-y']+args,check=True)
parts=[(old/'section-01-1080-sfx.mp4',34),(old/'section-02-1080-sfx.mp4',24),(B/'listing-tight-cut/theft-no-repeat.mp4',19),(R/'shared-listing.mp4',13),(old/'section-05-1080-sfx.mp4',24),(B/'ending-art/ending-rebuild.mp4',50)]
assert sum(d for p,d in parts)==164 and all(p.exists() for p,d in parts)
(R/'story.ffconcat').write_text('ffconcat version 1.0\n'+''.join("file '"+str(p)+"'\nduration "+str(d)+"\n" for p,d in parts))
run(['-i',str(old/'sound-design/effects-master.wav'),'-i',str(R/'listing-effects.wav'),'-filter_complex','[0:a]atrim=start=0:end=77,asetpts=PTS-STARTPTS[a];[0:a]atrim=start=106:end=180,asetpts=PTS-STARTPTS[c];[a][1:a][c]concat=n=3:v=0:a=1[out]','-map','[out]','-c:a','pcm_s24le',str(R/'performance-effects.wav')])
full=R/'reroute-performance-cut.mp4'
run(['-f','concat','-safe','0','-i',str(R/'story.ffconcat'),'-i',str(R/'performance-effects.wav'),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k','-t','164','-movflags','+faststart',str(full)])
shutil.copy2(R/'shared-listing.mp4',R/'listing-and-standoff.mp4')
checks=[]
for path,duration in [(R/'shared-listing.mp4',13),(full,164)]:
 run(['-threads','1','-i',str(path),'-f','null','-'])
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_name,width,height,r_frame_rate,nb_frames,sample_rate,channels','-of','json',str(path)]))
 v=next(s for s in probe['streams'] if s.get('codec_name')=='h264')
 assert [v['width'],v['height']]==[1920,1080] and v['r_frame_rate']=='24/1' and int(v['nb_frames'])==duration*24
 assert abs(float(probe['format']['duration'])-duration)<.1 and any(s.get('codec_name')=='aac' for s in probe['streams'])
 checks.append(dict(file=path.name,full_decode='passed',probe=probe,sha256=hashlib.sha256(path.read_bytes()).hexdigest()));print(path.name,'verified',flush=True)
assert (R/'shared-listing.mp4').read_bytes()==(R/'listing-and-standoff.mp4').read_bytes()
(R/'verification.json').write_text(json.dumps(checks,indent=2))
def sec(s):
 h,m,z=s.split(':');return int(h)*3600+int(m)*60+float(z)
def stamp(t):
 n=round(t*1000);return f'{n//3600000:02}:{n//60000%60:02}:{n//1000%60:02}.{n%1000:03}'
raw=(old/'captions.vtt').read_text();caps=[]
for match in re.finditer(r'(\d\d:\d\d:\d\d\.\d{3}) --> (\d\d:\d\d:\d\d\.\d{3})[^\n]*\n([^\n]+)',raw):
 a,z=map(sec,match.group(1,2));text=match.group(3)
 for lo,hi,offset in [(0,77,0),(106,180,-16)]:
  left,right=max(a,lo),min(z,hi)
  if right>left:caps.append((left+offset,right+offset,text))
caps += [(77,79.6,'One product page. Separate seller offers.'),(79.6,83.3,'New sellers join the existing listing with their own inventory and prices.'),(83.3,86,'The selected seller receives the marketplace payout, after deductions.'),(86,90,'One listing. Competing sellers. Pressure on the same sale.')]
(R/'captions.vtt').write_text('WEBVTT\n\n'+'\n\n'.join(f'{stamp(a)} --> {stamp(z)}\n{text}' for a,z,text in sorted(caps))+'\n')
(R/'EDIT.md').write_text('''# Performance refinement · 2:44\n\nThe13second listing-to-standoff scene is rebuilt as one composition. Runtime and one-settlement rule remain unchanged.\n\n77–86s: arrivals, one order, original seller notices the loss, eyes narrow.\n86–90s: four facing portraits emerge over the same listing; narrowed eyelid silhouettes and pupil tracking; price column emphasis sets up the graph.\n90–114s: existing price-pressure and economics chapter.\n114–164s: latest redesigned ReRoute product/retail ending.\n\nOriginal0–77s preserved. No added sales loops, box props, narration or paid generation. Caption timing and effects match the rebuilt scene.\n''')
print('PERFORMANCE CUT COMPLETE:164s /3936frames',flush=True)
