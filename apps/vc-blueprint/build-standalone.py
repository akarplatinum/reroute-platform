from pathlib import Path
root = Path(__file__).parent
parts = []
for name in ['content.js', 'handoff.js', 'scenes.js', 'app.js']:
    source = (root / name).read_text()
    source = '\n'.join(line for line in source.splitlines() if not line.startswith('import '))
    parts.append(source.replace('export const ', 'const ').replace('export function ', 'function '))
script = '\n(()=>{\n' + '\n'.join(parts) + '\n})();\n'
html = (root / 'index.html').read_text()
html = html.replace('<link rel="stylesheet" href="style.css">', '<style>' + (root / 'style.css').read_text() + '</style>')
html = html.replace('<script type="module" src="app.js"></script>', '<script>' + script + '</script>')
html = html.replace('href="creative.html"', 'href="ReRoute-Astra-Creative-Review.html"')
(root / 'ReRoute-VC-Demo-Blueprint.html').write_text(html)
print('Standalone workspace generated.')
