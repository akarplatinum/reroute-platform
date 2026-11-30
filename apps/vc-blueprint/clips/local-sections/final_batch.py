"""Final five ten-second local clips. Original vectors, cached sprites, no provider calls."""
from pathlib import Path
from functools import lru_cache
import importlib.util,io,math,subprocess,json,time,hashlib,wave,argparse
from PIL import Image,ImageDraw
import cairosvg,numpy as np
R=Path(__file__).parent
sp=importlib.util.spec_from_file_location('layers',R/'next_three.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
a=m.a;r,tx,pa,el=m.r,m.tx,m.pa,m.el
TITLES={6:'Give the operating power to the brand',7:'Ask ReRoute what needs attention',8:'Turn a request into accountable work',9:'Route demand through participating retail',10:'Marketplace commerce first. Retail next.'}
CAPTIONS={6:[(0,3,'Brands can choose Amazon 1P, exclusive resellers, or agencies.'),(3,7,'But what if the brand had the intelligence—and execution tools?'),(7,10,'Built by resellers. Built for the future of retail.')],7:[(0,4,'Ask the agent to review inventory, take notes, and prepare the work.'),(4,7,'Watch it type, save notes, and create linked tasks.'),(7,10,'Conversation, notes, tasks, and records stay connected.')],8:[(0,4,'“Send the shipment brief and update our records.”'),(4,7,'Watch the document send and the record update.'),(7,10,'The activity log shows what changed and who owns the work.')],9:[(0,4,'First, remove dependence on resellers through brand-operated sales.'),(4,7,'Retail has a much larger footprint than warehousing and storage.'),(7,10,'Next: replace fulfillment dependence by routing through retail stores.')],10:[(0,4,'Help brands operate directly. Build toward retail orchestration.'),(4,7,'ReRoute is raising $3 million to build that future.'),(7,10,'Learn how resellers work—and how marketplace payouts flow—below.')]}
def replenishment(demand,available,inbound):return max(0,demand+60-available-inbound)
def task_state(t):return 'Proposed' if t<4 else 'Approved' if t<7 else 'Prepared'
@lru_cache(maxsize=40)
def robot_sprite(phase,scale):
 art=a.rig.bird(0,phase/8,0,0,1,1,.5,.2)
 for old,new in [('#956c2d','#eae4d5'),('#e1ac49','#d96155'),('#b17c32','#a54d47')]:art=art.replace(old,new)
 art+=pa('M-18 -199 v-20',stroke='#9caaa5',width=4)+el(-18,-221,6,6,'#e46054')
 art+=pa('M-52 -76 Q-28 -99 -9 -74 L-23 -45Z','#d96155')+el(-29,-72,6,6,'#263142')+pa('M-9 -41 H17',stroke='#9caaa5',width=3)
 art+='<circle cx="48" cy="-91" r="7" fill="#eae4d5" stroke="#a54d47" stroke-width="3"/>'
 data='<svg xmlns="http://www.w3.org/2000/svg" viewBox="-120 -240 240 270">'+art+'</svg>'
 return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=data.encode(),output_width=round(240*scale),output_height=round(270*scale)))).convert('RGBA')
def robot(im,t,x,y,scale=1):
 p=robot_sprite(int(t*8)%16,scale);im.paste(p,(round(x-120*scale),round(y-240*scale+math.sin(t*2)*2)),p)
def pill(x,y,w,label,c='#3c5955'):return r(x,y,w,32,c,16)+tx(x+w/2,y+22,label,14,a.CREAM,700,'middle')
def base(title):return m.base(title)
def workspace(title,subtitle):
 s=base(title)+r(45,91,1190,548,'#202f3a',14)+r(45,91,163,548,'#293e44',14)
 s+=tx(72,133,'ReRoute',24,a.CREAM,700)
 for j,label in enumerate(['Overview','Listings','Forecast','Shipments','Tasks']):s+=tx(74,210+j*50,label,17,'#a9c1b6')
 s+=tx(231,128,subtitle,21,a.CREAM,700)+pill(1032,107,174,'ILLUSTRATIVE DEMO','#82564d')
 return s
