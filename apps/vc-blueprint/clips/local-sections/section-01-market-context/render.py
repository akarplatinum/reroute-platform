"""Local ReRoute section01. Original vector scenes; no network or generative calls."""
from pathlib import Path
import importlib.util,math,json,subprocess,io,wave,time,argparse,hashlib
from html import escape
import cairosvg
from PIL import Image
import numpy as np
R=Path(__file__).parent
spec=importlib.util.spec_from_file_location('listing_rig',R.parent.parent/'isolated-performance-v6/render_listing.py')
rig=importlib.util.module_from_spec(spec);spec.loader.exec_module(rig)
W,H,FPS,DURATION=1280,720,24,34
BG='#1b202c';CREAM='#f2e7ce';SAGE='#94b99a';CORAL='#dc8970';GOLD='#e1ac49';INK='#263142';RED='#e46054'
SCENES=[(0,3,'clouds'),(3,8,'store-exterior'),(8,14,'store-interior'),(14,30,'brand-boardroom'),(30,34,'reseller-window')]
CAPTIONS=[(0,3,'Marketplace autopilots for legacy brands.'),(3,8,'Your favorite retail brands know their stores.'),(8,11,'They know their products. Their shelves. Their customers.'),(11,14,'Online marketplaces bring a different set of workflows.'),(14,17,'Marketplaces were a different operating world.'),(17,21,'In Q2 2026, e-commerce was about 17% of U.S. retail sales.'),(21,25,'Marketplaces were only part of that online channel.'),(25,30,'Imagine its early days: small, unfamiliar, and easy to outsource.'),(30,34,'But demand grew—and resellers built businesses around it.')]

def ease(x):x=max(0,min(1,x));return x*x*(3-2*x)
def txt(x,y,s,size=22,color=CREAM,weight=400,anchor='start'):
 return f'<text x="{x}" y="{y}" fill="{color}" font-family="DejaVu Sans" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(s)}</text>'
def rect(x,y,w,h,c,r=0,stroke='none',sw=1):return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}" stroke="{stroke}" stroke-width="{sw}"/>'
def path(d,c='none',stroke='none',width=2):return f'<path d="{d}" fill="{c}" stroke="{stroke}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'
def ellipse(x,y,rx,ry,c,opacity=1):return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{c}" opacity="{opacity}"/>'
def bottle(x,y,scale=1):return rig.bottle(x,y,scale)
def human(x,y,s=1,t=0,skin=CORAL,shirt='#617888',facing=1,arm=0,walk=False):
 swing=math.sin(t*7)*13 if walk else math.sin(t*2)*1.4
 bob=abs(math.sin(t*7))*3 if walk else math.sin(t*1.6)*.6
 z=f'<g transform="translate({x} {y-bob}) scale({s*facing} {s})">'
 z+=path(f'M-13 -39 l{-swing*.35} 39 m26 -39 l{swing*.35} 39',stroke='#c1bda8',width=8)
 z+=path('M-26 -83 Q0 -103 26 -83 L32 -38 L-29 -38Z',shirt)
 z+=path(f'M-20 -79 Q-40 -59 -23 -47 M22 -78 Q{40+arm} {-65-arm} {42+arm} {-44-arm}',stroke=skin,width=9)
 z+=ellipse(0,-124,23,28,skin)+path('M-23 -127 Q-28 -163 3 -155 Q30 -152 24 -123 L17 -137 Q-5 -131 -23 -127Z','#303241')
 blink=abs((t%3.1)-1.9)<.06
 if blink:z+=path('M-5 -124 h6 M10 -124 h6',stroke=INK,width=2)
 else:z+=ellipse(-2,-123,2,2.5,INK)+ellipse(13,-123,2,2.5,INK)
 z+=path('M0 -112 q7 4 12 -1',stroke='#7b5147',width=1.5)
 return z+'</g>'
def cloud(x,y,s=1,opacity=1):
 return f'<g transform="translate({x} {y}) scale({s})" opacity="{opacity}">'+ellipse(0,0,92,24,'#344653')+ellipse(-39,-12,44,31,'#344653')+ellipse(24,-18,57,38,'#344653')+'</g>'
def stars():
 return ''.join(ellipse((i*127+43)%1280,25+(i*67)%300,1.2,1.2,'#d5d1bd',.25+(i%3)*.13) for i in range(24))
