"""Connected fictional transaction and desktop agent choreography. Offline animation only."""
import math,json,textwrap
from pathlib import Path
from functools import lru_cache
from PIL import ImageDraw
import next_three as m
r,tx,pa=m.r,m.tx,m.pa
a=m.a
EVIDENCE=json.loads((Path(__file__).parent/'retail-network-evidence.json').read_text())
@lru_cache(maxsize=12)
def raster_cached(s):return m.raster(s)
def money(t):
 price=35 if t<4 else 33 if t<8 else 30
 return dict(price=price,wholesale=20,channel_costs=10,seller_payout=price-10,reseller_margin=price-30)
def typed(s,t,start,duration):return s[:round(len(s)*a.ease((t-start)/duration))]
def desktop_state(t):
 tab='Overview' if t<2.5 else 'Notes' if t<5 else 'Tasks' if t<8 else 'Overview' if t<10 else 'Documents' if t<16 else 'Records'
 return dict(tab=tab,document='Not prepared' if t<11 else 'Prepared' if t<14 else 'Sent (demo)',record='Unchanged' if t<17 else 'Updated (demo)',planned_units=0 if t<17 else 180)
@lru_cache(maxsize=8)
def desktop_plate(tab):
 s=m.base('FROM A REQUEST TO VISIBLE WORK')+r(36,86,1208,554,'#202f3a',13)+r(36,86,154,554,'#293e44',13)
 s+=tx(58,126,'ReRoute',22,a.CREAM,700)
 for j,label in enumerate(['Workspace','Listings','Inventory','Shipments','Activity']):s+=tx(58,190+j*46,label,15,'#b4c9bb')
 s+=tx(212,122,'Everyday Essential / SKU-001',21,a.CREAM,700)+tx(1220,122,'SIMULATED DEMO',14,a.CORAL,700,'end')
 s+=r(211,148,389,464,'#2a4149',10)+tx(232,179,'CONVERSATION',15,'#b4c9bb',700)
 s+=r(624,148,597,43,'#344e54',9)
 for j,label in enumerate(['Overview','Notes','Tasks','Documents','Records']):
  x=633+j*116
  if tab==label:s+=r(x,153,111,33,'#a65d50',6)
  s+=tx(x+55,175,label,14,a.CREAM,700,'middle')
 s+=r(624,207,597,272,'#e9e2cf',10)+r(624,495,597,117,'#304b4b',10)+tx(647,522,'ACTIVITY LOG',14,'#b4c9bb',700)
 s+=r(231,210,349,98,'#3b5756',8)+tx(248,234,'BRAND OPERATOR',12,'#d0d9c5',700)
 s+=r(231,329,349,228,'#203640',8)+tx(248,355,'REROUTE AGENT',12,a.CORAL,700)
 s+=r(231,574,349,24,'#1b3038',5)+tx(247,591,'Ask ReRoute…',12,'#91aaa1')
 return m.raster(s)
def lines(im,xy,s,width=37,size=17,color=a.CREAM):
 wrapped=textwrap.wrap(s,width=width)
 for j,line in enumerate(wrapped):m.text(im,(xy[0],xy[1]+j*(size+7)),line,size,color)
 return (xy[0]+m.font(size).getlength(wrapped[-1]) if wrapped else xy[0],xy[1]+max(0,len(wrapped)-1)*(size+7))
def cursor(im,t,x,y,click=False):
 d=ImageDraw.Draw(im);d.polygon([(x,y),(x+3,y+22),(x+9,y+15),(x+17,y+16)],fill='#f6eed9',outline='#172630')
 if click:d.ellipse((x-11,y-11,x+11,y+11),outline=a.CORAL,width=2)