@lru_cache(maxsize=12)
def plate(section,scene):
 if section==6:
  s=base('THE ADVANTAGE CAN MOVE TO THE BRAND')
  if scene==0:
   for x,title,sub in [(68,'AMAZON 1P','Retailer buys inventory'),(470,'EXCLUSIVE RESELLER','A chosen channel operator'),(872,'SPECIALIST AGENCY','Services and operations')]:
    s+=r(x,124,340,398,'#344b51',12)+tx(x+170,179,title,19,a.CREAM,700,'middle')+tx(x+170,482,sub,16,'#bdcabc',400,'middle')
  else:
   s+=r(62,132,447,310,'#314a50',12)+tx(285,179,'WHAT RESELLERS USE',23,a.CREAM,700,'middle')
   for j,label in enumerate(['Demand intelligence','Inventory decisions','Pricing and execution']):s+=r(93,212+j*69,386,51,'#47645b',7)+tx(285,245+j*69,label,20,a.CREAM,400,'middle')
   s+=r(770,132,447,310,'#e9e1ce',12)+tx(994,181,'THE BRAND',25,a.INK,700,'middle')+tx(994,414,'Operate directly with ReRoute.',19,a.INK,400,'middle')
   s+=a.human(992,370,1,0,shirt='#678b7b')+tx(640,581,'BUILT BY RESELLERS. BUILT FOR RETAIL.',25,a.CREAM,700,'middle')
 elif section==7:
  s=workspace('LET THE BRAND SEE WHAT THE RESELLER SEES','Brand workspace / inventory intelligence')
  s+=r(231,156,443,444,'#334a50',10)+tx(256,193,'YOU',14,'#a9c1b6',700)+tx(256,229,'Which SKUs need inventory?',21,a.CREAM,700)
  s+=r(252,255,401,313,'#253a43',10)+tx(278,299,'REROUTE',16,a.CORAL,700)+tx(278,338,'SKU-001 needs attention.',19,a.CREAM,700)+tx(278,376,'4-week demand: 240 units',18,a.CREAM)+tx(278,408,'Available: 90 · inbound: 30',17,a.CREAM)+tx(278,440,'Safety-stock target: 60',17,a.CREAM)
  s+=r(700,156,510,261,'#e8e2cc',10)+tx(723,193,'DEMAND FORECAST',19,a.INK,700)+pa('M733 362 H1182',stroke='#9aa78e',width=2)
  s+=r(700,437,510,163,'#334f4d',10)+tx(724,475,'ESTIMATED BRAND-DIRECT SHARE',16,'#b5c7b6',700)+tx(724,569,'36 brand orders / 120 estimated total',16,a.CREAM)
 elif section==8:
  s=workspace('A REQUEST BECOMES A WORKFLOW','Brand workspace / shipment plan')
  s+=r(231,155,408,446,'#334a50',10)+tx(255,193,'YOU',14,'#a9c1b6',700)+tx(255,232,'Prepare our shipment,',20,a.CREAM,700)+tx(255,261,'labels, and tasks.',20,a.CREAM,700)
  s+=r(254,286,361,289,'#253a43',9)+tx(277,324,'REROUTE',16,a.CORAL,700)+tx(277,361,'Shipment draft: 180 units',18,a.CREAM)+tx(277,394,'SKU-001 · inventory checked',16,a.CREAM)+tx(277,429,'Review before execution.',17,a.CREAM)+pill(279,485,263,'REVIEW PLAN','#94574c')
  s+=r(660,155,309,446,'#e9e2cf',10)+tx(680,192,'TASKS & SHIPMENTS',19,a.INK,700)
  for j,label in enumerate(['Replenishment plan','Inbound shipment draft','Label preparation']):s+=r(678,217+j*105,273,88,'#d2d7bf',8)+tx(690,248+j*105,label,16,a.INK,700)
  s+=r(991,155,219,446,'#334b51',10)+tx(1100,195,'LABEL PREVIEW',16,a.CREAM,700,'middle')
  s+=r(1009,223,183,252,'#f1eadb',5)+tx(1100,259,'SKU-001',18,a.INK,700,'middle')+tx(1100,290,'180 units',15,a.INK,400,'middle')+tx(1100,325,'Destination',14,a.INK,400,'middle')+tx(1100,349,'pending approval',13,a.INK,400,'middle')
  s+=tx(1100,395,'SAMPLE',24,'#a6574d',700,'middle')+tx(1100,424,'NOT FOR SHIPPING',12,'#a6574d',700,'middle')
  s+=tx(1100,525,'PREPARED ≠ SHIPPED',12,'#c3cdbd',700,'middle')
 elif section==9:
  s=base('MARKETPLACE COMMERCE → RETAIL ORCHESTRATION')+pill(970,81,243,'FUTURE VISION','#82564d')
  s+=r(65,127,1147,472,'#2a4149',14)
  for x in range(98,1180,90):s+=pa(f'M{x} 160 V570',stroke='#3b5558',width=1)
  for y in range(174,580,73):s+=pa(f'M92 {y} H1187',stroke='#3b5558',width=1)
  s+=r(112,189,231,95,'#e9e0c9',9)+tx(227,229,'ONLINE ORDER',22,a.INK,700,'middle')+tx(227,260,'Customer demand',16,a.INK,400,'middle')
  s+=r(475,284,275,101,'#a95c51',12)+tx(612,329,'ReRoute router',25,a.CREAM,700,'middle')+tx(612,359,'Inventory · capacity · promise',15,a.CREAM,400,'middle')
  for x,y,label,detail in [(962,179,'RETAIL STORE A','Participating · inventory available'),(962,375,'RETAIL STORE B','Capacity unavailable'),(240,460,'EXISTING FULFILLMENT','Marketplace or warehouse')]:
   s+=r(x-135,y-35,270,92,'#415f58',9)+tx(x,y,label,17,a.CREAM,700,'middle')+tx(x,y+29,detail,13,'#c3d1be',400,'middle')
  s+=tx(640,636,'A routing vision; these locations are not a live fulfillment network.',16,'#bdcabc',400,'middle')
 else:
  s=base('MARKETPLACE COMMERCE FIRST. RETAIL NEXT.')
  s+=tx(640,156,'ReRoute',76,a.CREAM,700,'middle')+tx(640,202,'Marketplace autopilots for legacy brands.',23,'#b8cbbf',400,'middle')
  s+=r(344,238,592,107,'#a95c51',12)+tx(640,308,'RAISING $3M',52,a.CREAM,700,'middle')
  for x,label in [(250,'Direct brand operations'),(640,'Repeatable automation'),(1030,'Retail orchestration pilot')]:s+=r(x-174,385,348,64,'#344e4b',9)+tx(x,425,label,18,a.CREAM,700,'middle')
  s+=r(337,494,606,73,'#e9e1cc',11)+tx(640,540,'FOLLOW THE MONEY BELOW ↓',22,a.INK,700,'middle')
  s+=tx(640,615,'Learn how resellers sell, compete, and receive marketplace payouts.',20,a.CREAM,400,'middle')
 return m.raster(s)
