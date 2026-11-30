import os
os.environ['HF_HUB_OFFLINE']='1'
os.environ['TRANSFORMERS_OFFLINE']='1'
import json,time,traceback
from pathlib import Path
import torch
# Per-process workaround: shared cuDNN path contains incompatible CUDA 12/13 packages.
# Native CUDA convolution was verified on this GPU; do not alter installed libraries.
torch.backends.cudnn.enabled=False
from diffusers import AnimateDiffPipeline,MotionAdapter,DDIMScheduler
from diffusers.loaders.single_file_utils import convert_animatediff_checkpoint_to_diffusers
from diffusers.utils import export_to_video
ROOT=Path('/home/ubuntu/video_generation/outputs/reroute-opening-pilot-v2')
ROOT.mkdir(parents=True,exist_ok=True)
state=ROOT/'state.json'
def update(stage,**kw):
 state.write_text(json.dumps({'stage':stage,'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),**kw},indent=2))
if state.exists() and json.loads(state.read_text()).get('stage') in ['loading','generating','complete']:
 raise SystemExit('Existing attempt found; inspect before rerunning')
prompt=('flat vector illustration of a grocery storefront, cream windows, coral awning, '
        'dark navy street, muted teal and mustard, clean two tone shading, two human shoppers')
params={'width':512,'height':288,'frames':8,'fps':8,'steps':25,'seed':731101,'prompt':prompt,
 'base_model':'local SD1.5','motion':'local AnimateDiff mm_sd_v15_v2','purpose':'local draft production test; not final approved art',
 'image_references':[], 'style_direction':'text description from original reference; this pipeline has no video-style reference input', 'higgsfield_credits':0,'cudnn_enabled':False}
(ROOT/'request.json').write_text(json.dumps(params,indent=2))
t0=time.monotonic()
try:
 update('loading')
 ckpt=torch.load('/home/ubuntu/video_generation/models/animatediff/mm_sd_v15_v2.ckpt',map_location='cpu',weights_only=True)
 ckpt=ckpt.get('state_dict',ckpt)
 adapter=MotionAdapter(use_motion_mid_block=any(k.startswith('mid_block') for k in ckpt))
 loaded=adapter.load_state_dict(convert_animatediff_checkpoint_to_diffusers(ckpt),strict=False)
 if loaded.unexpected_keys or any(not k.endswith('.pos_embed.pe') for k in loaded.missing_keys):
  raise RuntimeError(f'Learned adapter weights did not load: {loaded}')
 # Diffusers builds these sinusoidal buffers deterministically; its converter omits them.
 for missing_key in loaded.missing_keys:
  prefix=missing_key.removesuffix('.transformer_blocks.0.pos_embed.pe')
  source_key=prefix+'.temporal_transformer.transformer_blocks.0.attention_blocks.0.pos_encoder.pe'
  if source_key in ckpt and not torch.allclose(adapter.state_dict()[missing_key],ckpt[source_key].to(dtype=torch.float32),atol=1e-5):
   raise RuntimeError(f'Positional buffer mismatch: {missing_key}')
 adapter=adapter.to(dtype=torch.float16).eval()
 del ckpt
 pipe=AnimateDiffPipeline.from_pretrained('/home/ubuntu/video_generation/models/sd15',motion_adapter=adapter,torch_dtype=torch.float16,local_files_only=True)
 pipe.scheduler=DDIMScheduler.from_config(pipe.scheduler.config,beta_schedule='linear',steps_offset=1,clip_sample=False)
 pipe.enable_vae_slicing()
 pipe.enable_model_cpu_offload()
 torch.cuda.reset_peak_memory_stats()
 token_count=len(pipe.tokenizer(prompt).input_ids)
 if token_count>77: raise RuntimeError(f'Prompt exceeds encoder limit: {token_count}')
 update('generating',settings=params,prompt_tokens=token_count)
 output=pipe(prompt=prompt,negative_prompt='photograph, photorealism, 3d render, glossy plastic, rough sketch, heavy black outlines, distorted architecture, flicker, blurry, illegible text, watermark',num_frames=32,width=768,height=432,num_inference_steps=36,guidance_scale=7.5,generator=torch.Generator('cpu').manual_seed(731101)).frames[0]
 frames=ROOT/'frames';frames.mkdir(exist_ok=True)
 for i,f in enumerate(output):f.save(frames/f'{i:04d}.png')
 export_to_video(output,str(ROOT/'retail-opening-native.mp4'),fps=8)
 update('complete',elapsed_seconds=round(time.monotonic()-t0,2),frames=len(output),native_width=512,native_height=288,native_fps=8,duration_seconds=len(output)/8,peak_vram_bytes=torch.cuda.max_memory_allocated(),output='retail-opening-native.mp4')
except Exception as e:
 update('failed',error=str(e),elapsed_seconds=round(time.monotonic()-t0,2));traceback.print_exc();raise