def dashboard_frame(section,t,robot):
 u=t+(10 if section==8 else 0);state=desktop_state(u);tab=state['tab'];im=desktop_plate(tab).copy();d=ImageDraw.Draw(im)
 request='Review SKU-001. Note the restock plan and prepare 180 units.' if u<10 else 'Send the shipment brief to Brand Ops, then update the record.'
 msg=typed(request,u,0,.9) if u<10 else typed(request,u,10,.9)
 end=lines(im,(248,249),msg,34,16)
 if ((0<u<1.1) or (10<u<11.1)) and int(u*5)%2:d.line((end[0]+2,end[1],end[0]+2,end[1]+17),fill=a.CREAM,width=2)
 reply='Demand is 240 units. 90 available, 30 inbound. With 60 safety stock, recommend 180. I will save notes and create tasks.' if u<10 else 'Shipment brief prepared. Sending it to Brand Ops in this demo, then updating SKU-001 and logging the change.'
 end=lines(im,(248,377),typed(reply,u,1 if u<10 else 11,1.3),32,16)
 if ((1<u<2.6) or (11<u<12.6)) and int(u*5)%2:d.line((end[0]+2,end[1],end[0]+2,end[1]+17),fill=a.CORAL,width=2)
 robot(im,u,539,552,.30)
 x,y=647,235
 if tab=='Overview':
  m.text(im,(x,y),'THE BRAND OPERATES ITS OWN OFFER',17,a.INK,True)
  for j,(label,value) in enumerate([('Demand / 4 weeks','240'),('On hand / inbound','90 / 30'),('Suggested replenishment','180 units')]):
   m.text(im,(x,y+43+j*38),label,17,'#5b7166');m.text(im,(1188,y+43+j*38),value,19,a.INK,True,'ra')
  m.text(im,(x,439),'Estimated direct share: 36 / 120 = 30% (sample)',15,a.INK)
 elif tab=='Notes':
  m.text(im,(x,y),'RESTOCK NOTE / SKU-001',19,a.INK,True)
  note=typed('Forecast 240 units; 90 in stock; 30 inbound. Target safety stock: 60. Prepare 180 units for review.',u,2.6,1.9)
  end=lines(im,(x,279),note,50,18,a.INK)
  if u<4.5 and int(u*5)%2:d.line((end[0]+2,end[1],end[0]+2,end[1]+19),fill='#5b7166',width=2)
  m.text(im,(1188,441),'Saving…' if u<4.5 else 'Saved to brand workspace',14,'#4e745b',True,'ra')
 elif tab=='Tasks':
  m.text(im,(x,y),'TASKS CREATED FROM THE CONVERSATION',17,a.INK,True)
  for j,label in enumerate(['Review 180-unit replenishment','Prepare inbound shipment brief','Prepare sample labels']):
   if u<5+j*.35:continue
   yy=278+j*48;d.rounded_rectangle((647,yy,1197,yy+39),5,fill='#d3dbc2');m.text(im,(662,yy+9),label,16,a.INK);m.text(im,(1180,yy+10),'Draft',14,'#456557',True,'ra')
  m.text(im,(x,441),'Owner: Brand Ops · SKU-001 · linked to note',14,'#5b7166')
 elif tab=='Documents':
  m.text(im,(x,y),'SHIPMENT-BRIEF.pdf',22,a.INK,True);m.text(im,(x,277),'SKU-001 · 180 units · draft shipment',18,a.INK)
  m.text(im,(x,316),'Attached: restock note + sample label',17,'#5b7166')
  d.rounded_rectangle((1072,240,1196,333),4,fill='#f8f2e7',outline='#a6af99');m.text(im,(1134,258),'SAMPLE LABEL',11,a.INK,True,'mm');m.text(im,(1134,285),'SKU-001',15,a.INK,True,'mm');m.text(im,(1134,309),'NOT FOR SHIPPING',10,'#a6574d',True,'mm')
  d.rounded_rectangle((647,351,1197,390),6,fill='#d0d9c1');m.text(im,(663,361),'To: Brand Ops / demo inbox',17,a.INK)
  d.rounded_rectangle((961,411,1197,453),7,fill='#a65d50' if u<14 else '#476d57');m.text(im,(1079,432),'SEND DOCUMENT' if u<14 else 'SENT · DEMO',16,a.CREAM,True,'mm')
 else:
  m.text(im,(x,y),'INVENTORY RECORD / SKU-001',20,a.INK,True)
  for j,(label,value) in enumerate([('Planned units',str(state['planned_units'])),('Document',state['document']),('Record',state['record'])]):
   yy=284+j*47;m.text(im,(x,yy),label,17,'#5b7166');m.text(im,(1188,yy),value,18,a.INK,True,'ra')
  m.text(im,(x,441),'Shipment: prepared for review · not dispatched',14,'#5b7166')
 event='Reviewing inventory' if u<2.5 else 'Writing restock note…' if u<4.5 else 'Restock note saved' if u<5 else 'Three tasks created · Brand Ops' if u<10 else 'Shipment brief prepared' if u<14 else 'Document sent to demo inbox' if u<17 else 'Record updated · 0 → 180 planned units'
 m.text(im,(647,543),event,16,a.CREAM,True);m.text(im,(647,576),'Every action stays linked to SKU-001 and this conversation.',13,'#b4c9bb')
 # The cursor travels to the active tab and presses Send before the record updates.
 tabs=['Overview','Notes','Tasks','Documents','Records'];cx=688+tabs.index(tab)*116;cy=171
 if 13.2<u<14.4:cx,cy=1080,430
 events=[(2.5,(688,171),(804,171)),(5,(804,171),(920,171)),(8,(920,171),(688,171)),(10,(688,171),(1036,171)),(13.2,(1036,171),(1080,430)),(14.4,(1080,430),(1036,171)),(16,(1036,171),(1152,171))]
 for at,old,new in events:
  if at<=u<at+.34:
   q=a.ease((u-at)/.34);cx=old[0]+(new[0]-old[0])*q;cy=old[1]+(new[1]-old[1])*q
 cursor(im,u,cx+math.sin(u*3)*2,cy,13.7<u<14.2 or int(u*10)%17==0)
 return im

