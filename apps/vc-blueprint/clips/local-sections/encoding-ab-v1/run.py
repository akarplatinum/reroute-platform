"""Controlled encode comparison: same lossless native frames, no new artwork/model calls."""
from pathlib import Path
import importlib.util,subprocess,time,json,re,hashlib,concurrent.futures
R=Path(__file__).resolve().parent;B=R.parent
sp=importlib.util.spec_from_file_location('ab_source',B/'motion-lab-v2/render.py');S=importlib.util.module_from_spec(sp);sp.loader.exec_module(S)
CASES={'A_veryfast_crf18':['-preset','veryfast','-crf','18'],'B_slow_8Mbps':['-preset','slow','-b:v','8M','-maxrate','10M','-bufsize','16M','-profile:v','high','-level','4.1'],'C_slow_crf18':['-preset','slow','-crf','18']}
def ff(args,capture=False):return subprocess.run(['ffmpeg','-hide_banner','-nostdin','-y']+args,check=True,text=True,stdout=subprocess.PIPE if capture else None,stderr=subprocess.PIPE if capture else None)
def encode(item):
 name,opts=item;start=time.monotonic();out=R/(name+'.mp4')
 ff(['-loglevel','error','-i',str(R/'lossless-master.mkv'),'-an','-c:v','libx264',*opts,'-threads','2','-pix_fmt','yuv420p','-r','24','-movflags','+faststart',str(out)])
 elapsed=time.monotonic()-start
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=width,height,r_frame_rate,bit_rate,nb_frames','-show_entries','format=duration,size','-of','json',str(out)]))
 proc=ff(['-i',str(out),'-i',str(R/'lossless-master.mkv'),'-filter_complex','[0:v]format=yuv420p,setsar=1[d];[1:v]format=yuv420p,setsar=1[r];[d][r]ssim','-an','-f','null','-'],True)
 matches=re.findall(r'All:([0-9.]+)',proc.stderr)
 row={'case':name,'options':opts,'encode_seconds':round(elapsed,3),'bytes':out.stat().st_size,'probe':probe,'ssim_after_matching_yuv420p_conversion':float(matches[-1]) if matches else None,'sha256':hashlib.sha256(out.read_bytes()).hexdigest()};print(json.dumps(row),flush=True);return row
if __name__=='__main__':
 started=time.monotonic();raw=R/'lossless-master.mkv'
 p=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-r','24','-i','pipe:0','-an','-c:v','ffv1','-level','3','-g','1','-pix_fmt','bgr0','-threads','2',str(raw)],stdin=subprocess.PIPE)
 for k in range(240):
  p.stdin.write(S.frame(k/24).tobytes())
  if k%48==0:print('LOSSLESS SOURCE',k,'/240',flush=True)
 p.stdin.close();assert p.wait()==0
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(encode,CASES.items()))
 # Side-by-side at half size; keep full-size originals for detail inspection.
 ff(['-loglevel','error','-i',str(R/'A_veryfast_crf18.mp4'),'-i',str(R/'B_slow_8Mbps.mp4'),'-filter_complex',"[0:v]scale=960:540,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='A - veryfast CRF 18':x=25:y=25:fontsize=27:fontcolor=white:box=1:boxcolor=black@0.7[a];[1:v]scale=960:540,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:text='B - slow target 8 Mbps':x=25:y=25:fontsize=27:fontcolor=white:box=1:boxcolor=black@0.7[b];[a][b]hstack[out]",'-map','[out]','-an','-c:v','libx264','-preset','medium','-crf','15','-threads','2','-movflags','+faststart',str(R/'encoding-comparison.mp4')])
 report={'status':'complete','source':'same freshly generated lossless RGB frames from motion-lab-v2','seconds':10,'dimensions':[1920,1080],'fps':24,'frames':240,'audio':'omitted to isolate video','provider_calls':0,'cases':results,'master_bytes':raw.stat().st_size,'master_sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),'source_sha256':hashlib.sha256((B/'motion-lab-v2/render.py').read_bytes()).hexdigest(),'elapsed_seconds':round(time.monotonic()-started,2),'limits':['SSIM measures encoding fidelity, not acting/art quality.','Metric matches both inputs to yuv420p; it does not measure RGB-to-YUV/chroma subsampling losses.','Global SSIM can hide localized banding.','Half-size side-by-side is for playback comparison, not pixel-level proof; inspect full-size originals.','8Mbps is a target with10Mbps ceiling, not strict CBR.']};(R/'results.json').write_text(json.dumps(report,indent=2));print('COMPARISON COMPLETE',flush=True)
