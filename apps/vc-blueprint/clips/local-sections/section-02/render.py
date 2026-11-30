"""Second local section: original vectors, no provider calls or uploaded references."""
from pathlib import Path
import importlib.util,math,subprocess,json,time,hashlib,wave
import cairosvg
import numpy as np
R=Path(__file__).parent
sp=importlib.util.spec_from_file_location('intro',R.parent/'section-01-market-context/render.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
rect,txt,path,ellipse=a.rect,a.txt,a.path,a.ellipse
FPS=24;DURATION=24
CAPTIONS=[(0,5,'Early resellers helped brands establish their marketplace presence.'),(5,10,'They created offers, managed pricing, and coordinated fulfillment.'),(10,15,'Then software made demand and price gaps easier to spot.'),(15,20,'Classes sold the playbook: “Learn how to sell online!”'),(20,24,'The work became easier to copy. More sellers chased the same demand.')]
def frame_svg(t):
 s=rect(0,0,1280,720,a.BG)+a.stars()
 if t<10:
  s+=txt(70,66,'THE HELPFUL RESELLER',24,a.CREAM,700)
  s+=a.rig.bird(0,t,250,535,1.35,1,.5,.1)+ellipse(250,545,130,13,'#101823',.5)
  s+=rect(460,103,734,452,'#eae1c8',14)+rect(460,103,734,46,'#49625f',14)+txt(486,133,'A SHARED PRODUCT PAGE',17,a.CREAM,700)
  s+=rect(491,176,195,233,'#d1d0b4',9)+a.bottle(586,369,1.25)
  s+=txt(718,200,'EVERYDAY ESSENTIAL',22,a.INK,700)+txt(718,235,'One product. A place to sell.',17,'#566c65')
  q=a.ease((t-1)/2)
  s+=f'<g opacity="{q}">'+rect(716,262,447,117,'#c0cbb0',9)+txt(737,294,'SOLD BY: THE HELPFUL QUAIL',17,a.INK,700)+txt(737,333,'$35.00',29,a.INK,700)+txt(737,360,'Illustrative offer',14,'#566c65')+'</g>'
  labels=['CREATE OFFER','SET PRICE','PLAN FULFILLMENT']
  for i,label in enumerate(labels):
   q=a.ease((t-(3+i*1.6))/.7)
   s+=f'<g opacity="{q}">'+rect(489+i*226,447,213,65,'#49625f',8)+txt(595+i*226,485,label,14,a.CREAM,700,'middle')+'</g>'
  s+=a.path(f'M350 390 Q410 {340+math.sin(t*2)*9} 448 314',stroke=a.GOLD,width=3)
 elif t<15:
  u=t-10;s+=txt(70,66,'THE SOFTWARE ADVANTAGE',24,a.CREAM,700)
  s+=a.rig.bird(0,t,228,544,1.23,1,.5,.2)
  s+=rect(425,117,758,405,'#334b51',12)+txt(460,161,'DEMAND & PRICE SIGNALS',23,a.CREAM,700)
  s+=path('M473 440 H1127 M473 440 V211',stroke='#7d9690',width=2)
  points=[(473+i*62,413-v) for i,v in enumerate([0,25,14,65,53,96,100,155,143,194,188])]
  upto=max(2,min(len(points),int(u*3)+2))
  s+=path('M'+' L'.join(f'{x} {y}' for x,y in points[:upto]),stroke=a.SAGE,width=5)
  s+=txt(481,492,'ILLUSTRATIVE SIGNALS · NOT SALES DATA',14,'#b7c5b2')
  s+=txt(640,594,'Demand research → margin estimate → replenishment',22,a.CREAM,400,'middle')
 else:
  u=t-15;s+=txt(70,66,'THE PLAYBOOK BECOMES A PRODUCT',24,a.CREAM,700)
  s+=rect(80,110,545,363,'#ece3cb',12)+rect(97,126,511,247,'#334b51',6)
  s+=a.rig.bird(2,t,350,356,.88,1,.3,.4)
  s+=rect(97,126,511,42,'#a95d51',6)+txt(352,155,'LEARN TO SELL ONLINE!',21,a.CREAM,700,'middle')
  s+=rect(186,391,332,58,a.CORAL,8)+txt(352,429,'SIGN UP FOR MY CLASS',18,a.INK,700,'middle')
  s+=a.rig.bird(1,t,882,535,1.40,-1,-.5,.8)
  s+=txt(870,568,'“Wait. I can do this too?”',23,a.CREAM,400,'middle')
  if u>3:
   q=a.ease((u-3)/.7);s+=f'<g opacity="{q}">'+rect(760,140,420,82,'#405c56',12)+txt(970,174,'TOOLS + CLASSES',21,a.CREAM,700,'middle')+txt(970,203,'Lower barriers. More sellers.',18,a.CREAM,400,'middle')+'</g>'
  if u>5:
   for i in range(3):
    q=a.ease((u-5-i*.65)/.6)
    s+=f'<g opacity="{q}">'+a.rig.bird([0,1,3][i],t+i,190+i*153,623,.47,1,.7,.3)+'</g>'
   s+=txt(672,627,'NEXT: SAME LISTING. DIFFERENT SELLERS.',16,a.GOLD,700)
 caption=next((c for b,e,c in CAPTIONS if b<=t<e),CAPTIONS[-1][2])
 s+=rect(0,666,1280,54,'#121b26')+txt(640,700,caption,19,a.CREAM,400,'middle')
 return '<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720">'+s+'</svg>'
def render():
 start=time.monotonic();temp=R/'picture.mp4'
 p=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-y','-f','image2pipe','-vcodec','png','-framerate','24','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','20','-threads','1','-pix_fmt','yuv420p',str(temp)],stdin=subprocess.PIPE)
 try:
  for k in range(576):
   p.stdin.write(cairosvg.svg2png(bytestring=frame_svg(k/24).encode()))
   if k%96==0:print(json.dumps({'frame':k,'total':576,'elapsed':round(time.monotonic()-start)}),flush=True)
  p.stdin.close()
  if p.wait()!=0:raise RuntimeError('encoding failed')
 except BaseException:p.kill();p.wait();raise
 rate=24000;tt=np.arange(rate*24)/rate;audio=np.sin(2*np.pi*110*tt)*.0015
 for at in [1,3,5,7,10,15,18,20,21,22]:
  n=int(.13*rate);ts=np.arange(n)/rate;i=int(at*rate);audio[i:i+n]+=.02*np.sin(2*np.pi*660*ts)*np.sin(np.pi*np.arange(n)/n)**2
 wav=R/'effects.wav'
 with wave.open(str(wav),'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(rate);f.writeframes((audio*32767).astype('<i2').tobytes())
 target=R/'section-02-local.mp4'
 subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-i',str(temp),'-i',str(wav),'-c:v','copy','-c:a','aac','-b:a','96k','-movflags','+faststart',str(target)],check=True);temp.unlink()
 (R/'manifest.json').write_text(json.dumps({'duration_seconds':24,'fps':24,'dimensions':[1280,720],'higgsfield_calls':0,'network_calls':0,'audio':'local effects; no recorded narration','status':'local draft; creative review pending','sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'render_seconds':round(time.monotonic()-start,2)},indent=2));print('COMPLETE',flush=True)
if __name__=='__main__':
 import sys
 if '--stills' in sys.argv:
  for t in [2.5,8.5,12.5,18.5,23.0]:cairosvg.svg2png(bytestring=frame_svg(t).encode(),write_to=str(R/f'scene-{t:04.1f}.png'))
 else:render()
