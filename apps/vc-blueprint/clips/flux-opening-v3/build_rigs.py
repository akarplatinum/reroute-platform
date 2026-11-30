from pathlib import Path
import json,cairosvg
R=Path(__file__).parent;(R/'bird-assets').mkdir(exist_ok=True)
colors=[['#8d632b','#daa33e','#9d712b'],['#3f6457','#779d86','#406857'],['#8b493d','#d2745a','#944d40'],['#5b586d','#8f899e','#59546a']]
meta=[]
for i,(base,light,wing) in enumerate(colors):
 # A simplified, smooth rig derived from the generated master. Feet behind body;
 # rounded offset breast and short folded wing maintain a three-quarter pose.
 mirror=i%2;tr='translate(220 0) scale(-1 1)' if mirror else ''
 s=f'''<svg xmlns="http://www.w3.org/2000/svg" width="220" height="230" viewBox="0 0 220 230"><g transform="{tr}">
 <g stroke="#ae7439" stroke-width="3" stroke-linecap="round" fill="none"><path d="M76 206 L76 227 L85 227 M137 207 L137 227 L146 227"/></g>
 <path d="M28 128 C28 91 35 48 58 24 C77 4 112 0 138 10 C169 22 182 57 190 91 C206 117 213 158 197 183 C181 209 148 216 111 216 C65 216 25 198 18 171 C14 155 18 139 28 128Z" fill="{base}"/>
 <path d="M119 100 C141 86 175 101 191 128 C204 151 202 180 181 198 C164 212 138 216 113 213 C98 211 94 193 96 169 C97 143 101 113 119 100Z" fill="{light}"/>
 <path d="M166 101 C191 97 207 113 207 131 C207 146 194 155 181 148 C169 143 164 132 164 120" fill="{light}" stroke="{base}" stroke-width="2.5" stroke-linecap="round"/>

 <path d="M132 59 L151 59 L142 72Z" fill="#ae7439"/><path d="M142 61 L151 59 L142 72Z" fill="#8c5c2d"/>
 </g></svg>'''
 (R/f'bird-assets/bird-{i}-master.svg').write_text(s)
 cairosvg.svg2png(bytestring=s.encode(),write_to=str(R/f'bird-assets/bird-{i}-smooth-2x.png'),output_width=440,output_height=460)
 eyes=[[126,36],[146,36]];eyes=[[220-x,y] for x,y in eyes] if mirror else eyes
 meta.append({'id':i,'size':[220,230],'eyes':eyes,'palette':colors[i]})
(R/'bird-rig.json').write_text(json.dumps(meta,indent=2))
