from pathlib import Path
root=Path(__file__).parent
modules=['creative-storyboard.js','character-primitives.js','original-art.js','landscape-data.js','review-state.js','money-model.js','money-view.js','product-demo.js','original.js']
parts=[]
for name in modules:
    source=(root/name).read_text()
    source='\n'.join(line for line in source.splitlines() if not line.startswith('import '))
    source=source.replace('export const ','const ').replace('export function ','function ')
    parts.append(source)
script='\n(()=>{\n'+'\n'.join(parts)+'\n})();\n'
script=script.replace('</script','<\\/script')
html=(root/'creative.html').read_text()
html=html.replace('<link rel="stylesheet" href="original.css">','<style>'+(root/'original.css').read_text()+'</style>')
html=html.replace('<script type="module" src="original.js"></script>','<script>'+script+'</script>')
html=html.replace('href="creative.html"','href="ReRoute-Astra-Creative-Review.html"').replace('href="index.html"','href="ReRoute-VC-Demo-Blueprint.html"')
(root/'ReRoute-Astra-Creative-Review.html').write_text(html)
print('Restored original-story review generated as standalone HTML.')
