"""Remove byte-identical generated media copies; preserve legacy paths as symlinks."""
from pathlib import Path
import hashlib,json,os
R=Path(__file__).resolve().parent;B=R.parent
groups={}
for p in B.rglob('*'):
 if p.is_file() and not p.is_symlink() and p.suffix in ['.mp4','.wav']:
  h=hashlib.sha256(p.read_bytes()).hexdigest();groups.setdefault((h,p.stat().st_size),[]).append(p)
rows=[]
for (h,size),ps in groups.items():
 if len(ps)<2:continue
 # Prefer SFX-named sources and the current single-listing native source.
 ps.sort(key=lambda p:('before-' in str(p), 'revisions' in p.parts, not p.name.endswith('-sfx.mp4'),p.name!='shared-listing.mp4',len(str(p))))
 target=ps[0]
 for p in ps[1:]:
  rel=os.path.relpath(target,p.parent);p.unlink();p.symlink_to(rel)
  rows.append(dict(removed=str(p.relative_to(B)),kept=str(target.relative_to(B)),sha256=h,bytes_freed=size,legacy_path='symlink'))
result=dict(scope=str(B),rule='Only exact SHA-256 duplicate media removed. Unique source media and baseline retained.',files_consolidated=len(rows),bytes_freed=sum(r['bytes_freed'] for r in rows),entries=rows)
(R/'cleanup-receipt.json').write_text(json.dumps(result,indent=2));print(json.dumps({k:v for k,v in result.items() if k!='entries'}))
