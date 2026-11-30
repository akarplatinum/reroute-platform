from pathlib import Path
from html.parser import HTMLParser
import re,json,hashlib,datetime
R=Path(__file__).resolve().parent
class Text(HTMLParser):
 def __init__(self):super().__init__();self.parts=[]
 def handle_data(self,x):
  if x.strip():self.parts.append(x.strip())
p=R/'ECOMSA-source.html';parser=Text();parser.feed(p.read_text());s='\n'.join(parser.parts)
rows=[{'date':d,'usd_millions':int(v)} for d,v in re.findall(r'(\d{4}-\d{2}-\d{2})\n(\d+)\n',s+'\n')]
assert len(rows)==107,len(rows)
assert rows[0]=={'date':'1999-10-01','usd_millions':4467}
assert rows[-1]=={'date':'2026-04-01','usd_millions':340244}
payload={'series':'ECOMSA','title':'U.S. retail e-commerce sales','source':'U.S. Census Bureau via FRED','source_url':'https://fred.stlouisfed.org/data/ECOMSA','retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'frequency':'quarterly','units':'USD millions per quarter','seasonal_adjustment':'seasonally adjusted','inflation_adjustment':'not adjusted; nominal dollars','source_updated_at':'2026-08-18','observations':rows,'note':'Use quarterly observations consistently; latest point is not a full-year 2026 result. No invented interpolated observations.'}
(R/'ecommerce-growth.json').write_text(json.dumps(payload,indent=2))
# Standalone review artifact: actual observation points, straight connected segments.
x0,y0,ww,hh=150,755,1400,500
pts=[(x0+i/(len(rows)-1)*ww,y0-r['usd_millions']/350000*hh) for i,r in enumerate(rows)]
s='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080"><rect width="1920" height="1080" fill="#142131"/><text x="110" y="100" fill="#f5f0e2" font-family="sans-serif" font-size="49" font-weight="700">The small channel kept growing.</text><text x="110" y="155" fill="#c2d0c1" font-family="sans-serif" font-size="25">U.S. retail e-commerce sales / quarterly / USD billions</text>'
for val in [0,100,200,300]:
 y=y0-val/350*hh;s+=f'<path d="M{x0} {y}h{ww}" stroke="#42545b"/><text x="{x0-20}" y="{y+8}" text-anchor="end" fill="#c2d0c1" font-family="sans-serif" font-size="23">${val}B</text>'
s+='<polyline points="'+' '.join(f'{x:.2f},{y:.2f}' for x,y in pts)+'" fill="none" stroke="#e66760" stroke-width="7" stroke-linejoin="round"/>'
for year in [2000,2005,2010,2015,2020,2026]:
 idx=next(i for i,r in enumerate(rows) if r['date'].startswith(str(year)));x=pts[idx][0];s+=f'<text x="{x}" y="810" text-anchor="middle" fill="#c2d0c1" font-family="sans-serif" font-size="23">{year}</text>'
s+='<text x="150" y="890" fill="#f5f0e2" font-family="sans-serif" font-size="29">Q4 1999: $4.5B</text><text x="1610" y="320" fill="#f5f0e2" font-family="sans-serif" font-size="37" font-weight="700">$340.2B</text><text x="1610" y="365" fill="#c2d0c1" font-family="sans-serif" font-size="23">Q2 2026</text><text x="110" y="990" fill="#c2d0c1" font-family="sans-serif" font-size="22">Source: U.S. Census Bureau / FRED ECOMSA · seasonally adjusted · nominal dollars</text></svg>'
(R/'ecommerce-growth-preview.svg').write_text(s)
print('Validated',len(rows),'quarterly observations; Q4 1999 through Q2 2026.')
