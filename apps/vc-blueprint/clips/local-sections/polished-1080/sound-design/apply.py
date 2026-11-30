"""Apply one consistent effects-only master to the film, parts and local section assets."""
from pathlib import Path
import subprocess,json,hashlib,shutil,re
R=Path(__file__).parent;B=R.parent;backup=R/'before-sfx-v2';backup.mkdir(exist_ok=True);master=R/'effects-master.wav'
def video_hash(p):
 return subprocess.check_output(['ffmpeg','-v','error','-nostdin','-threads','1','-i',str(p),'-map','0:v:0','-c:v','copy','-f','hash','-hash','sha256','-']).decode().strip()
def probe(p):return json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)]))
jobs=[('reroute-opening-1080.mp4',0,180),('part-01-1080.mp4',0,82),('part-02-1080.mp4',82,48),('part-03-1080.mp4',130,50),('centered-agent-demo.mp4',140,20)]
offset=0
for n in range(1,11):
 dur=34 if n==1 else 24 if n<=5 else 10;jobs.append((f'section-{n:02d}-1080.mp4',offset,dur));offset+=dur
assert offset==180
records=[]
for name,start,dur in jobs:
 canonical=B/name;saved=backup/name
 if not saved.exists():shutil.copy2(canonical,saved)
 source=saved;target=B/(canonical.stem+'-sfx.mp4');before=video_hash(source)
 subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-threads','1','-i',str(source),'-ss',str(start),'-i',str(master),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k','-ar','48000','-ac','2','-t',str(dur),'-movflags','+faststart',str(target)],check=True)
 info=probe(target);v=next(s for s in info['streams'] if s['codec_type']=='video');a=next(s for s in info['streams'] if s['codec_type']=='audio')
 assert (v['width'],v['height'])==(1920,1080) and int(v['nb_frames'])==dur*24 and v['avg_frame_rate']=='24/1'
 assert a['sample_rate']=='48000' and a['channels']==2 and abs(float(info['format']['duration'])-dur)<.15
 assert video_hash(target)==before,'Picture bitstream changed during audio-only replacement'
 # Decode all new AAC tracks; full movie/parts/preview also receive a complete video+audio decode.
 cmd=['ffmpeg','-v','error','-xerror','-nostdin','-threads','1','-i',str(target)]
 if name.startswith('section-'):cmd+=['-map','0:a:0']
 subprocess.run(cmd+['-f','null','-'],check=True)
 shutil.copy2(target,canonical)
 record=dict(file=name,sfx_file=target.name,seconds=dur,frames=dur*24,dimensions=[1920,1080],fps=24,audio_sample_rate=48000,audio_channels=2,audio_decode='passed',video_payload_unchanged=True,video_payload_sha256=before.split('=')[-1],full_decode='passed' if not name.startswith('section-') else 'not repeated; picture payload unchanged and full AAC track decoded',sha256=hashlib.sha256(canonical.read_bytes()).hexdigest(),sound_revision='sfx-v2',voiceover=False)
 records.append(record);print(json.dumps({'updated':name,'start':start,'seconds':dur,'picture_unchanged':True}),flush=True)
# Measure the actual delivery AAC, rather than claiming the WAV target equals delivery loudness.
analysis=subprocess.run(['ffmpeg','-v','info','-nostdin','-threads','1','-i',str(B/'reroute-opening-1080.mp4'),'-vn','-af','loudnorm=I=-18:TP=-2:LRA=10:print_format=json','-f','null','-'],capture_output=True,text=True,check=True)
match=re.findall(r'\{\s*"input_i".*?\}',analysis.stderr,re.S);assert match,'Missing loudness measurement';loud=json.loads(match[-1]);assert float(loud['input_tp'])<-.1,'AAC delivery clips or exceeds peak allowance'
receipt=dict(revision='sfx-v2',source='Original local procedural synthesis',voiceover=False,music=False,external_samples=False,higgsfield_calls=0,cues=len(json.loads((R/'cue-sheet.json').read_text())['events']),delivery_loudness=loud,files=records)
(R/'verification.json').write_text(json.dumps(receipt,indent=2))
p=B/'verification.json'
if not (backup/'verification.json').exists():shutil.copy2(p,backup/'verification.json')
old=json.loads(p.read_text());byname={d['file']:d for d in records}
old['full']=byname[old['full']['file']];old['parts']=[byname[d['file']] for d in old['parts']];old['sections']=[byname[d['file']] for d in old['sections']];old['audio']='Synchronized effects-only mix, original local synthesis; no narration or music';old['voiceover']='deferred by user';old['sound_design_verification']='sound-design/verification.json';p.write_text(json.dumps(old,indent=2))
for n in range(1,11):
 p=B/f'section-{n:02d}-manifest.json';d=json.loads(p.read_text());d['sha256']=byname[f'section-{n:02d}-1080.mp4']['sha256'];d['sound_revision']='sfx-v2';d['audio']='Synchronized48kHz stereo effects only; no voiceover';p.write_text(json.dumps(d,indent=2))
for name in ['index.html','centered-agent.html']:
 p=B/name;s=p.read_text()
 for original,_,_ in jobs:
  if not original.startswith('section-'):s=s.replace(original,Path(original).stem+'-sfx.mp4')
 if name=='index.html':s=s.replace('</h1>','</h1><p><strong>Sound-effects mix added.</strong> Typing, UI actions, paper, sends, teleporting, glare, price drops and payouts. No voiceover.</p><p><a href="sound-design/effects-master.wav">Download effects-only master</a> · <a href="sound-design/cue-sheet.md">Cue sheet</a></p>',1)
 s=s.replace('Final voiceover and creative approval remain pending.','Voiceover is deferred; this cut uses sound effects only. Creative review remains pending.').replace('Audio is local effects; final voiceover remains pending.','Audio is synchronized sound effects only; voiceover can be added later.')
 p.write_text(s)
print(json.dumps({'complete':True,'cues':receipt['cues'],'loudness_lufs':loud['input_i'],'true_peak_dbtp':loud['input_tp'],'full_video':str(B/'reroute-opening-1080-sfx.mp4')},indent=2),flush=True)
