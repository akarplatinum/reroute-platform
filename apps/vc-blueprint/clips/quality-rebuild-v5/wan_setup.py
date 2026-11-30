from pathlib import Path
import os,sys,json,time,subprocess,shutil,traceback
root=Path('/home/ubuntu/video_generation');out=root/'outputs/wan-reference-quality-v1';out.mkdir(parents=True,exist_ok=True)
state=out/'setup-state.json'
def save(status,**kw):state.write_text(json.dumps({'status':status,'observed_unix':time.time(),**kw},indent=2))
try:
 free=shutil.disk_usage(root).free
 weights=list((root/'models/wan22-ti2v5b').glob('*/*.safetensors'))
 ready=len(weights)==9 and sum(p.stat().st_size for p in weights)>34_000_000_000
 if free<39*1024**3 and not ready:raise RuntimeError(f'Need 39GiB free for bounded download; found {free/1024**3:.1f}GiB')
 target=root/'envs/wan-0351';target.mkdir(parents=True,exist_ok=True)
 save('installing_isolated_libraries',free_bytes=free)
 subprocess.run([sys.executable,'-m','pip','install','--disable-pip-version-check','--no-deps','--target',str(target),'diffusers==0.36.0','transformers==4.52.4','accelerate==1.10.1','huggingface_hub==0.34.4','tokenizers==0.21.4','ftfy==6.3.1','peft==0.17.1','wcwidth==0.2.13'],check=True)
 sys.path.insert(0,str(target))
 from diffusers import WanImageToVideoPipeline,AutoencoderKLWan
 from huggingface_hub import snapshot_download
 import inspect
 print('Wan image pipeline imports:',inspect.signature(WanImageToVideoPipeline.__call__),flush=True)
 save('downloading_pinned_model',repository='Wan-AI/Wan2.2-TI2V-5B-Diffusers',revision='b8fff7315c768468a5333511427288870b2e9635')
 model=snapshot_download('Wan-AI/Wan2.2-TI2V-5B-Diffusers',revision='b8fff7315c768468a5333511427288870b2e9635',local_dir=str(root/'models/wan22-ti2v5b'),allow_patterns=['model_index.json','scheduler/*','text_encoder/*','tokenizer/*','transformer/*','vae/*'],max_workers=3)
 save('model_ready',path=model,free_bytes=shutil.disk_usage(root).free)
except Exception:
 save('failed',error=traceback.format_exc());raise
