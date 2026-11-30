"""Render committed public PNG covers; production builds need only Python's stdlib."""
from pathlib import Path
import hashlib
import json
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT/'dist/assets/share'
rows = json.loads((ASSETS/'cards-manifest.json').read_text())
record_path = ASSETS/'cards-rendered.json'
old = {r['key']:r for r in json.loads(record_path.read_text())} if record_path.exists() else {}
records = []; rendered = 0
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/chromium', headless=True, args=['--no-sandbox'])
    page = browser.new_page(viewport={'width':1200,'height':630}, device_scale_factor=1)
    page.on('request',lambda r: (_ for _ in ()).throw(AssertionError('Cover rendering must not request external assets: '+r.url)))
    for row in rows:
        destination = ASSETS/row['png']; destination.parent.mkdir(parents=True,exist_ok=True)
        saved = old.get(row['key'],{})
        svg = (ASSETS/row['source']).read_text()
        page.set_content('<!doctype html><html><head><style>html,body{margin:0;width:1200px;height:630px;overflow:hidden}svg{display:block}</style></head><body>'+svg+'</body></html>')
        page.evaluate('document.fonts.ready')
        clipped = page.locator('svg text').evaluate_all('(els)=>els.filter(el=>{const b=el.getBBox();return b.x<0||b.y<0||b.x+b.width>1200||b.y+b.height>630}).map(el=>el.textContent)')
        assert not clipped,(row['key'],clipped)
        if not (saved.get('source_sha256')==row['source_sha256'] and destination.exists() and saved.get('png_sha256')==hashlib.sha256(destination.read_bytes()).hexdigest()):
            page.screenshot(path=str(destination), animations='disabled'); rendered += 1
        records.append({'key':row['key'],'source_sha256':row['source_sha256'], 'png_sha256':hashlib.sha256(destination.read_bytes()).hexdigest(), 'width':1200,'height':630})
    browser.close()
record_path.write_text(json.dumps(records,indent=2)+'\n')
print(json.dumps({'public_covers':len(records),'rendered':rendered,'size':{'width':1200,'height':630}}))