def economics_frame(t):
 if 12<=t<18:return None
 vals=money(t);s=m.base('SAME PRODUCT. WHO CONTROLS THE SALE?')
 s+=r(50,86,1180,61,'#344f50',9)+tx(76,123,'EVERYDAY ESSENTIAL / SKU-001',24,a.CREAM,700)+tx(1205,123,'ILLUSTRATIVE ECONOMICS',14,'#c3d2bd',700,'end')
 s+=r(60,169,310,431,'#eee5d1',10)+tx(84,207,'THE BRAND',22,a.INK,700)+tx(84,244,'Wholesale already received',16,'#5d7467')+tx(214,312,'$20',55,a.INK,700,'middle')+tx(214,352,'per unit, upstream',18,'#5d7467',400,'middle')
 s+=tx(84,414,'The brand is paid for stock.',17,a.INK)+tx(84,449,'The reseller runs the offer.',17,a.INK)+tx(84,483,'The payout follows the seller.',16,'#a65b4d',700)
 if t<12:
  s+=tx(802,190,'CUSTOMER → MARKETPLACE → SELECTED RESELLER',17,a.CREAM,700,'middle')
  s+=tx(802,228,'Quail Supply is the seller in this transaction.',16,'#b6c7b8',400,'middle')
  labels=[('Customer pays',vals['price'],a.SAGE),('Channel costs',10,a.CORAL),('Seller payout',vals['seller_payout'],a.GOLD)]
  for j,(label,val,col) in enumerate(labels):
   x=438+j*254;top=535-val*7
   if j==1:top=535-vals['price']*7
   height=val*7
   s+=r(x,top,156,height,col,5)+tx(x+78,top-15,('$' if j!=1 else '−$')+str(val),29,a.CREAM,700,'middle')+tx(x+78,574,label,17,a.CREAM,400,'middle')
  s+=tx(802,615,f"Seller margin: ${vals['seller_payout']} payout − $20 stock = ${vals['reseller_margin']} before overhead/taxes",16,'#b6c7b8',400,'middle')
 else:
  s+=r(416,173,779,425,'#2c434b',10)+tx(806,217,'RETAIL PRICE PRESSURE',23,a.CREAM,700,'middle')
  s+=tx(607,280,'LOCAL STORE',18,a.CREAM,700,'middle')+tx(1000,280,'ONLINE OFFER',18,a.CREAM,700,'middle')
  s+=tx(607,381,'$35',69,a.CREAM,700,'middle')+tx(1000,381,'$30',69,a.CORAL,700,'middle')
  s+=tx(806,461,'The same brand is on both products.',20,a.CREAM,400,'middle')+tx(806,502,'Another seller controls the online offer.',20,a.CREAM,400,'middle')+tx(806,554,'ReRoute: give the brand its own operating layer.',19,a.GOLD,700,'middle')
 im=raster_cached(s).copy();q=(t%2)/2;m.coin(im,414+775*q,156)
 return im

