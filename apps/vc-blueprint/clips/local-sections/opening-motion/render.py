"""Redrawn opening: articulated people, layered retail and a connected boardroom."""
from pathlib import Path
from functools import lru_cache
import importlib.util,sys,math,subprocess,time,json,hashlib
from PIL import Image,ImageDraw
R=Path(__file__).parent;B=R.parent
sp=importlib.util.spec_from_file_location('art',B/'ending-art/render.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
sp=importlib.util.spec_from_file_location('original',B/'section-01-market-context/render.py');o=importlib.util.module_from_spec(sp);sp.loader.exec_module(o)
sys.path.insert(0,str(B/'listing-performance'));import render as listing
W,H,FPS,DURATION=1920,1080,24,34
NAVY='#172432';CREAM='#f3ecda';SAGE='#90ad96';CORAL='#d5806b';GOLD='#dfb66d'
E=a.ease;txt=a.text;r=a.rect;p=a.path;el=a.ellipse

def human_art(kind,pose,phase,look,blink):
 skin=['#d6a187','#b77d64','#e0b598'][kind%3];hair=['#3a3540','#272f3e','#695048'][kind%3];shirt=['#a66c62','#6f9a8b','#c1a367'][kind%3]
 q=phase/12*math.tau;walk=pose=='walk';step=math.sin(q)*19 if walk else 0
 reach=phase/11 if pose in ['reach','scan'] else 0
 s='<defs><linearGradient id="shirt" x1="0" y1="0" x2="1" y2="1"><stop stop-color="'+shirt+'"/><stop offset="1" stop-color="'+['#805151','#4e716e','#8f7d55'][kind%3]+'"/></linearGradient></defs>'
 s+=p(f'M-16 -73 L{-18+step*.45} -36 L{-19+step} -4 M15 -73 L{17-step*.45} -36 L{18-step} -4',stroke='#314858',sw=13)
 for x in [-19+step,18-step]:s+=p(f'M{x-7} -5 h16 l8 6 h-26Z','#202e3f')
 s+=p('M-27 -143 Q-3 -156 23 -143 L33 -72 Q1 -59 -32 -72Z','url(#shirt)')+p('M-26 -130 L-21 -79',stroke='#cb9b84',sw=1.5)
 s+=r(-8,-158,17,23,skin,5)+p('M-10 -145 l11 12 l12 -12',stroke='#d8d2bc',sw=2)
 # Arms have separate elbows and hand targets; hands complete an actual action.
 if pose=='think':
  right=f'M19 -136 Q{47+math.sin(q)*2} -120 28 -169';hx,hy=28,-169
 elif pose in ['reach','scan']:
  hx=45+34*reach;hy=-73-44*reach;right=f'M19 -135 Q{48+19*reach} {-106-12*reach} {hx} {hy}'
 elif walk:
  hx,hy=27-step*.7,-82;right=f'M20 -136 Q{35-step*.3} -107 {hx} {hy}'
 else:hx,hy=34,-80;right='M20 -136 Q40 -108 34 -80'
 s+=p('M-24 -135 Q-46 -103 -34 -80',stroke=skin,sw=10)+el(-34,-79,6,6,skin)
 s+=p(right,stroke=skin,sw=10)+el(hx,hy,6,6,skin)
 s+=p('M-23 -141 L-30 -119 M20 -141 L28 -122',stroke=shirt,sw=14)
 # Smaller adult-proportioned head, visible neck, ear and a directional gaze.
 tilt=look*3+(math.sin(q)*1.2 if pose=='think' else 0)
 s+=f'<g transform="rotate({tilt} 0 -150)">'
 s+=el(-3,-181,22,27,skin)+el(20,-177,5,8,skin)
 s+=p('M-26 -179 Q-31 -213 -3 -213 Q24 -215 23 -185 L16 -194 Q-7 -190 -18 -198 L-20 -178Z',hair)
 s+=p('M-15 -208 Q3 -218 16 -203',stroke='#7a665b',sw=2)
 if blink:s+=p('M-6 -180 h5 M9 -180 h5',stroke='#243746',sw=1.7)
 else:
  for x in [-4,11]:s+=el(x+look*2,-180,1.8,2.5,'#243746')
 s+=p('M8 -177 l3 5 h-5',stroke='#a97160',sw=1.2)
 s+=p('M-2 -164 q7 3 13 -1' if pose!='think' else 'M-2 -164 q7 -3 13 0',stroke='#895449',sw=1.4)
 if pose=='think':s+=p('M-9 -188 l8 -2 M8 -190 l9 3',stroke=hair,sw=1.5)
 s+='</g>';return s
@lru_cache(maxsize=48)
def person(kind,pose,phase,look,blink,face):
 art=f'<g transform="scale({face} 1)">'+human_art(kind,pose,phase,look,blink)+'</g>'
 return a.raster(art,'-85 -235 185 250',(278,375))
def draw_person(im,t,x,y,scale=1,kind=0,pose='idle',reach=0,look=0,face=1):
 phase=round(E(reach)*11) if pose in ['reach','scan'] else int(t*12)%12 if pose=='walk' else int(t*5)%12
 blink=abs((t+kind*.51)%3.6-1.8)<.065
 image=person(kind,pose,phase,look,blink,face)
 if scale!=1:image=image.resize((round(image.width*scale),round(image.height*scale)),Image.Resampling.LANCZOS)
 a.paste(im,image,x-127.5*scale,y-352.5*scale)
@lru_cache(maxsize=3)
def product(size=1):
 return a.raster(o.bottle(0,0,1),'-35 -145 70 155',(round(91*size),round(202*size)))
def bottle(im,x,y,scale=.45):
 im2=product(1)
 im2=im2.resize((round(im2.width*scale),round(im2.height*scale)),Image.Resampling.LANCZOS)
 a.paste(im,im2,x-im2.width/2,y-im2.height)
@lru_cache(maxsize=1)
def sky():
 s='<defs><linearGradient id="sky"><stop stop-color="#172534"/><stop offset="1" stop-color="#344851"/></linearGradient></defs>'+r(0,0,W,H,'url(#sky)')
 for j in range(45):s+=el((j*179+61)%1920,(j*59)%430,1.4,1.4,'#c2c9b3',.3)
 for j in range(11):
  x=j*202-80;y=310+[75,0,105,45][j%4];s+=r(x,y,150,520-y,'#293f4c',5)
  for yy in range(y+20,500,33):
   for xx in range(x+18,x+130,32):s+=r(xx,yy,9,14,'#617b79' if (xx+yy)%3 else '#a7a585',1)
 return a.raster(s).convert('RGB')
@lru_cache(maxsize=1)
def facade():
 s=el(970,879,740,40,'#0c1b2a',.55)
 s+=r(330,284,1260,522,'#5b7878',6)+p('M330 284 L394 238 H1623 L1590 284Z','#b4b7a2')+p('M1590 284 L1623 238 V764 L1590 806Z','#3b5a68')
 s+=r(350,303,1220,487,'#dbd8c0',4)
 for yy in range(320,790,33):s+=p(f'M353 {yy} H1566',stroke='#c3c6b1',sw=1)
 s+=r(401,337,1118,100,'#314f58',5)
 # Editable typography is composited above, rather than generated into scenery.
 s+=r(402,467,458,280,'#203a47',3)+r(1080,467,439,280,'#203a47',3)
 for x in [414,1092]:
  s+=r(x,479,423,253,'#6e9b99',2)
  s+=p(f'M{x+8} 484 h110 l-110 190Z','#adc8b4')
  for yy in [559,650,732]:s+=p(f'M{x} {yy} h423',stroke='#284e5a',sw=8)
  for xx in [x+139,x+278]:s+=p(f'M{xx} 478 v255',stroke='#284e5a',sw=7)
 for unit,x in enumerate([444,1124]):
  for row,y in enumerate([550,641,723]):
   for j in range(9):
    xx=x+j*43
    s+=o.bottle(xx,y,.38) if row%2==0 else r(xx-13,y-48,26,47,['#b4bb8d','#c38b72','#d6bc82'][(j+unit)%3],3)
 s+=r(884,454,174,334,'#2c4956',4)+r(897,468,148,298,'#7ba3a1',3)
 s+=p('M908 474 h55 l-55 202Z','#a9c6b4')
 s+=r(868,450,205,12,'#f3ead0',3)
 s+=p('M388 441 H1534 L1550 472 H371Z','#d27f68')
 for j in range(24):s+=p(f'M{390+j*48} 441 h23 l-17 31 h-24Z','#eee5ca')
 s+=p('M325 808 H1595 l34 22 H299Z','#b8bca9')+r(299,830,1330,18,'#6f8b84')
 for x in [330,1571]:
  s+=p(f'M{x-27} 729 h53 l-8 78 h-38Z','#a16658')
  for xx,yy,rx,ry in [(x-10,708,23,34),(x+11,694,25,42),(x,663,21,34)]:s+=el(xx,yy,rx,ry,'#608e78')
 return a.raster(s)
def clouds(t):
 im=sky().copy();d=ImageDraw.Draw(im)
 for j in range(4):
  x=-160+j*680+t*(14+j*8);y=221+(j%2)*170
  layer=a.raster(o.cloud(0,0,1.8,.5),'-300 -120 600 200',(600,200));a.paste(im,layer,x,y)
 txt(im,(960,360),'ReRoute',124,CREAM,True,'mt');d.ellipse((1245,401,1263,419),fill='#f16a5b')
 txt(im,(960,527),'MARKETPLACE AUTOPILOTS FOR LEGACY BRANDS',24,'#b6c5b7',True,'mt')
 # Foreground cloud movement opens the view toward the physical store.
 layer=a.raster(o.cloud(0,0,2.2,.65),'-350 -140 700 250',(700,250));a.paste(im,layer,-300+t*65,679)
 return im

def exterior(t):
 v=t-3;im=sky().copy();d=ImageDraw.Draw(im)
 a.paste(im,facade(),0,0)
 txt(im,(960,366),'THE NEIGHBORHOOD MARKET',47,CREAM,True,'mt')
 # The second shopper crosses at a different depth and pace.
 draw_person(im,t,540+v*74,848,.65,0,'walk',look=1)
 draw_person(im,t,1370-v*29,853,.6,2,'walk',look=-1,face=-1)
 door=E((v-2.8)/.65);d.rectangle((963,466,969+round(63*door),783),fill='#b5c6a6')
 d.line((968,467,968,778),fill='#344f5c',width=3)
 # Near kerb supplies parallax without moving the building like a title card.
 shift=round(v*7);d.polygon([(-60-shift,900),(1980-shift,900),(1920,994),(0,994)],fill='#415d62')
 d.line((0,921,1920,921),fill='#8ca197',width=3)
 return im

@lru_cache(maxsize=1)
def aisle():
 s=r(0,0,1920,1080,'#2a424b')+p('M0 755 H1920 V1080 H0Z','#789184')
 for x in range(-400,2300,240):s+=p(f'M960 566 L{x} 994',stroke='#8ea191',sw=1.2)
 for yy in [811,880,965]:s+=p(f'M0 {yy} H1920',stroke='#667f76',sw=1)
 s+=r(100,89,1720,95,'#365e60',10)
 for unit,x in enumerate([104,448,792]):
  s+=r(x,240,302,520,'#1d3441',8)
  for row,y in enumerate([376,520,664]):
   s+=r(x+15,y+3,272,14,'#b8b79d',2)
   for j in range(7):
    xx=x+37+j*38
    s+=o.bottle(xx,y,.48) if row!=1 else r(xx-13,y-63,27,61,['#d7bd83','#b77c65','#87aa91'][(j+unit)%3],4)
   for j in range(3):s+=r(x+27+j*86,y+26,53,18,'#e4d8b6',3)
  s+=p(f'M{x+15} 750 h272',stroke='#546e70',sw=8)
 # Checkout is in front of shelving, with a visible conveyor and bagging area.
 s+=r(1242,660,572,230,'#6c8277',10)+r(1225,644,607,28,'#d4cbb0',6)
 s+=r(1285,620,322,29,'#243d48',5)+r(1627,616,177,32,'#c3b798',4)
 s+=r(1568,492,127,82,'#1c3441',8,stroke='#8caaa1',sw=3)+r(1626,575,13,67,'#59777a')
 s+=p('M1723 578 h66 l10 66 h-85Z','#b79b75')+p('M1738 579 q15 -37 34 0',stroke='#e5cfaa',sw=4)
 return a.raster(s).convert('RGB')
def interior(t):
 v=t-8;im=aisle().copy();d=ImageDraw.Draw(im)
 txt(im,(960,117),'FAMILIAR PRODUCTS. EVERYDAY ROUTINES.',36,CREAM,True,'mt')
 reach=E(v/.6)*(1-E((v-1.6)/.8))
 x=687+E((v-2.4)/2)*125
 draw_person(im,t,x,913,1.06,0,'reach',reach=reach,look=1)
 if v>.65:
  hx=x+(45+34*reach)*1.5*1.06;hy=913+(-73-44*reach)*1.5*1.06
  # Remove the selected shelf unit, then move that product into the hand.
  d.rectangle((813,596,846,664),fill='#1d3441')
  pick=E((v-.65)/.6);bottle(im,829+(hx-829)*pick,669+(hy+54-669)*pick,.37)
 # Cashier's independent elbow and forearm follow the scan, then settle.
 scan=E((v-1.2)/.55)*(1-E((v-2.4)/.8))
 draw_person(im,t,1515,810,1.0,1,'scan',reach=scan,look=-1)
 # Counter front occludes the body naturally; the hand and product remain visible.
 u=a.raster(r(1242,691,572,199,'#71877b',7)+r(1242,691,572,12,'#90a08b'))
 a.paste(im,u,0,0)
 px=1360+E((v-1.25)/.85)*225 if v<2.1 else 1585+E((v-2.1)/.85)*160
 if v<3.0:bottle(im,px,657,.4)
 if 1.96<v<2.33:
  d.line((1632,570,1583,613),fill='#f17b64',width=3);d.ellipse((1625,565,1637,577),fill='#f9b786')
 txt(im,(1630,514),'SCAN' if v<2.4 else 'THANK YOU',17,'#bad8bc',True,'mt')
 if v>2.45:
  receipt=E((v-2.45)/.5);u=a.raster(r(1653,588-55*receipt,39,60*receipt,'#f2ead3',2)+p(f'M1660 {548+40*(1-receipt)} h24 m-24 9 h19 m-19 9 h23',stroke='#899b8d',sw=1));a.paste(im,u,0,0)
 return im

@lru_cache(maxsize=1)
def room():
 s=r(0,0,W,H,'#233543')
 s+=r(89,91,1061,553,'#758e89',11)+r(103,105,1033,525,'#ede5d0',5)
 s+=r(1286,122,532,476,'#758c88',10)+r(1299,135,506,449,'#142534',4)
 for j in range(6):
  x=1310+j*84;y=376+(j%3)*24;s+=r(x,y,67,198,'#273f4e',3)
  for yy in range(y+18,555,30):s+=r(x+13,yy,8,12,'#5c7a77',1)+r(x+39,yy,8,12,'#5c7a77',1)
 return a.raster(s).convert('RGB')
@lru_cache(maxsize=4)
def screen(t):
 return a.raster(o.projector(t),'100 100 640 320',(960,480))
@lru_cache(maxsize=1)
def table():
 s=el(957,960,834,28,'#152634',.5)+p('M357 784 H1525 L1700 912 H189Z','#a5ab93')+p('M189 912 H1700 V938 H189Z','#64847e')
 s+=p('M345 939 v49 M1532 939 v49',stroke='#3e5f63',sw=16)
 s+=p('M696 818 l156 -1 29 47 l-167 2Z','#efe5c9')+p('M717 832 h98 M725 844 h79',stroke='#8d9a86',sw=2)
 s+=r(1000,838,105,50,'#3c5d63',7)+el(1097,863,9,10,'#d5bf7f')+r(503,819,25,35,'#c6ad7e',4)+p('M527 825 q22 6 0 20',stroke='#c6ad7e',sw=4)
 s+=p('M1258 816 l104 -1 l30 47 h-120Z','#52717a')+p('M1263 811 v-60 h91 v60Z','#334d5e')+r(1272,760,73,40,'#64877f',3)
 return a.raster(s)
def boardroom(t):
 im=room().copy();d=ImageDraw.Draw(im)
 if t<30:
  pt=round(t*12)/12 if t<18.25 or t>=25 else 20.0
  a.paste(im,screen(pt),126,121)
 else:
  txt(im,(619,169),'MARKETPLACE COMMERCE GREW',31,'#60786f',True,'mt')
  txt(im,(619,260),'~$300B',107,'#a65f52',True,'mt')
  txt(im,(619,401),'Estimated annual Amazon U.S. third-party GMV',25,'#354d59',True,'mt')
  txt(im,(619,452),'Includes brand-operated sellers and resellers.',23,'#60786f',False,'mt')
  txt(im,(619,533),'Source: Marketplace Pulse · Feb 12, 2026 · estimate',18,'#60786f',False,'mt')
 if t>=30:
  q=E((t-30)/.45);bird=listing.actor(0,1,False,-1,0)
  a.paste(im,bird,1456,228+25*(1-q),q)
 # Mullions sit in front of the outside visitor.
 d.line((1549,135,1549,582),fill='#7c9690',width=5);d.line((1299,364,1805,364),fill='#7c9690',width=5)
 for j,(x,kind) in enumerate([(506,0),(925,1),(1433,2)]):
  pose='think' if j==0 else 'idle'
  draw_person(im,t+j*.4,x,988,1.03,kind,pose,look=1 if t>30.4 else -1,face=1)
  if j==0 and 14.7<t<17.0:
   txt(im,(x+68,625+math.sin(t*2+j)*3),'?',35,GOLD,True,'mt')
 a.paste(im,table(),0,0)
 txt(im,(95,40),'A DIFFERENT OPERATING WORLD',23,'#b3c7ba',True)
 if 30.5<t<31.3:
  q=(t-30.5)/.8
  for j in range(3):d.arc((1755+j*11,292-j*7,1780+j*11,331+j*7),-65,65,fill=GOLD,width=2)
 return im

def scene(t):return clouds(t) if t<3 else exterior(t) if t<8 else interior(t) if t<14 else boardroom(t)
def frame(t):
 im=scene(t)
 for at in [3,8,14]:
  if at<=t<at+.28:im=Image.blend(scene(at-.001),im,E((t-at)/.28))
 d=ImageDraw.Draw(im);d.rectangle((0,994,W,H),fill='#101925')
 caption=next(c for lo,hi,c in o.CAPTIONS if lo<=t<hi)
 txt(im,(960,1024),caption,27,CREAM,False,'mt');return im

def render(start,duration,name):
 begin=time.monotonic();tmp=R/(name+'-picture.mp4');out=R/(name+'.mp4')
 with (R/(name+'-encode.log')).open('w') as log:
  process=subprocess.Popen(['ffmpeg','-v','error','-nostdin','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1920x1080','-framerate','24','-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','17','-threads','1','-pix_fmt','yuv420p',str(tmp)],stdin=subprocess.PIPE,stderr=log)
  try:
   for k in range(duration*24):
    process.stdin.write(frame(start+k/24).tobytes())
    if k%96==0:print(json.dumps(dict(part=name,frame=k,total=duration*24,elapsed=round(time.monotonic()-begin,1))),flush=True)
   process.stdin.close();assert process.wait()==0
  except BaseException:process.kill();process.wait();raise
 subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-i',str(tmp),'-ss',str(start),'-i',str(B/'polished-1080/sound-design/effects-master.wav'),'-map','0:v','-map','1:a','-c:v','copy','-c:a','aac','-b:a','192k','-t',str(duration),'-movflags','+faststart',str(out)],check=True);tmp.unlink()
 (R/(name+'-manifest.json')).write_text(json.dumps(dict(seconds=duration,fps=24,dimensions=[W,H],sha256=hashlib.sha256(out.read_bytes()).hexdigest(),render_seconds=round(time.monotonic()-begin,1),provider_calls=0,voiceover=False),indent=2));print(name,'complete',flush=True)
if __name__=='__main__':
 if '--stills' in sys.argv:
  for t in [1.5,5,9,10.15,12,15.5,18.5,26,32]:frame(t).save(R/f'frame-{t:04.1f}.png')
 else:
  start=int(sys.argv[1]);duration=int(sys.argv[2]);render(start,duration,'retail-opening' if start==0 else 'boardroom-opening')