@lru_cache(maxsize=32)
def alternative_sprite(kind,phase,scale):
 i=0 if kind=='amazon' else 2
 art=a.rig.bird(i,phase/8,0,0,1,1,.4,.2,portrait=True)
 if kind=='amazon':
  for old,new in [('#956c2d','#7d929a'),('#e1ac49','#b8c5c4'),('#b17c32','#526c76'),('#b7854d','#879a9b')]:art=art.replace(old,new)
  art+=pa('M-39 -129 L9 -146 L44 -111 L19 -58 L-30 -76Z','#566d77')+pa('M-28 -120 L8 -130 L27 -109',stroke='#bcc7c1',width=2)
  art+=el(38,-174,13,13,'#202f3a')+el(38,-174,8,8,'#e46054')+el(38,-174,3,3,'#f2e7ce')
  art+=pa('M-24 -81 H17 M-21 -74 H10',stroke='#aabbb8',width=2)
 else:
  art+=r(-3,-185,23,21,'none',5,a.CREAM,2)+r(25,-185,23,21,'none',5,a.CREAM,2)+pa('M20 -175 H25',stroke=a.CREAM,width=2)
  art+=pa('M-40 -185 Q-27 -219 14 -208',stroke='#263142',width=5)
 data='<svg xmlns="http://www.w3.org/2000/svg" viewBox="-120 -235 240 260">'+art+'</svg>'
 return Image.open(io.BytesIO(cairosvg.svg2png(bytestring=data.encode(),output_width=round(240*scale),output_height=round(260*scale)))).convert('RGBA')