def retail_frame(t,robot):
 if t>=7:return None
 s=m.base('FIRST THE RESELLER. THEN FULFILLMENT MIDDLEMEN.')+tx(1220,94,'STRATEGIC VISION',13,a.CORAL,700,'end')
 if t<3:
  for x,label,sub in [(218,'BRAND','Owns the product'),(642,'RESELLER','Operates marketplace'),(1063,'FULFILLMENT','Warehouse / 3PL')]:
   s+=r(x-170,198,340,181,'#344e50',12)+tx(x,251,label,23,a.CREAM,700,'middle')+tx(x,299,sub,17,'#c3d2bd',400,'middle')
  s+=pa('M388 290 H472 M812 290 H893',stroke='#b5c6b5',width=3)+tx(640,492,'1 · Brand operates directly through ReRoute',25,a.CREAM,700,'middle')+tx(640,544,'2 · Route fulfillment through participating stores',25,a.CREAM,700,'middle')
 else:
  s+=tx(640,137,'THE EXISTING LOCATION FOOTPRINT',25,a.CREAM,700,'middle')
  s+=tx(74,209,'Retail trade, excluding nonstore retailers',22,a.CREAM,700)+tx(74,252,'955,648 employer establishments',22,'#b5c6b5')
  s+=tx(74,372,'Warehousing and storage',22,a.CREAM,700)+tx(74,415,'21,521 employer establishments',22,'#b5c6b5')
  s+=tx(1138,511,'44.4×',62,a.GOLD,700,'end')+tx(74,552,'U.S. Census · 2023 CBP · matched year and counting unit',17,'#b5c6b5')
  s+=tx(74,595,'Broad footprint proxy—not a pure 3PL count or a fulfillment-ready store census.',16,'#b5c6b5')
 im=raster_cached(s).copy();d=ImageDraw.Draw(im)
 if t<3:
  q=a.ease((t-.5)/1);d.line((502,215,780,361),fill=a.CORAL,width=round(1+6*q));robot(im,t,642,459,.42)
 else:
  q=a.ease((t-3)/1);d.rounded_rectangle((74,280,74+max(1,round(1060*q)),306),5,fill=a.SAGE);d.rounded_rectangle((74,443,74+max(1,round(1060/44.405*q)),469),5,fill=a.CORAL)
 return im

# Central-agent desktop composition requested by Sean; the earlier side-chat study is retained above.
@lru_cache(maxsize=5)
def central_desktop_plate(tab):
 s=m.base('THE BRAND ASKS. REROUTE DOES THE WORK.')+r(36,86,1208,554,'#202f3a',13)+r(36,86,154,554,'#293e44',13)
 s+=tx(58,126,'ReRoute',22,a.CREAM,700)
 for j,label in enumerate(['Workspace','Listings','Inventory','Shipments','Activity']):s+=tx(58,190+j*46,label,15,'#b4c9bb')
 s+=tx(213,122,'Everyday Essential / SKU-001',21,a.CREAM,700)+tx(1220,122,'SIMULATED DEMO',14,a.CORAL,700,'end')
 s+=r(212,149,1009,43,'#344e54',9)
 for j,label in enumerate(['Overview','Notes','Tasks','Documents','Records']):
  x=221+j*198
  if tab==label:s+=r(x,154,188,32,'#a65d50',6)
  s+=tx(x+94,176,label,16,a.CREAM,700,'middle')
 s+=r(212,211,295,401,'#e9e2cf',10)+r(932,211,289,244,'#e9e2cf',10)+r(932,474,289,138,'#304b4b',10)
 s+=m.el(717,352,146,129,'#2c454c')
 s+=tx(1076,248,'LINKED RECORD',16,a.INK,700,'middle')+tx(953,287,'SKU-001',20,a.INK,700)
 s+=tx(953,326,'Planned units',16,'#597365')+tx(953,386,'Estimated direct share',16,'#597365')+tx(953,419,'30% · sample estimate',17,a.INK,700)
 s+=tx(953,509,'ACTIVITY LOG',14,'#b4c9bb',700)
 s+=r(528,463,384,66,'#3b5756',9)+r(528,540,384,72,'#182f39',9)
 return m.raster(s)