def world():
 s=rect(0,0,1280,720,BG)+stars()
 s+=path('M0 492 Q170 424 304 474 T654 471 T1000 459 T1280 475 V720 H0Z','#263d47')
 s+=path('M0 531 Q205 470 376 532 T760 524 T1280 514 V720 H0Z','#36534f')
 return s

def clouds(t):
 s=world()
 for i in range(5):s+=cloud(50+i*302+t*(5+i),182+(i%3)*135,1.5 if i%2 else 1,.7)
 q=ease(t/.75);zoom=1+.025*t
 s+=f'<g transform="translate(640 315) scale({zoom})" opacity="{q}">'
 s+=ellipse(0,62,185,12,'#101823',.24)+txt(-15,8,'ReRoute',83,CREAM,700,'middle')+ellipse(171,-1,8,8,RED)
 s+=txt(0,58,'THE MARKETPLACE STORY',15,'#a8bdb5',700,'middle')+'</g>'
 # Cloud layers pass in front without changing character styling.
 s+=cloud(-80+t*35,470,2,.65)+cloud(1180-t*22,400,1.65,.6)
 return s

def exterior(t):
 s=world();u=t-3;pan=10*ease(u/5)
 s+=f'<g transform="translate({-pan} 0)">'
 for x,h,c in [(10,145,'#2a3947'),(105,220,'#2e414c'),(1100,185,'#2a3947'),(1200,250,'#2e414c')]:
  s+=rect(x,520-h,100,h,c,3)
  for yy in range(520-h+22,500,29):s+=rect(x+15,yy,13,12,'#5e756e',2)+rect(x+49,yy,13,12,'#5e756e',2)
 s+=rect(205,244,875,323,'#c4b69a',7)+rect(191,231,904,28,'#827f70',4)
 s+=rect(248,277,788,80,'#344e4b',7)+txt(640,332,'THE NEIGHBORHOOD STORE',31,CREAM,700,'middle')
 s+=rect(250,389,300,149,'#273d43',3)+rect(729,389,307,149,'#273d43',3)
 for x in [272,754]:
  s+=path(f'M{x} 412 h234 M{x} 471 h234',stroke='#8b9b86',width=3)
  for j in range(6):s+=bottle(x+20+j*39,466,.25)+rect(x+j*39+6,490,25,31,['#d39c59','#a8b99d','#bb7d6a'][j%3],2)
 s+=rect(578,378,126,189,'#314951',5,'#8c988b',3)+rect(589,391,104,155,'#657d79',3)
 s+=path('M642 394 v148',stroke='#b2b4a1',width=3)+ellipse(656,480,3,3,GOLD)
 s+=path('M236 365 h817',stroke=CREAM,width=7)
 for i in range(16):s+=rect(244+i*50,365,25,16,CORAL)
 s+=rect(0,567,1320,25,'#808678')+rect(0,592,1320,82,'#485b5b')
 s+=path('M0 627 h1320',stroke='#9aab91',width=2)
 s+=human(391+u*28,592,.64,t,shirt='#8c6e6a',walk=True)+human(889-u*19,590,.6,t+.8,skin='#bf9677',shirt='#a99d74',facing=-1,walk=True)
 s+='</g>'
 s+=cloud(1140-u*8,167,1.05,.55)
 return s

