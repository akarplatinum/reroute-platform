"""Read-only, scoped inventory; never reads credentials, cookies or shell history."""
from pathlib import Path
import shutil,subprocess,json,datetime
h=Path.home();dirs=['video_generation','lora_training_data','reroute-reference-library','youtube-reference-library']
out=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),tools={},directories={},note='File presence is not proof of successful scraping, training or live jobs.')
for tool in ['yt-dlp','youtube-dl']:
 p=shutil.which(tool);out['tools'][tool]=dict(installed=bool(p))
 if p:
  r=subprocess.run([p,'--version'],capture_output=True,text=True,timeout=8);out['tools'][tool]['version']=r.stdout.strip()[:120]
for rel in dirs:
 p=h/rel;v=dict(exists=p.exists())
 if p.exists():
  # Bounded traversal, excluding large environments and weights.
  import os
  video=[];records=[];count=0
  for base,ds,fs in os.walk(p):
   ds[:]=[d for d in ds if d not in ['venv','.venv','node_modules','.git','models','checkpoints','__pycache__']]
   if len(Path(base).relative_to(p).parts)>4:ds[:]=[];continue
   for f in fs:
    count+=1
    if count>5000:break
    q=Path(base)/f
    if q.suffix.lower() in ['.mp4','.webm','.mkv']:video.append(str(q.relative_to(p)))
    if any(k in f.lower() for k in ['download','youtube','archive','manifest','yt-dlp']):records.append(str(q.relative_to(p)))
   if count>5000:break
  v.update(files_examined=min(count,5000),truncated=count>5000,video_files_seen=len(video),video_examples=video[:12],reference_records=records[:30])
 out['directories'][rel]=v
print(json.dumps(out,indent=2))
