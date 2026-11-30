from pathlib import Path
import subprocess,json
p=Path(__file__).resolve().parent
old=p.parent/'polished-1080'
parts=[(old/'part-01-1080-sfx.mp4',82),(old/'part-02-1080-sfx.mp4',48),(p/'ending-rebuild.mp4',50)]
segments=[p/f'tight-{i}.mp4' for i in [0,10,20,30,40]]
assert all(x.exists() for x in segments)
ending_list=p/'ending.ffconcat'
ending_list.write_text('ffconcat version 1.0\n'+''.join("file '"+str(x)+"'\nduration 10\n" for x in segments))
subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-f','concat','-safe','0','-i',str(ending_list),'-ss','130','-i',str(old/'sound-design/effects-master.wav'),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k','-t','50','-movflags','+faststart',str(p/'ending-rebuild.mp4')],check=True)
assert all(x.exists() for x,d in parts)
listing=p/'assembly.ffconcat'
listing.write_text('ffconcat version 1.0\n'+''.join("file '"+str(x)+"'\nduration "+str(d)+"\n" for x,d in parts))
out=p/'reroute-full-revised-ending.mp4'
subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-f','concat','-safe','0','-i',str(listing),'-i',str(old/'sound-design/effects-master.wav'),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k','-t','180','-movflags','+faststart',str(out)],check=True)
for target in [p/'ending-rebuild.mp4',out]:
 subprocess.run(['ffmpeg','-v','error','-threads','1','-i',str(target),'-f','null','-'],check=True)
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration:stream=codec_name,width,height,r_frame_rate,sample_rate,channels','-of','json',str(target)]))
 expected=180 if target==out else 50
 assert abs(float(probe['format']['duration'])-expected)<.1
 (p/(target.stem+'-verification.json')).write_text(json.dumps(dict(full_decode='passed',probe=probe),indent=2))
 print(target.name,'verified',flush=True)