def dashboard_frame(section,t,robot):
 u=t+(10 if section==8 else 0);state=desktop_state(u);tab=state['tab'];im=central_desktop_plate(tab).copy();d=ImageDraw.Draw(im)
 working='Reviewing inventory' if u<2.5 else 'Writing your note' if u<4.5 else 'Creating tasks' if u<8 else 'Plan ready' if u<10 else 'Preparing documents' if u<14 else 'Document sent' if u<16 else 'Updating records' if u<17.5 else 'Work recorded'
 m.text(im,(717,219),working.upper(),14,a.CORAL,True,'mm')
 robot(im,u,717,442+(math.sin(u*7)*2 if u<8 or 10<u<18 else 0),.94)
 # Keyboard below the central pigeon; lit keys make the work visible as the note types.
 d.rounded_rectangle((653,435,780,452),4,fill='#526c6b')
 for j in range(8):
  x=661+j*14;d.rectangle((x,440,x+8,446),fill=a.CORAL if int(u*9)%8==j else '#b2c5b6')
 prompt='Review SKU-001. Note the restock plan; prepare 180 units.' if u<10 else 'Send the shipment brief to Brand Ops, then update the record.'
 end=lines(im,(544,475),typed(prompt,u,0 if u<10 else 10,1),40,14)
 if ((u<1.2) or (10<u<11.2)) and int(u*5)%2:d.line((end[0]+2,end[1],end[0]+2,end[1]+15),fill=a.CREAM,width=2)
 answer='I will save the demand note and prepare the tasks.' if u<10 else 'Preparing the brief and sample label for Brand Ops.' if u<14 else 'Brief sent to the demo inbox. Updating the record.' if u<17 else 'SKU-001 updated: 180 planned units. Work logged.'
 reply_start=1.1 if u<10 else 11 if u<14 else 14 if u<17 else 17
 end=lines(im,(544,552),typed(answer,u,reply_start,1.2),40,14)
 if ((1.1<u<2.8) or (11<u<12.8)) and int(u*5)%2:d.line((end[0]+2,end[1],end[0]+2,end[1]+15),fill=a.CORAL,width=2)
 m.text(im,(1197,324),str(state['planned_units']),23,a.INK,True,'ra')
 m.text(im,(235,236),{'Overview':'INVENTORY INSIGHT','Notes':'AGENT NOTES','Tasks':'TASKS & SHIPMENTS','Documents':'DOCUMENT WORKSPACE','Records':'RECORD UPDATED'}[tab],17,a.INK,True)
 if tab=='Overview':
  for j,(label,val) in enumerate([('4-week demand','240 units'),('Available','90 units'),('Inbound','30 units'),('Safety stock','60 units'),('Recommended','180 units')]):
   yy=285+j*51;m.text(im,(235,yy),label,15,'#597365');m.text(im,(483,yy),val,16,a.INK,True,'ra')
 elif tab=='Notes':
  note=typed('SKU-001: forecast 240 units. 90 on hand; 30 inbound. Keep 60 safety stock. Replenishment: 180 units.',u,2.6,1.9);end=lines(im,(235,283),note,25,17,a.INK)
  if u<4.5 and int(u*5)%2:d.line((end[0]+2,end[1],end[0]+2,end[1]+17),fill='#597365',width=2)
  m.text(im,(235,574),'Saving…' if u<4.5 else 'Saved to the workspace',14,'#4d775a',True)
 elif tab=='Tasks':
  for j,label in enumerate(['Approve replenishment','Prepare shipment brief','Prepare sample label']):
   if u<5+j*.35:continue
   yy=281+j*85;d.rounded_rectangle((231,yy,488,yy+69),6,fill='#d1dac1');m.text(im,(243,yy+10),label,15,a.INK,True);m.text(im,(243,yy+39),'Draft · owner: Brand Ops',13,'#597365')
 elif tab=='Documents':
  m.text(im,(235,280),'SHIPMENT-BRIEF.pdf',17,a.INK,True);m.text(im,(235,317),'SKU-001 · 180 units',16,'#597365')
  d.rounded_rectangle((279,347,440,473),5,fill='#faf3e6',outline='#a5b49b');m.text(im,(360,373),'SAMPLE LABEL',13,a.INK,True,'mm');m.text(im,(360,411),'SKU-001',18,a.INK,True,'mm');m.text(im,(360,448),'NOT FOR SHIPPING',11,'#a6574d',True,'mm')
  m.text(im,(235,506),'To: Brand Ops / demo inbox',14,'#597365')
  d.rounded_rectangle((235,546,486,585),7,fill='#a65d50' if u<14 else '#4d775a');m.text(im,(360,565),'SEND DOCUMENT' if u<14 else 'SENT · DEMO',15,a.CREAM,True,'mm')
 else:
  for j,(label,val) in enumerate([('Planned units',str(state['planned_units'])),('Document',state['document']),('Record',state['record'])]):
   yy=287+j*86;m.text(im,(235,yy),label,15,'#597365');m.text(im,(235,yy+29),val,21,a.INK,True)
 event='Reading demand signals' if u<2.5 else 'Writing the restock note…' if u<4.5 else 'Note saved' if u<5 else 'Tasks created' if u<10 else 'Preparing shipment brief' if u<14 else 'Sent to demo inbox' if u<17 else 'Record: 0 → 180 planned'
 lines(im,(953,540),event,23,14);m.text(im,(953,586),'Linked to this conversation',12,'#b4c9bb')
 # The bird remains central while the cursor moves to real work surfaces around it.
 targets={'Overview':315,'Notes':513,'Tasks':711,'Documents':909,'Records':1107};cx,cy=targets[tab],171
 for at,old,new in [(2.5,315,513),(5,513,711),(8,711,315),(10,315,909),(16,909,1107)]:
  if at<=u<at+.34:q=a.ease((u-at)/.34);cx=old+(new-old)*q
 if 13.2<u<14.4:
  q=a.ease((u-13.2)/.34);cx=909+(360-909)*q;cy=171+(565-171)*q
 cursor(im,u,cx,cy,13.7<u<14.2)
 return im

