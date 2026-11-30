"""Publish a content-addressed module tree so releases cannot mix cached scripts."""
from hashlib import sha256
from pathlib import Path
import json
import re
import shutil


def publish_runtime_assets(dist):
    dist=Path(dist);assets=dist/'assets';runtime=assets/'runtime'
    sources={p.relative_to(assets).as_posix():p.read_bytes() for p in sorted(assets.rglob('*'))
             if p.is_file() and runtime not in p.parents and (p.suffix in ['.js','.css'] or p.name.endswith('.LICENSE.txt'))}
    digest=sha256(b'parsecove-runtime-v1\0')
    for name,content in sources.items():
        digest.update(name.encode()+b'\0'+sha256(content).digest())
    version=digest.hexdigest()[:20];destination=runtime/version
    for name,content in sources.items():
        target=destination/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(content)
    manifest_path=assets/'runtime-manifest.json'
    previous=json.loads(manifest_path.read_text()).get('versions',[]) if manifest_path.exists() else []
    # Retain recent module trees for pages left open across a deployment.
    versions=[v for v in previous if re.fullmatch(r'[a-f0-9]{20}',v) and v!=version and (runtime/v).is_dir()]+[version]
    versions=versions[-3:]
    for folder in runtime.iterdir():
        if folder.is_dir() and re.fullmatch(r'[a-f0-9]{20}',folder.name) and folder.name not in versions:shutil.rmtree(folder)
    manifest_path.write_text(json.dumps({'current':version,'versions':versions,'files':sorted(sources)},indent=2)+'\n')
    def replace(match):
        attribute,name=match.groups()
        return f'{attribute}="/assets/runtime/{version}/{name}"' if name in sources else match.group(0)
    for page in dist.rglob('*.html'):
        page.write_text(re.sub(r'(src|href)="/assets/([^"\s]+\.(?:js|css))"',replace,page.read_text()))
    # Fingerprinted resources can stay cached; a changed source gets a new URL.
    with (dist/'_headers').open('a') as headers:
        headers.write('/assets/runtime/*\n  Cache-Control: public, max-age=31536000, immutable\n')
    return version
