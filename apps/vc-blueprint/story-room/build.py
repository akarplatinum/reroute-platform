from pathlib import Path
import json,re,subprocess
root=Path(__file__).resolve().parent
src=root.parent/'preproduction'
html=(src/'index.html').read_text()
html=re.sub(r'<script>.*?</script>', '<script src="/review.js"></script>',html,flags=re.S)
html=html.replace('../clips/shared-listing-10s/quality-reference.mp4','/reference-unavailable')
html=re.sub(r'<video.*?</video>', '<p class="muted">Original style reference remains in the project. These sketches are composition only.</p>', html, flags=re.S)
html=html.replace('Edits save in this browser when available.', 'Connect to the review workspace to save edits online.')
html=html.replace('</style>', 'body,header{background:#141416}a,.badge{color:#ff777d}.callout{background:#302024;border-color:#ff454e}section,.intro{border-color:#414145}input,textarea,select,button{background:#202024;border-color:#66666e;color:#fafafa}button:hover{border-color:#ff454e}button:focus-visible,a:focus-visible{outline:3px solid #ff777d}#save-online{background:#ca2836;color:white}#status{position:sticky;top:90px;background:#202024;padding:12px;z-index:1}</style>')
html=html.replace('<button id="export-top">','<button id="save-online">Save online</button><button id="export-top">')
# Make each transition separately editable while retaining the authored explanation.
story=json.loads((src/'story.json').read_text())
for beat in story['beats']:
    marker=f'<label for="{beat["id"]}-notes">'
    addition=f'<label for="{beat["id"]}-transition">Transition into the next section</label><textarea id="{beat["id"]}-transition" data-key="{beat["id"]}.transition">{__import__("html").escape(beat["handoff"])}</textarea>'
    html=html.replace(marker,addition+marker)
assets={'/':{'type':'text/html; charset=utf-8','body':html},'/review.js':{'type':'text/javascript; charset=utf-8','body':(root/'review.js').read_text()}}
for p in src.iterdir():
    if p.suffix in ('.json','.md'):
        assets['/'+p.name]={'type':'application/json' if p.suffix=='.json' else 'text/plain; charset=utf-8','body':p.read_text()}
for p in (src/'boards').glob('*.svg'):
    assets['/boards/'+p.name]={'type':'image/svg+xml','body':p.read_text()}
for p in (root.parent/'handoff').glob('CURRENT-CREATIVE-DIRECTION.md'):
    assets['/handoff/'+p.name]={'type':'text/plain; charset=utf-8','body':p.read_text()}
subprocess.run(['python3',str(root/'build_v2.py')],check=True)
assets.update(json.loads((root/'v2-assets.json').read_text()))
assets['/']['body']=assets['/']['body'].replace('<main>', '<main><p><a href="/v2/">Open the new founder storyboard / v2 →</a></p>',1)
(root/'assets.mjs').write_text('export default '+json.dumps(assets)+';\n')
print(f'Bundled {len(assets)} existing planning assets; no media generation.')