def alternative(im,kind,t,x,y,scale):
 p=alternative_sprite(kind,int(t*8)%16,scale);im.paste(p,(round(x-120*scale),round(y-235*scale)),p)

def frame(section,t):
 t=max(0,min(t,9.999))
 if section in [7,8,9]:
  from workflow_revision import dashboard_frame,retail_frame
  alt=dashboard_frame(section,t,robot) if section in [7,8] else retail_frame(t,robot)
  if alt is not None:
   caption=next(c for b,e,c in CAPTIONS[section] if b<=t<e)
   ImageDraw.Draw(alt).rectangle((0,666,1280,720),fill='#121b26');m.text(alt,(640,695),caption,17,a.CREAM,False,'mm');return alt
 scene=0 if section!=6 or t<3 else 1;im=plate(section,scene).copy();d=ImageDraw.Draw(im)
 if section==6:
  if scene==0:
   alternative(im,'amazon',t,240,440,1.16);m.bird(im,0,t,642,432,1.05,1,.3)
   alternative(im,'agency',t+.4,960,438,.48);alternative(im,'agency',t+.8,1130,438,.48);alternative(im,'agency',t,1043,431,.88)
  else:
   robot(im,t,640,495,1.05)
   q=((t-3)%2)/2;x=510+255*q;d.line((511,269,766,269),fill='#9bb5a6',width=3);m.coin(im,x,269-14*math.sin(q*math.pi))
 elif section==7:
  robot(im,t,596,565,.35)
  for j,h in enumerate([72,100,90,131,151,162]):
   q=a.ease((t-j*.25)/1.2);x=738+j*72;d.rounded_rectangle((x,round(361-h*q),x+42,361),4,fill=a.SAGE if j<3 else a.CORAL)
  if t>3:m.text(im,(278,490),'Recommend 180 units',23,a.GOLD,True)
  pct=round(30*a.ease((t-6)/1.5));m.text(im,(724,488),f'{pct}%',46,a.CREAM,True)
  d.ellipse((650,174,660,184),fill=a.CORAL if int(t*3)%2 else a.SAGE)
 elif section==8:
  robot(im,t,567,565,.34)
  state=task_state(t)
  if t>=4:
   d.rounded_rectangle((279,485,542,517),16,fill='#496b58');m.text(im,(410,501),'APPROVED · DEMO',14,a.CREAM,True,'mm')
  for j in range(3):
   m.text(im,(691,264+j*105),state if j==0 else ('Draft' if t<7 else 'Prepared'),18,'#456355',True)
   q=a.ease((t-j)/3);d.line((691,291+j*105,691+round(244*q),291+j*105),fill='#668a75',width=3)
  if 3<t<5:
   q=(t-3)/2;d.ellipse((405-q*23,517-q*23,405+q*23,517+q*23),outline=a.GOLD,width=3)
  if t>=7:m.text(im,(1100,565),'DRAFT READY',17,a.SAGE,True,'mm')
 elif section==9:
  pts=[(345,235),(475,333),(755,333),(827,181)]
  for a1,b1 in zip(pts,pts[1:]):d.line((*a1,*b1),fill='#b58970',width=3)
  q=(t%4)/4*3;idx=min(2,int(q));u=q-idx;p1,p2=pts[idx],pts[idx+1];m.coin(im,p1[0]+(p2[0]-p1[0])*u,p1[1]+(p2[1]-p1[1])*u)
  if t>4:
   d.rounded_rectangle((824,138,1102,245),10,outline=a.SAGE,width=3);m.text(im,(962,284),'ELIGIBLE STORE',17,a.SAGE,True,'mm')
  robot(im,t,615,564,.55)
 else:
  robot(im,t,1115,345,.65);d.ellipse((836,127,850,141),fill=a.CORAL if int(t*2)%2 else a.SAGE)
  x=338+round((t%3)/3*603);d.line((338,575,x,575),fill=a.CORAL,width=3)
 caption=next(c for a1,b,c in CAPTIONS[section] if a1<=t<b)
 d=ImageDraw.Draw(im);d.rectangle((0,666,1280,720),fill='#121b26');m.text(im,(640,695),caption,18,a.CREAM,False,'mm')
 return im

