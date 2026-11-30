from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
root=Path(__file__).parent
files=['ReRoute-Astra-Creative-Review.html','ReRoute-Video-Storyboards.md','README.md','docs/ASTRA-STORYBOARD.md','docs/CREATIVE-README.md','docs/ORIGINAL-STORY-RESTORATION.md','assets/scene-manifest.json']
with ZipFile(root/'ReRoute-Original-Storyboard-Pack.zip','w',ZIP_DEFLATED) as out:
 for name in files:
  p=root/name
  if p.exists():out.write(p,name)
 for folder in ['assets/storyboard','assets/characters','assets/scenes']:
  for p in sorted((root/folder).glob('*')):
   if p.is_file():out.write(p,p.relative_to(root))
print('Portable storyboard, character and scene-sketch review pack created.')
