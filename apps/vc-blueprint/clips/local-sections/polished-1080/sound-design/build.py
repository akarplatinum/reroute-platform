"""Original procedural stereo sound design. No voice, music, samples or provider calls."""
from pathlib import Path
import numpy as np
import math,json,wave,subprocess,hashlib,re
R=Path(__file__).parent;SR=48000;DURATION=180
rng=np.random.default_rng(20261115)
def plan():
 events=[]
 def e(at,kind,dur=.2,amp=.15,pan=0):events.append(dict(at=at,kind=kind,duration=dur,amplitude=amp,pan=pan))
 e(.2,'air',1.7,.13,-.3);e(2.8,'swish',.48,.17,.25);e(3.25,'door',.6,.15,-.35)
 for t in [4.2,4.85,5.5,6.15,8.5,9.1,12.4]:e(t,'step',.17,.10,math.sin(t)*.4)
 e(8,'room',5.8,.013);e(10.1,'scanner',.12,.18,.35);e(10.28,'scanner',.10,.15,.35);e(11.3,'paper',.28,.10)
 e(14,'click',.07,.15);e(14.1,'projector',15.7,.012);e(17,'swish',.28,.11);e(21,'click',.06,.12)
 e(25,'paper',.32,.13);e(30.62,'knock',.12,.18,.6);e(30.88,'knock',.12,.15,.6);e(31.2,'servo',.52,.10,.6)
 e(34,'swish',.35,.16,-.2);e(35,'typing',1.3,.14,-.25)
 for t in [37.2,39.4,41.4]:e(t,'click',.06,.15,-.1);e(t+.12,'confirm',.19,.12,.15)
 e(42.8,'paper',.36,.12);e(44,'swish',.35,.17);e(45.1,'typing',.75,.12);e(46.3,'ui',.18,.14)
 e(49,'play',.23,.20);e(50.4,'boing',.32,.12,-.3);e(52.1,'click',.07,.17,.15);e(52.25,'coin',.32,.20,.25)
 for j,t in enumerate([55,55.7,56.4]):e(t,'pop',.11,.13,-.5+j*.5)
 e(58,'swish',.35,.16);e(60.1,'scanner',.11,.13);e(62,'paper',.25,.12)
 e(64,'servo',.45,.16,-.35);e(65.1,'click',.06,.11);e(67.4,'typing',.8,.11)
 for t in [70.2,71.1,72,73.1,74]:e(t,'step',.18,.13,-.2+(t-70)*.13)
 e(72.4,'paper',.65,.14,.2);e(75.8,'alarm',.65,.10,.6);e(77,'swish',.42,.17);e(79,'stamp',.18,.18,-.2);e(80.2,'coin',.32,.17,.3)
 e(82,'swish',.35,.17);e(83,'click',.07,.18,.4);e(83.25,'coin',.36,.19,-.3);e(85.2,'coin',.28,.16,-.3)
 e(87,'air',.45,.15)
 for t,pan in [(90,-.25),(93,.3),(96,.7)]:e(t,'portal',.6,.25,pan);e(t+.36,'land',.22,.18,pan)
 for t,pan in [(97.2,-.4),(99.4,-.1),(101.3,.35)]:e(t,'click',.055,.13,pan);e(t+.13,'coin',.32,.18,pan)
 e(102,'standoff',3.65,.20)
 for t,p in [(102,-.8),(102.13,-.3),(102.26,.3),(102.39,.8)]:e(t,'glint',.20,.18,p)
 for t in [103.3,104.15,105]:e(t,'heartbeat',.28,.15)
 e(105.72,'impact',.23,.19);e(106,'swish',.30,.19)
 for t in [106.65,108.35,110.15]:e(t,'drop',.27,.18)
 for t in [107,108,109,110,111]:e(t,'pop',.08,.10,math.sin(t)*.4)
 e(112,'stamp',.16,.16);e(112.5,'paper',.25,.13)
 for t in [113.0,115.5,117.3]:e(t,'coin',.28,.16,.25)
 e(118,'swish',.28,.17);e(120.5,'confirm',.24,.18);e(124,'swish',.30,.16);e(125.4,'door',.42,.12,-.5);e(127.1,'click',.07,.14,.5)
 e(130,'servo',.63,.17,-.65);e(131.15,'paper',.22,.13,.5);e(133,'swish',.4,.19);e(134.2,'ui',.24,.17)
 for t in [135.7,137.5]:e(t,'servo',.22,.09)
 e(140,'room',20,.006)
 for t,dur,p in [(140,1,-.15),(141.1,1.5,.05),(142.6,1.9,-.25),(145,.6,-.2),(150,1,-.15),(151,1.3,.1)]:e(t,'typing',dur,.13,p)
 for t in [142.5,145,148,150,156]:e(t,'click',.06,.16,.15)
 e(144.5,'confirm',.20,.14,-.35)
 for t in [145.1,145.45,145.8]:e(t,'pop',.10,.12,-.3)
 e(151.5,'paper',.4,.14,-.3);e(152.1,'printer',1.0,.14,-.35);e(153.9,'click',.07,.18,-.35);e(154,'send',.58,.22,-.2);e(154.5,'confirm',.20,.17)
 e(157,'typing',.35,.13,.3);e(157.5,'confirm',.25,.17,.35);e(158.2,'paper',.23,.10)
 e(160,'swish',.38,.18);e(160.8,'servo',.52,.13);e(162.1,'click',.07,.14);e(163,'swish',.35,.15)
 for t in [163.15,163.36,163.57,163.78]:e(t,'ui',.06,.07)
 e(164.2,'impact',.25,.12);e(167,'swish',.28,.16)
 for t,p in [(167.3,-.5),(168.2,0),(169.2,.55)]:e(t,'ui',.16,.13,p)
 e(169.65,'door',.35,.10,.55);e(170,'air',.8,.16);e(174,'stamp',.19,.15);e(177,'confirm',.23,.18);e(179.15,'ui',.25,.16)
 return sorted(events,key=lambda x:x['at'])
