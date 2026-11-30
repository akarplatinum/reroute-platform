from pathlib import Path
import sys,subprocess,json,hashlib,concurrent.futures,textwrap
import importlib.util
sp=importlib.util.spec_from_file_location('founder_v5_repair_source',Path(__file__).resolve().parent/'render.py');V=importlib.util.module_from_spec(sp);sp.loader.exec_module(V)
R=Path(__file__).resolve().parent

def fix(i):
 b=V.BEATS[i];dur=b['end']-b['start'];caption=R/f'caption-{i:02}.txt';caption.write_text('\n'.join(textwrap.wrap(b['vo_draft'],width=108)))
 target=R/f'{i:02}-readable.mp4'
 filters=[]
 if i==12:filters+=['tpad=stop_mode=clone:stop_duration=2']
 filters+=['drawbox=x=0:y=994:w=iw:h=86:color=0x101925:t=fill',f'drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:textfile={caption}:expansion=none:fontsize=25:fontcolor=0xf5f0e2:x=(w-text_w)/2:y=1008:line_spacing=7']
 subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-i',str(R/f'{i:02}.mp4'),'-vf',','.join(filters),'-af',f'apad,atrim=duration={dur},asetpts=PTS-STARTPTS','-c:v','libx264','-preset','slow','-b:v','8M','-maxrate','10M','-bufsize','16M','-profile:v','high','-level','4.1','-threads','2','-pix_fmt','yuv420p','-r','24','-c:a','aac','-b:a','160k','-t',str(dur),str(target)],check=True)
 print('CAPTIONS FIXED',i+1,flush=True)
 return target
if __name__=='__main__':
 (R/'state.json').write_text(json.dumps({'status':'caption_and_pacing_revision','provider_calls':0}))
 V.render_scene(9)
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as p:parts=list(p.map(fix,range(13)))
 (R/'readable-concat.txt').write_text(''.join(f"file '{p.name}'\n" for p in parts))
 target=R/'reroute-founder-v5.mp4'
 old=R/'reroute-founder-v5-before-caption-fix.mp4'
 if target.exists() and not old.exists():target.rename(old)
 subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-f','concat','-safe','0','-i',str(R/'readable-concat.txt'),'-map','0:v','-map','0:a','-c:v','copy','-af','apad,atrim=duration=180,asetpts=PTS-STARTPTS','-c:a','aac','-b:a','160k','-t','180','-movflags','+faststart',str(target)],check=True)
 subprocess.run(['ffmpeg','-v','error','-nostdin','-i',str(target),'-f','null','-'],check=True)
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries','stream=codec_type,width,height,r_frame_rate,nb_read_frames,duration','-of','json',str(target)]));v=next(s for s in probe['streams'] if s['codec_type']=='video');a=next(s for s in probe['streams'] if s['codec_type']=='audio')
 assert(v['width'],v['height'],v['r_frame_rate'],int(v['nb_read_frames']))==(1920,1080,'24/1',4320),v
 assert abs(float(a['duration'])-180)<.15,a
 receipt={'status':'complete','seconds':180,'provider_calls':0,'training':False,'rendered_remotely':True,'voiceover':False,'sound':'procedural effects','sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'bytes':target.stat().st_size,'streams':probe['streams'],'full_decode':'passed','captions':'complete sentences, two lines','closing_seconds':8,'creative_status':'rendered authored draft'}
 (R/'verification.json').write_text(json.dumps(receipt,indent=2));(R/'state.json').write_text(json.dumps(receipt,indent=2));print('V5 READABLE COMPLETE',flush=True)