# Pricing beat follows the glare: the reference MSRP stays fixed while actual offer prices decline.
_previous_economics_frame=economics_frame
@lru_cache(maxsize=1)
def price_erosion_plate():
 s=m.base('THE LISTING FILLS UP. ONLINE PRICES FALL.')
 s+=r(50,86,1180,61,'#344f50',9)+tx(76,123,'EVERYDAY ESSENTIAL / SKU-001',24,a.CREAM,700)+tx(1205,123,'ILLUSTRATIVE',14,'#c3d2bd',700,'end')
 s+=r(61,169,774,423,'#2b424b',10)+r(861,169,358,423,'#e9e2cf',10)
 for yy in [249,329,409,489]:s+=pa(f'M132 {yy} H791',stroke='#49605c',width=1)
 s+=tx(1041,211,'ONE SHARED LISTING',20,a.INK,700,'middle')+tx(1041,251,'More competing offers',18,'#597365',400,'middle')
 s+=tx(132,565,'MORE SELLERS →',16,'#b6c7b8',700)
 s+=tx(640,630,'MSRP is the fixed reference. The online offer price changes.',18,'#b6c7b8',400,'middle')
 return m.raster(s)
def economics_frame(t):
 if t>=6:return _previous_economics_frame(t if t>=12 else 10)
 im=price_erosion_plate().copy();d=ImageDraw.Draw(im)
 # Dashed MSRP baseline and a descending offer-price path are separate graphic objects.
 for x in range(132,790,26):d.line((x,249,x+14,249),fill=a.GOLD,width=2)
 m.text(im,(132,213),'MSRP REFERENCE $35',17,a.GOLD,True)
 q=a.ease(t/5);xx=132+659*q;yy=249+240*q
 d.line((132,249,xx,yy),fill=a.CORAL,width=5);d.ellipse((xx-7,yy-7,xx+7,yy+7),fill=a.CORAL)
 price=round(35-5*q);m.text(im,(min(758,xx+18),min(517,yy+19)),f'${price}',27,a.CREAM,True)
 for j in range(min(6,1+int(t))):
  i=[0,1,2,1,0,2][j];x=925+(j%3)*110;y=399+(j//3)*101;m.bird(im,i,t+j,x,y,.42,1 if j%2==0 else -1,.6)
 m.text(im,(1040,534),'Includes retailers selling online',16,a.INK,True,'mm')
 m.text(im,(1040,568),f'{min(6,1+int(t))} illustrative offers',17,'#597365',True,'mm')
 return im