def interior(t):
 u=t-8;s=rect(0,0,1280,720,'#263b43')+rect(0,532,1280,188,'#596c64')
 s+=rect(69,64,1142,74,'#344e4b',7)+txt(640,113,'FAMILIAR PRODUCTS. EVERYDAY ROUTINES.',25,CREAM,700,'middle')
 for unit,x in enumerate([78,383,688]):
  s+=rect(x,177,262,334,'#203039',5)
  for row,y in enumerate([250,342,434]):
   for j in range(6):
    xx=x+25+j*42
    s+=bottle(xx,y,.31) if row!=1 else rect(xx-11,y-41,27,41,['#bfa875','#b77d6b','#8bac94'][(j+unit)%3],3)
   s+=rect(x+10,y+2,242,10,'#9b9d85',2)
   for j in range(3):s+=rect(x+30+j*77,y+13,37,14,'#d2c7a9',2)
  s+=rect(x+10,514,242,12,'#b8b29b',2)
 # shopper reaches toward shelf, then walks a short distance.
 reach=math.sin(min(1,u/3)*math.pi)*17
 s+=human(575+ease((u-3)/3)*48,591,.95,t,shirt='#9a6a60',arm=reach)
 s+=path('M690 493 h92 l-14 64 h-69Z',stroke='#b7c3ae',width=5)+path('M695 516 h80 M704 495 v52 M730 495 v52 M756 495 v52',stroke='#8daca0',width=2)
 s+=ellipse(709,571,8,8,INK)+ellipse(762,571,8,8,INK)
 # checkout person and scanner; the scanned product moves visibly across counter.
 s+=human(1090,510,.8,t+.4,shirt='#688b7f')+rect(956,490,259,101,'#9a987f',7)+rect(950,479,272,20,'#d5ccb0',5)
 s+=rect(1042,409,77,56,'#182a32',5,'#76958c',3)+rect(1077,465,8,17,'#76958c')
 s+=txt(1081,442,'SCAN',13,SAGE,700,'middle')
 px=980+ease((u-1)/2)*151;s+=bottle(px,478,.4)
 if 1.7<u<2.2:s+=path('M1134 444 l-22 29',stroke=RED,width=3)+ellipse(1135,444,5,5,RED,.9)
 s+=rect(69,610,1142,8,'#344c4b',3)
 return s

