"""Single bounded reference-conditioned motion benchmark, using the actual video frame.
Never use the simplified rig or rough storyboard as an image-conditioning reference.
"""
from pathlib import Path
import os,sys,time,json,traceback,hashlib
root=Path('/home/ubuntu/video_generation');out=root/'outputs/wan-reference-quality-v1';out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(root/'envs/wan-0351'))
os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
state=out/'render-state.json';start=time.time()
def save(status,**kw):state.write_text(json.dumps({'status':status,'observed_unix':time.time(),'elapsed_seconds':round(time.time()-start,1),**kw},indent=2))
try:
 import torch
 from diffusers import WanImageToVideoPipeline,AutoencoderKLWan
 from diffusers.utils import export_to_video
 from PIL import Image
 torch.backends.cudnn.enabled=False
 torch.backends.cuda.matmul.allow_tf32=True
 torch.set_num_threads(8)
 # Diffusers 0.36 passes enable_gqa=False even for ordinary attention. Torch2.4
 # predates this keyword. Strip only the false no-op; reject actual GQA requests.
 native_sdpa=torch.nn.functional.scaled_dot_product_attention
 def compatible_sdpa(*args,**kwargs):
  if kwargs.pop('enable_gqa',False):raise RuntimeError('Actual GQA requested; unsupported by this bounded Torch2.4 compatibility adapter')
  return native_sdpa(*args,**kwargs)
 probe=torch.randn(1,2,4,8,device='cuda')
 assert torch.equal(native_sdpa(probe,probe,probe),compatible_sdpa(probe,probe,probe,enable_gqa=False))
 torch.nn.functional.scaled_dot_product_attention=compatible_sdpa
 # Local CUDA package conflict workaround is per process; shared CUDA packages untouched.
 save('loading',reference='actual original video frame at 0.7s',model='Wan2.2-TI2V-5B',frames=33,width=1280,height=704,steps=35)
 assert hashlib.sha256((out/'actual-original-reference.mp4').read_bytes()).hexdigest()=='55adea3ae06befac7ed142713157e8920622712e1b47b2e39ec7fd3e8e40e27d', 'Reference video changed; stop rather than fall back to sketches'
 model=root/'models/wan22-ti2v5b'
 vae=AutoencoderKLWan.from_pretrained(model,subfolder='vae',torch_dtype=torch.float32,local_files_only=True)
 pipe=WanImageToVideoPipeline.from_pretrained(model,vae=vae,torch_dtype=torch.bfloat16,local_files_only=True)
 pipe.enable_model_cpu_offload();pipe.vae.enable_tiling()
 prompt=('The same flat two-dimensional educational cartoon birds in the reference remain on their shelves. '
         'Preserve their exact rounded oval proportions, tiny paired eyes, small curved wings, muted ochre, sage, coral and lavender palette, and dark navy shelf environment. '
         'The central gold bird makes a small surprised hop and lands naturally. Nearby birds turn their eyes toward it, blink and shift their wings subtly. '
         'The camera makes a gentle controlled pullback. Smooth expressive character acting, coherent anatomy and stable flat vector-style linework. '
         'No new objects, no new characters, no transformations, no boxes replacing birds. No additional typography.')
 negative=('photorealistic, 3d render, glossy, texture change, rough sketch, storyboard, malformed body, extra eyes, extra beaks, '
           'fused characters, disappearing character, cardboard box character, large human eyes, morphing, melting, flickering, '
           'shaking camera, new text, gibberish lettering, extreme zoom')
 (out/'prompt.json').write_text(json.dumps({'positive':prompt,'negative':negative,'seed':731105,'reference':'reference-input.jpg','purpose':'preserve actual supplied artwork while testing model motion; not final opener'},indent=2))
 image=Image.open(out/'reference-input.jpg').convert('RGB')
 def callback(p,step,timestep,kwargs):
  save('denoising',step=step+1,total_steps=35,peak_gpu_gib=round(torch.cuda.max_memory_allocated()/1024**3,2));return kwargs
 save('starting_inference')
 frames=pipe(image=image,prompt=prompt,negative_prompt=negative,width=1280,height=704,num_frames=33,num_inference_steps=35,guidance_scale=5.0,output_type="pil",generator=torch.Generator('cpu').manual_seed(731105),callback_on_step_end=callback).frames[0]
 save('encoding',frames=len(frames))
 export_to_video(frames,str(out/'reference-motion-wan.mp4'),fps=24,quality=8)
 for i in [0,8,16,24,32]:frames[i].save(out/f'frame-{i:03d}.jpg',quality=95)
 save('complete',output=str(out/'reference-motion-wan.mp4'),frames=len(frames),peak_gpu_gib=round(torch.cuda.max_memory_allocated()/1024**3,2))
except Exception:
 save('failed',error=traceback.format_exc());raise