def noise(n,low,high):
 x=rng.normal(0,1,n);spec=np.fft.rfft(x);freq=np.fft.rfftfreq(n,1/SR);spec*=np.exp(-np.maximum(0,low-freq)**2/180**2)*np.exp(-np.maximum(0,freq-high)**2/650**2);v=np.fft.irfft(spec,n);return v/(np.max(np.abs(v))+1e-8)
def synth(kind,dur):
 n=round(dur*SR);t=np.arange(n)/SR;q=np.linspace(0,1,n);fade=np.sin(np.pi*q)**1.4
 def chirp(lo,hi):return np.sin(2*np.pi*(lo*t+(hi-lo)*t*t/(2*dur)))
 if kind in ['air','swish','send','portal']:
  v=noise(n,200,6000)*fade
  if kind=='portal':v=.55*v+.4*chirp(150,1050)*fade+.1*np.sin(2*np.pi*2200*t)*fade
  if kind=='send':v=.65*v+.35*chirp(650,2200)*fade
 elif kind in ['click','step','knock','land','stamp','impact','heartbeat']:
  f={'click':1100,'step':95,'knock':470,'land':75,'stamp':140,'impact':52,'heartbeat':68}[kind]
  v=(.65*np.sin(2*np.pi*f*t)+.35*noise(n,60,1800))*np.exp(-q*(16 if kind=='click' else 7))
  if kind=='heartbeat':v+=.5*np.sin(2*np.pi*62*t)*np.exp(-np.abs(q-.45)*20)
 elif kind=='coin':v=sum(w*np.sin(2*np.pi*f*t)*np.exp(-q*k) for f,w,k in [(2600,.5,5),(3407,.3,7),(4311,.2,9)])
 elif kind in ['scanner','confirm','ui','play','glint','drop','door']:
  lo,hi={'scanner':(1300,1300),'confirm':(750,1350),'ui':(800,1050),'play':(420,820),'glint':(1800,3600),'drop':(700,130),'door':(1200,900)}[kind];v=.72*chirp(lo,hi)*fade+.18*np.sin(2*np.pi*(lo*1.51)*t)*fade
 elif kind=='boing':v=(chirp(320,85)+.18*np.sin(2*np.pi*600*t))*np.exp(-q*5)*np.sin(np.pi*q)
 elif kind=='pop':v=chirp(550,90)*np.exp(-q*8)
 elif kind=='typing':
  v=np.zeros(n);at=0
  while at<n:
   length=min(n-at,round(.042*SR));tt=np.arange(length)/SR;z=(rng.normal(0,.45,length)+np.sin(2*np.pi*rng.uniform(700,1600)*tt)*.5)*np.exp(-tt*115);v[at:at+length]+=z;at+=round(rng.uniform(.06,.13)*SR)
 elif kind=='paper':v=noise(n,1200,7500)*fade*(.35+.65*np.abs(np.sin(2*np.pi*13*t)))
 elif kind=='servo':v=(chirp(190,260)+.35*noise(n,300,1800))*fade*(.6+.4*np.sin(2*np.pi*45*t))
 elif kind=='printer':v=(.8*noise(n,300,4500)+.2*np.sin(2*np.pi*290*t))*fade*(.4+.6*(np.sin(2*np.pi*14*t)>0))
 elif kind=='alarm':v=np.sin(2*np.pi*(1500*t+100*np.sin(2*np.pi*4*t)/(2*np.pi*4)))*fade*.6
 elif kind in ['room','projector']:v=noise(n,50,450)*fade
 elif kind=='standoff':v=.6*chirp(45,92)*fade+.25*noise(n,700,4000)*fade*q+.1*np.sin(2*np.pi*110*t)*fade
 else:raise ValueError(kind)
 # Tiny edge ramps prevent clicks that are not part of the intended transient.
 ramp=min(n//2,round(.002*SR));v[:ramp]*=np.linspace(0,1,ramp);v[-ramp:]*=np.linspace(1,0,ramp)
 return (v/(max(1,np.max(np.abs(v))))).astype(np.float32)
def build():
 events=plan();mix=np.zeros((SR*DURATION,2),dtype=np.float32)
 for e in events:
  v=synth(e['kind'],e['duration'])*e['amplitude'];start=round(e['at']*SR);v=v[:len(mix)-start];pan=e['pan'];angle=(pan+1)*math.pi/4
  mix[start:start+len(v),0]+=v*math.cos(angle);mix[start:start+len(v),1]+=v*math.sin(angle)
 peak=float(np.max(np.abs(mix)));mix*=min(1,.88/max(peak,1e-8));assert np.isfinite(mix).all() and np.max(np.abs(mix))<1
 raw=R/'effects-raw.wav'
 with wave.open(str(raw),'wb') as f:f.setnchannels(2);f.setsampwidth(2);f.setframerate(SR);f.writeframes((mix*32767).astype('<i2').tobytes())
 del mix
 master=R/'effects-master.wav'
 subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-i',str(raw),'-af','loudnorm=I=-18:TP=-2:LRA=10,aresample=48000','-c:a','pcm_s24le',str(master)],check=True)
 (R/'cue-sheet.json').write_text(json.dumps({'sample_rate':SR,'duration':DURATION,'channels':2,'source':'Original deterministic procedural synthesis; no external samples, narration or music','events':events},indent=2))
 (R/'cue-sheet.md').write_text('# ReRoute sound-effects cues\n\nOriginal procedural sound design; no speech or music. Master48kHz stereo; loudness target−18LUFS, true peak−2dBTP.\n\n'+ '\n'.join(f"- {e['at']:.2f}s · {e['kind']} · {e['duration']:.2f}s" for e in events)+'\n')
 print(json.dumps({'master':str(master),'cues':len(events),'raw_peak':peak,'sha256':hashlib.sha256(master.read_bytes()).hexdigest()}),flush=True)
if __name__=='__main__':build()