def render(section):
 start=time.monotonic();folder=R/f'section-{section:02d}';folder.mkdir(exist_ok=True);target=folder/f'section-{section:02d}-local.mp4';wav=folder/'effects.wav'
 rate=24000;tt=np.arange(rate*10)/rate;audio=np.sin(2*np.pi*110*tt)*.0012
 for at in [1,3,4,7]:
  nn=int(.17*rate);ts=np.arange(nn)/rate;i=int(at*rate);audio[i:i+nn]+=.018*np.sin(2*np.pi*550*ts)*np.sin(np.pi*np.arange(nn)/nn)**2
 with wave.open(str(wav),'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(rate);f.writeframes((audio*32767).astype('<i2').tobytes())
 cmd=['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1280x720','-framerate','24','-i','pipe:0','-i',str(wav),'-c:v','libx264','-preset','veryfast','-crf','18','-threads','1','-pix_fmt','yuv420p','-c:a','aac','-b:a','96k','-movflags','+faststart',str(target)]
 with (folder/'encode.log').open('w') as log:
  p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=log)
  try:
   for k in range(240):
    p.stdin.write(frame(section,k/24).tobytes())
    if k%96==0:print(json.dumps({'section':section,'frame':k,'total':240,'seconds':round(time.monotonic()-start,1)}),flush=True)
   p.stdin.close()
   if p.wait()!=0:raise RuntimeError('FFmpeg failed')
  except BaseException:p.kill();p.wait();raise
 manifest={'section':f'{section:02d}','title':TITLES[section],'duration_seconds':10,'fps':24,'dimensions':[1280,720],'render_seconds':round(time.monotonic()-start,2),'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'higgsfield_calls':0,'network_calls':0,'status':'local creative draft; review pending','capability_status':'illustrative product demo' if section in [7,8] else 'future vision' if section==9 else 'company thesis and stated raise','audio':'local effects; final voiceover pending'}
 (folder/'manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps({'complete':section,'seconds':manifest['render_seconds']}),flush=True);plate.cache_clear();robot_sprite.cache_clear();m.sprite.cache_clear()
def stills():
 for n in range(6,11):
  folder=R/f'section-{n:02d}';folder.mkdir(exist_ok=True)
  for t in [1.5,4.5,8.5]:frame(n,t).save(folder/f'scene-{t:04.1f}.png')
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--stills',action='store_true');args=ap.parse_args()
 if args.stills:stills()
 else:
  for n in range(6,11):render(n)
