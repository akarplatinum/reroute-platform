from pathlib import Path
from PIL import Image,ImageDraw
import json,cairosvg
root=Path(__file__).parent
for folder in ['assets/scenes','assets/characters','assets/storyboard']:
 for file in (root/folder).glob('*.svg'):
  text=file.read_text()
  if 'xmlns=' not in text:
   text=text.replace('<svg ','<svg xmlns="http://www.w3.org/2000/svg" ',1);file.write_text(text)
  cairosvg.svg2png(bytestring=text.encode(),write_to=str(file.with_suffix('.png')),output_width=600 if folder.endswith('characters') else 960,output_height=450 if folder.endswith('characters') else 540)
manifest=json.loads((root/'assets/scene-manifest.json').read_text())
for video in ['V01','V02','V03','V04','V05','V06','V07','V08']:
 shots=[s for s in manifest['frames'] if s['video']==video];rows=(len(shots)+2)//3
 sheet=Image.new('RGB',(1440,rows*315+65),'white');draw=ImageDraw.Draw(sheet)
 draw.text((20,18),'ReRoute / '+video+' / original scene sketches / draft for founder review',fill='#222222')
 for i,shot in enumerate(shots):
  x=i%3*480;y=i//3*315+65;im=Image.open(root/shot['png']).convert('RGB').resize((480,270));sheet.paste(im,(x,y));draw.text((x+12,y+277),shot['id']+' / '+shot['title'][:58],fill='#222222')
 sheet.save(root/'assets/storyboard'/(video+'-contact-sheet.png'))
print('Rasterized all SVG sketches and eight video contact sheets.')
