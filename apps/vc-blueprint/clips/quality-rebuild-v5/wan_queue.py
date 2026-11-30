from pathlib import Path
import json,time,subprocess,fcntl,base64,os
r=Path('/home/ubuntu/video_generation/outputs/wan-reference-quality-v1');r.mkdir(exist_ok=True,parents=True)
lock=open(r/'render.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
start=time.monotonic()
while True:
 state=json.loads((r/'setup-state.json').read_text())
 if state['status']=='failed':raise RuntimeError('Isolated setup failed; see setup-state.json')
 if state['status']=='model_ready':break
 if time.monotonic()-start>900:raise TimeoutError('Model download not ready within bounded queue wait')
 (r/'render-state.json').write_text(json.dumps({'status':'waiting_for_model_weights','observed_unix':time.time()},indent=2));time.sleep(10)
used=subprocess.check_output(['nvidia-smi','--query-gpu=memory.used','--format=csv,noheader,nounits'],text=True)
if int(used.strip())>256:raise RuntimeError('GPU became occupied; refusing concurrent render')
assert (r/'reference-input.jpg').exists(),'Actual-video input required; no fallback to sketches'
subprocess.run(['/home/ubuntu/video_generation/venv/bin/python','-u',str(r/'render.py')],timeout=1500,check=True)
