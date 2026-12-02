"""Download actual examples and run their unmodified HTML against mocked embed origins."""
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit,unquote
from html.parser import HTMLParser
import json,mimetypes
from playwright.sync_api import sync_playwright,expect
from serve_embed import ROOT,Site,SLUGS,ADS

OUT=Path('/workspace/work/parsecove-embed-export-qa');OUT.mkdir(exist_ok=True)
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass
class Example(HTMLParser):
    def __init__(self):super().__init__();self.frames=[];self.links=[];self.scripts=[];self.metas=[]
    def handle_starttag(self,tag,attrs):
        target={'iframe':self.frames,'a':self.links,'script':self.scripts,'meta':self.metas}.get(tag)
        if target is not None:target.append(dict(attrs))

servers=[ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist'))),ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(OUT)))]
for server in servers:Thread(target=server.serve_forever,daemon=True).start()
site,publisher=[f'http://127.0.0.1:{s.server_port}' for s in servers]
policy={};active=False
for line in (ROOT/'dist/_headers').read_text().splitlines():
    if not line.strip():continue
    if not line[0].isspace():active=line.strip()=='/embed/*'
    elif active:
        key,value=line.strip().split(':',1);policy[key]=value.strip()
errors=[];unexpected=[];uploads=[];mocked=[];downloads=0;layouts=[]
def guard(route):
    request=route.request;url=request.url
    if url==ADS:
        route.fulfill(status=200,content_type='application/javascript',body='/* Mock advertising. */');return
    if url.startswith((site+'/',publisher+'/','blob:','data:','about:')):route.continue_();return
    parsed=urlsplit(url)
    if parsed.scheme=='https' and parsed.netloc=='parsecove.com' and not parsed.query:
        root=(ROOT/'dist').resolve();file=(root/unquote(parsed.path).lstrip('/')).resolve()
        if file.is_dir():file=file/'index.html'
        if file.is_relative_to(root) and file.is_file():
            mocked.append(url)
            route.fulfill(status=200,body=file.read_bytes(),content_type=mimetypes.guess_type(file.name)[0] or 'application/octet-stream',headers=policy if parsed.path.startswith('/embed/') else {})
            return
    unexpected.append(url);route.abort()
try:
 with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':1440,'height':1100},permissions=['clipboard-read','clipboard-write'],accept_downloads=True)
    ctx.route('**/*',guard)
    ctx.add_init_script('''window.exampleBlobs=[];window.exampleRevoked=[];const originalCreate=URL.createObjectURL.bind(URL),originalRevoke=URL.revokeObjectURL.bind(URL);URL.createObjectURL=b=>{const u=originalCreate(b);exampleBlobs.push(u);return u};URL.revokeObjectURL=u=>{exampleRevoked.push(u);originalRevoke(u)};''')
    ctx.on('page',lambda pg:pg.on('pageerror',lambda e:errors.append(str(e))))
    ctx.on('request',lambda r:uploads.append(r.url) if r.method not in ['GET','HEAD'] else None)
    page=ctx.new_page();consumer=ctx.new_page()
    for slug in SLUGS:
        page.goto(site+'/'+slug+'/?input=PRIVATE_EXPORT#PRIVATE_EXPORT');expect(page.locator('.share-trigger')).to_be_enabled()
        source='#timestamp-input' if slug=='unix-timestamp-converter' else '#clamp-start' if slug=='css-clamp-generator' else '#rgba-input' if slug=='hex-to-rgba' else '#px-input'
        page.locator(source).fill('#abcdef' if slug=='hex-to-rgba' else '739.123' if slug=='css-clamp-generator' else '739123')
        page.locator('[data-open-embed]').click()
        for theme in ['light','dark','auto']:
            page.locator('#embed-theme').select_option(theme)
            for credit in [True,False]:
                page.locator('#embed-credit').set_checked(credit)
                page.locator('#embed-width').select_option('360' if credit else 'responsive')
                page.locator('#embed-height').select_option('800' if theme=='dark' else '680')
                snippet=page.locator('#embed-code').input_value()
                with page.expect_download() as pending:page.locator('#embed-download').click()
                download=pending.value
                assert download.suggested_filename==f'parsecove-{slug}-embed.html'
                expect(page.locator('#share-status')).to_have_text('Download requested: '+download.suggested_filename)
                data=Path(download.path()).read_bytes();text=data.decode('utf-8');doc=Example();doc.feed(text)
                assert data==text.encode('utf-8') and snippet in text
                assert all(token not in text for token in ['PRIVATE_EXPORT','739123','739.123','#abcdef'])
                assert len(doc.frames)==1 and len(doc.links)==int(credit) and not doc.scripts
                assert {'name':'robots','content':'noindex,follow'} in doc.metas
                assert doc.frames[0]['src']==f'https://parsecove.com/embed/{slug}/#theme={theme}'
                assert doc.frames[0]['height']==('800' if theme=='dark' else '680')
                if credit:assert doc.links[0]['rel']=='nofollow noopener'
                filename=f'{slug}-{theme}-{int(credit)}.html';(OUT/filename).write_bytes(data);downloads+=1
                # The downloaded host file is unchanged. HTTPS resources are fulfilled from
                # local build bytes; no request reaches the production domain or Google.
                consumer.goto(publisher+'/'+filename);frame=consumer.frame_locator('iframe')
                expect(frame.locator('#embed-input')).to_be_enabled()
                expect(frame.locator('html')).to_have_attribute('data-embed-theme',theme)
                assert frame.locator('#embed-output').input_value()
                assert consumer.evaluate('''()=>{try{document.querySelector('iframe').contentWindow.document;return false}catch(e){return e.name==='SecurityError'}}''')
                expect(page.locator('#embed-preview-slot iframe')).to_have_count(0)
        page.wait_for_function('exampleBlobs.length===6&&exampleBlobs.every(u=>exampleRevoked.includes(u))')
        assert page.locator(source).input_value() in ['#abcdef','739.123','739123']
        page.locator('#share-close').click()
    # Pending clipboard feedback cannot overwrite a newer download status.
    page.goto(site+'/px-to-rem/');page.locator('[data-open-embed]').click()
    page.evaluate('''()=>{navigator.clipboard.writeText=()=>new Promise(resolve=>window.finishExampleCopy=resolve)}''')
    page.locator('#embed-copy').click()
    with page.expect_download() as pending:page.locator('#embed-download').click()
    name=pending.value.suggested_filename;page.evaluate('finishExampleCopy()')
    expect(page.locator('#share-status')).to_have_text('Download requested: '+name)
    page.locator('#share-close').click()
    # A blocked Blob leaves the original snippet and its copy fallback usable.
    page.goto(site+'/px-to-rem/');page.locator('[data-open-embed]').click();snippet=page.locator('#embed-code').input_value()
    page.evaluate('''()=>{URL.createObjectURL=()=>{throw new Error('Blocked')};navigator.clipboard.writeText=async()=>{throw new DOMException('Denied','NotAllowedError')}}''')
    page.locator('#embed-download').click();expect(page.locator('#share-status')).to_have_text('Download unavailable. Copy the embed code instead.')
    expect(page.locator('#embed-copy')).to_be_enabled();page.locator('#embed-copy').click()
    expect(page.locator('#embed-code')).to_be_focused()
    assert page.locator('#embed-code').input_value()==snippet
    assert page.locator('#embed-code').evaluate('e=>e.selectionStart===0&&e.selectionEnd===e.value.length')
    page.locator('#share-close').click()
    for width in [320,390,768,1440]:
        page.set_viewport_size({'width':width,'height':1000});consumer.set_viewport_size({'width':width,'height':1000})
        for slug in ['css-clamp-generator','unix-timestamp-converter']:
            page.goto(site+'/'+slug+'/');page.locator('[data-open-embed]').click()
            expect(page.locator('#embed-download')).to_be_visible()
            assert page.locator('#share-dialog').evaluate('e=>e.scrollWidth<=e.clientWidth')
            consumer.goto(publisher+'/'+slug+'-dark-0.html');frame=consumer.frame_locator('iframe')
            expect(frame.locator('#embed-input')).to_be_enabled()
            assert consumer.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert frame.locator('html').evaluate('e=>e.scrollWidth<=innerWidth')
            if width in [320,1440] and slug=='unix-timestamp-converter':
                page.screenshot(path=str(OUT/f'dialog-{width}.png'));consumer.screenshot(path=str(OUT/f'example-{width}.png'),full_page=True)
            layouts.append((slug,width));page.locator('#share-close').click()
    ctx.close();browser.close()
finally:
 for server in servers:server.shutdown();server.server_close()
assert not errors and not unexpected and not uploads,(errors,unexpected,uploads)
report={'public_html_downloads':downloads,'unmodified_example_cross_origin_frames':downloads,'responsive_layouts':len(layouts),'blob_cleanup_and_failed_download_fallback':True,'stale_copy_feedback_guard':True,'live_production_or_advertising_requests':0,'mocked_first_party_requests':len(mocked),'page_errors':errors,'unexpected_requests':unexpected,'uploads':uploads}
(OUT/'browser-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
