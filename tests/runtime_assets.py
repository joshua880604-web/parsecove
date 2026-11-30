"""Release URLs, relative module/worker resolution, and retained cached generations."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json,re,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from runtime_assets import publish_runtime_assets

with TemporaryDirectory() as directory:
    dist=Path(directory);assets=dist/'assets';assets.mkdir()
    (assets/'app.js').write_text("import {value} from './core.js'; new Worker(new URL('./worker.js',import.meta.url),{type:'module'});")
    (assets/'core.js').write_text('export const value=1;')
    (assets/'worker.js').write_text("import {value} from './core.js';")
    (assets/'style.css').write_text('body{color:#123}')
    source_html='<script type="module" src="/assets/app.js"></script><link rel="stylesheet" href="/assets/style.css">'
    def build():
        (dist/'index.html').write_text(source_html);(dist/'_headers').write_text('/embed/*\n  X-Robots-Tag: noindex, follow\n')
        return publish_runtime_assets(dist)
    first=build();assert build()==first
    first_html=(dist/'index.html').read_text();assert f'/assets/runtime/{first}/app.js' in first_html
    assert (assets/'runtime'/first/'worker.js').read_text()==(assets/'worker.js').read_text()
    for n in [2,3,4]:
        (assets/'core.js').write_text(f'export const value={n};');current=build()
        assert current!=first
    manifest=json.loads((assets/'runtime-manifest.json').read_text())
    assert manifest['current']==current and len(manifest['versions'])==3
    assert not (assets/'runtime'/first).exists()
    for version in manifest['versions']:
        assert (assets/'runtime'/version/'app.js').is_file()
        assert (assets/'runtime'/version/'core.js').is_file()
    assert '/assets/runtime/' in (dist/'_headers').read_text() and 'immutable' in (dist/'_headers').read_text()

root=Path(__file__).resolve().parents[1];assets=root/'dist/assets'
manifest=json.loads((assets/'runtime-manifest.json').read_text());current=assets/'runtime'/manifest['current'];references=0
for name in manifest['files']:
    source=assets/name;published=current/name
    assert published.read_bytes()==source.read_bytes(),name
    if source.suffix=='.js':
        for reference in re.findall(r'''(?:from\s*|import\s*\(\s*|new URL\(\s*)["'](\.[^"']+\.js)["']''',published.read_text()):
            assert (published.parent/reference).resolve().is_file(),(name,reference)
            references+=1
for page in (root/'dist').rglob('*.html'):
    text=page.read_text()
    assert not re.search(r'(?:src|href)="/assets/(?!runtime/)[^"\s]+\.(?:js|css)"',text),page
    if 'id="share-dialog"' in text:
        assert f'/assets/runtime/{manifest["current"]}/share-entry.js' in text,page
assert 'initSharing' not in (assets/'app.js').read_text()
print(f'Runtime checks passed: {len(manifest["files"])} assets, {references} module/worker paths, fresh URLs and 3-generation retention.')
