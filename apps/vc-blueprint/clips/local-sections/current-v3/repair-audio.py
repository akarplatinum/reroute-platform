"""Preserve rendered video; pad the audio tail and verify before replacing the file."""
from pathlib import Path
import subprocess,json,hashlib,datetime,sys
R=Path(__file__).resolve().parent

def probe(p):
 return json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries','stream=codec_type,width,height,r_frame_rate,nb_read_frames,duration','-of','json',str(p)]))
def video(p):
 return next(x for x in probe(p)['streams'] if x['codec_type']=='video')
def check_video(v):
 assert (v['width'],v['height'],v['r_frame_rate'],int(v['nb_read_frames']))==(1920,1080,'24/1',4320),v

def repair(folder=R):
 folder=Path(folder);src=folder/'reroute-v3.mp4';tmp=folder/'reroute-v3-audio-fixed.mp4'
 before=probe(src);check_video(next(x for x in before['streams'] if x['codec_type']=='video'))
 # No -frames:v: it can stop muxing before the padded audio finishes draining.
 subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-i',str(src),'-map','0:v:0','-map','0:a:0','-c:v','copy','-af','apad,atrim=duration=180,asetpts=PTS-STARTPTS','-c:a','aac','-b:a','192k','-ar','48000','-t','180','-movflags','+faststart',str(tmp)],check=True)
 after=probe(tmp);v=next(x for x in after['streams'] if x['codec_type']=='video');a=next(x for x in after['streams'] if x['codec_type']=='audio');check_video(v)
 assert abs(float(a['duration'])-180)<.15,a
 subprocess.run(['ffmpeg','-v','error','-nostdin','-i',str(tmp),'-f','null','-'],check=True)
 # Verify packet payloads match; remux must not alter a single video packet.
 def packet_hash(p):
  return subprocess.check_output(['ffmpeg','-v','error','-nostdin','-i',str(p),'-map','0:v:0','-c','copy','-f','hash','-hash','sha256','-']).decode().strip()
 h=packet_hash(src);assert h==packet_hash(tmp),'Video changed unexpectedly'
 tmp.replace(src)
 record=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),rendered_remotely=True,video=v,audio=a,full_decode='passed',video_packet_sha256=h,video_packets_preserved=True,previous_audio=next(x for x in before['streams'] if x['codec_type']=='audio'),repair='Audio tail padded; video stream copied unchanged',sha256=hashlib.sha256(src.read_bytes()).hexdigest(),voiceover=False,provider_calls=0,training_job=False)
 (folder/'verification.json').write_text(json.dumps(record,indent=2));(folder/'remote-state.txt').write_text('complete\n');print(json.dumps(record,indent=2))
if __name__=='__main__':repair(Path(sys.argv[1]) if len(sys.argv)>1 else R)