def projector(t):
 u=t-14
 if t<17:
  s=txt(418,141,'ONLINE MARKETPLACES',23,'#68766e',700,'middle')
  for i,label in enumerate(['Amazon','Walmart','eBay']):
   q=ease((u-i*.48)/.5);s+=f'<g opacity="{q}" transform="translate(0 {(1-q)*13})">'+rect(133,167+i*68,567,50,['#d5c29b','#b6c6b0','#c9bac8'][i],7)+txt(418,201+i*68,label,27,INK,600,'middle')+'</g>'
  return s
 if t<25:
  q=ease((t-17)/1.2);radius=73;circ=2*math.pi*radius;fraction=.171*q
  s=txt(418,136,'U.S. RETAIL SALES · Q2 2026',22,'#68766e',700,'middle')
  s+=f'<circle cx="235" cy="253" r="{radius}" fill="none" stroke="#b7c5ad" stroke-width="26"/><circle cx="235" cy="253" r="{radius}" fill="none" stroke="{CORAL}" stroke-width="26" stroke-dasharray="{circ*fraction:.3f} {circ:.3f}" transform="rotate(-90 235 253)"/>'
  s+=txt(235,251,'100%',27,INK,700,'middle')+txt(235,274,'retail',15,'#68766e',400,'middle')
  s+=txt(364,208,f'{17.1*q:.1f}%',48,'#a6574d',700)+txt(366,236,'E-COMMERCE',17,INK,700)
  s+=rect(363,260,330,57,'#ded5ba',7)+txt(378,284,'MARKETPLACES',17,INK,700)+txt(378,305,'A subset of e-commerce',15,'#68766e')
  s+=txt(418,361,'Seasonally adjusted · reported estimate',14,'#68766e',400,'middle')
  s+=txt(418,385,'Source: U.S. Census Bureau · Aug 18, 2026 release',12,'#68766e',400,'middle')
  return s
 s=txt(418,139,'SMALL CHANNEL. NEW WORKFLOWS.',23,'#68766e',700,'middle')
 for i,label in enumerate(['Listings','Pricing','Inventory','Fulfillment']):
  q=ease((t-25-i*.3)/.5);x=130+(i%2)*290;y=178+(i//2)*78
  s+=f'<g opacity="{q}" transform="translate({(1-q)*12} 0)">'+rect(x,y,267,58,['#d5c29b','#b6c6b0','#c9bac8','#e0c3ab'][i],7)+txt(x+133,y+37,label,22,INK,600,'middle')+'</g>'
 s+=txt(418,367,'Brands could outsource the operating work.',18,'#68766e',500,'middle')
 return s

def boardroom(t):
 u=t-14;s=rect(0,0,1280,720,'#29343f')
 s+=rect(68,79,702,343,'#e9e0c9',9)+rect(83,94,672,313,'#f3eddd',4)
 s+=projector(t)
 s+=path('M418 422 v40 M375 463 h85',stroke='#75837f',width=4)
 # window links scene to the incoming reseller, rather than a disconnected title card.
 s+=rect(841,95,358,314,'#101c2a',12,'#788d89',7)+stars()+path('M1019 99 v305 M846 249 h348',stroke='#788d89',width=4)
 for x,yy,shirt in [(304,574,'#8e706a'),(605,573,'#6f8c81'),(961,568,'#a89c77')]:
  s+=human(x,yy,1.12,t+(x/200),shirt=shirt)
  question_y=yy-222+math.sin(t*2+x)*3
  s+=txt(x+42,question_y,'?',36,GOLD,700,'middle')
 s+=ellipse(630,615,490,32,'#101a23',.4)+path('M228 487 L1025 487 L1165 594 L105 594Z','#9b9b82')+path('M105 594 h1060 v22 H105Z','#657669')
 s+=path('M238 616 v38 M1039 616 v38',stroke='#455652',width=14)
 # papers, projector and an overwhelmed operator's checklist.
 s+=path('M480 509 l112 -2 17 30 -124 1Z','#ded6c0')+path('M495 518 h73 M500 526 h54',stroke='#8d9683',width=2)
 s+=rect(680,522,70,31,'#3d5357',6)+ellipse(745,537,7,7,GOLD)+path('M747 534 L730 410 L692 410Z','#d8d0a4')
 s+=txt(70,48,'A DIFFERENT OPERATING SYSTEM',16,'#a9bbb2',700)
 return s

def window(t):
 # A deliberate camera push moves the boardroom's window into focus.
 u=t-30;q=ease(u/4);base=boardroom(29.9+u*.02)
 x=1024;y=420
 s=base
 s+=f'<g opacity="{ease(u/.6)}">'+ellipse(x,370,95,15,'#101a23',.7)+rig.bird(0,u+.1,x,y,.89,1,-.5,.5)+'</g>'
 if .6<u<1.7:
  for i in range(3):
   qq=(u-.6)/1.1;s+=f'<path d="M{1133+i*10+qq*12} {281-i*8} q10 13 1 27" fill="none" stroke="{GOLD}" stroke-width="2" opacity="{(1-qq)*.6}"/>'
 s+=rect(854,428,339,53,'#344e4b',7)+txt(1023,463,'MARKETPLACE RESELLER',16,CREAM,700,'middle')
 zoom=1+q*.14
 return f'<g transform="translate(640 360) scale({zoom}) translate(-640 -360)">{s}</g>'

FUNCS=[clouds,exterior,interior,boardroom,window]
def body(t):
 i=next((i for i,(a,b,_) in enumerate(SCENES) if a<=t<b),len(SCENES)-1)
 s=FUNCS[i](t)
 # Short section-boundary dissolves keep one continuous world; all motion stays live.
 if i>0 and t-SCENES[i][0]<.32:
  q=ease((t-SCENES[i][0])/.32)
  s=f'<g opacity="{1-q}">{FUNCS[i-1](SCENES[i][0]-.001)}</g><g opacity="{q}">{s}</g>'
 return s

def frame_svg(t):
 t=max(0,min(DURATION-.0001,t));s=body(t)
 # Captions have a stable reserved lane, outside the characters' faces.
 s+=rect(0,666,1280,54,'#121b26')
 caption=next((c for a,b,c in CAPTIONS if a<=t<b),CAPTIONS[-1][2]);s+=txt(640,700,caption,20,CREAM,400,'middle')
 return f'<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="720" viewBox="0 0 1280 720"><defs><clipPath id="screen"><rect width="1280" height="720"/></clipPath></defs><g clip-path="url(#screen)">{s}</g></svg>'

def sound():
 rate=24000;n=rate*DURATION;a=np.zeros((n,2),np.float32);rng=np.random.default_rng(1611)
 def tone(at,dur,freq,amp=.025):
  start=int(at*rate);tt=np.arange(int(dur*rate))/rate;v=np.sin(2*np.pi*freq*tt)*np.sin(np.pi*np.arange(len(tt))/len(tt))**2*amp
  end=min(n,start+len(v));a[start:end]+=v[:end-start,None]
 # Quiet store hum and checkout sounds; not fabricated human dialogue.
 tt=np.arange(n)/rate;a[:,0]=.0015*np.sin(2*np.pi*110*tt);a[:,1]=.0015*np.sin(2*np.pi*110*tt+.1)
 for at in [10.1,10.28]:tone(at,.10,1350,.045)
 for at in [3.1,8.1,14.1,30.1]:
  start=int(at*rate);length=int(.27*rate);v=rng.normal(0,.009,length)*np.sin(np.pi*np.arange(length)/length)**2;a[start:start+length]+=v[:,None]
 for at in [30.62,30.88]:tone(at,.055,680,.035)
 # Soft original two-note sting, no sourced music.
 tone(31.2,.7,330,.012);tone(31.45,.8,440,.009)
 p=R/'section-01-effects.wav'
 with wave.open(str(p),'wb') as f:f.setnchannels(2);f.setsampwidth(2);f.setframerate(rate);f.writeframes((np.clip(a,-1,1)*32767).astype('<i2').tobytes())
 return p

def render():
 start=time.monotonic();audio=sound();temp=R/'section-01-picture.mp4'
 cmd=['ffmpeg','-v','error','-nostdin','-y','-f','image2pipe','-vcodec','png','-framerate',str(FPS),'-i','pipe:0','-an','-c:v','libx264','-preset','veryfast','-crf','20','-threads','1','-pix_fmt','yuv420p','-movflags','+faststart',str(temp)]
 with (R/'encode.log').open('w') as log:
  proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=log)
  try:
   for k in range(14*FPS,FPS*DURATION):
    image=cairosvg.svg2png(bytestring=frame_svg(k/FPS).encode(),output_width=W,output_height=H)
    proc.stdin.write(image)
    if k%96==0:print(json.dumps({'frame':k,'frames_total':FPS*DURATION,'elapsed_seconds':round(time.monotonic()-start,1)}),flush=True)
   proc.stdin.close();code=proc.wait(timeout=60)
   if code:raise RuntimeError('Encoder failed; see encode.log')
  except BaseException:
   proc.kill();proc.wait();raise
 target=R/'section-01-local.mp4'
 original=R.parent/'section-01/section-01-local.mp4'
 filters='[0:v]trim=duration=14,setpts=PTS-STARTPTS,crop=1280:716:0:0,pad=1280:720:0:0:color=0x121b26[a];[1:v]setpts=PTS-STARTPTS[b];[a][b]concat=n=2:v=1:a=0[v]'
 subprocess.run(['ffmpeg','-v','error','-nostdin','-y','-threads','1','-i',str(original),'-threads','1','-i',str(temp),'-i',str(audio),'-filter_complex_threads','1','-filter_complex',filters,'-r','24','-map','[v]','-map','2:a:0','-c:v','libx264','-preset','veryfast','-crf','18','-threads','1','-c:a','aac','-b:a','128k','-t',str(DURATION),'-movflags','+faststart',str(target)],check=True)
 temp.unlink()
 manifest={'section':'01','title':'Retail brands meet marketplaces','duration_seconds':DURATION,'fps':FPS,'size':[W,H],'scenes':[{'start':a,'end':b,'name':n} for a,b,n in SCENES],'captions':[{'start':a,'end':b,'text':c} for a,b,c in CAPTIONS],'status':'local market-context revision; creative acceptance pending','revision':'v2','reused_intro_seconds':14,'reused_intro_sha256':hashlib.sha256(original.read_bytes()).hexdigest(),'marketplace_8_percent_status':'not verified; omitted from chart and narration','ecommerce_share':{'value':17.1,'period':'Q2 2026','geography':'US','adjustment':'seasonally adjusted','release_date':'2026-08-18','source':'https://www.census.gov/retail/ecommerce.html'},'audio':'locally synthesized ambience/effects, no final narration','higgsfield_calls':0,'higgsfield_credits_spent':0,'network_calls':0,'render_seconds':round(time.monotonic()-start,2),'video_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'rig_source':str(R.parent.parent/'isolated-performance-v6/render_listing.py')}
 (R/'manifest.json').write_text(json.dumps(manifest,indent=2));print(json.dumps({'complete':str(target),'render_seconds':manifest['render_seconds']}),flush=True)

if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--stills',action='store_true');a=ap.parse_args()
 if a.stills:
  for t in [1.5,5.5,10.5,15.5,21.5,27.5,32.5]:
   svg=frame_svg(t);(R/f'scene-{t:04.1f}.svg').write_text(svg);cairosvg.svg2png(bytestring=svg.encode(),write_to=str(R/f'scene-{t:04.1f}.png'))
 else:render()
