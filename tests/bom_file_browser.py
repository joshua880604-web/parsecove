"""Real local files, single-prefix downloads, encoding boundaries and worker races."""
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import base64,json
from playwright.sync_api import sync_playwright,expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1];OUT=Path('/workspace/work/parsecove-bom-file-qa-2026-12-08');OUT.mkdir(parents=True,exist_ok=True)
F=json.loads((ROOT/'bom-guide-fixtures.json').read_text());BOM=b'\xef\xbb\xbf'
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors=[];external=[];mutations=[];layouts=[];contrasts=[];downloads=0

def guard(route):
    if route.request.url==ADS:route.fulfill(content_type='application/javascript',body='/* BOM QA: no live ads. */')
    elif route.request.url.startswith((base+'/', 'blob:', 'data:')):route.continue_()
    else:external.append(route.request.url);route.abort()

def ready(page):expect(page.locator('#bom-file')).to_be_enabled()
def choose(page,raw,name='original.csv'):
    page.locator('#bom-file').set_input_files({'name':name,'mimeType':'application/octet-stream','buffer':raw})
    expect(page.locator('#bom-file-result')).to_be_visible(timeout=15000);expect(page.locator('#bom-file-cancel')).to_be_disabled()
def download(page,expected,name=None):
    global downloads
    with page.expect_download() as pending:page.locator('#bom-file-download').click()
    actual=pending.value
    if name:assert actual.suggested_filename==name
    assert Path(actual.path()).read_bytes()==expected;downloads+=1

try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1440,'height':1000},reduced_motion='reduce')
        ctx.route('**/*',guard);ctx.on('page',lambda pg:pg.on('pageerror',lambda e:errors.append(str(e))));ctx.on('request',lambda r:mutations.append(r.url) if r.method not in ['GET','HEAD'] else None)
        page=ctx.new_page();page.set_default_timeout(15000);page.goto(base+'/guides/utf8-bom/#bom-file-checker');ready(page);url=page.url
        page.locator('#bom-file-example').click();expect(page.locator('#bom-file-download')).to_be_enabled();expect(page.locator('#bom-file-original-size')).to_contain_text('21 bytes');expect(page.locator('#bom-file-copy-size')).to_contain_text('18 bytes');expect(page.locator('#bom-file-signature')).to_have_text('UTF-8 BOM')
        download(page,bytes.fromhex(F['csv']['without_hex']),'example-with-bom.minus-one-utf8-bom.csv')
        # Valid bytes and exact file tails survive: CRLF, LF, zero bytes, IDs and embedded U+FEFF.
        payload='id,name\r\n001,中😀\r\n\0A\ufeffB\n'.encode();source=BOM+payload;choose(page,source,'private-records.csv')
        original=page.locator('#bom-file').evaluate('async el=>btoa(String.fromCharCode(...new Uint8Array(await el.files[0].arrayBuffer())))');assert base64.b64decode(original)==source
        download(page,payload,'private-records.minus-one-utf8-bom.csv')
        choose(page,BOM+BOM+b'A'+BOM+b'B','repeated.txt');expect(page.locator('#bom-file-warning')).to_contain_text('copy will still begin EF BB BF');expect(page.locator('#bom-file-copy-prefix')).to_contain_text('EF BB BF');download(page,BOM+b'A'+BOM+b'B')
        choose(page,BOM,'signature-only.txt');expect(page.locator('#bom-file-copy-size')).to_contain_text('0 bytes');download(page,b'')
        for raw,label in [(b'','No recognized BOM'),(b'A'+BOM+b'B','No recognized BOM'),(b'\xef\xbb','No recognized BOM'),(b'\xff\xfeA\0','UTF-16LE signature'),(b'\xfe\xff\0A','UTF-16BE signature'),(b'\xff\xfe\0\0A\0\0\0','UTF-32LE signature'),(b'\0\0\xfe\xff\0\0\0A','UTF-32BE signature')]:
            choose(page,raw,'boundary.txt');expect(page.locator('#bom-file-signature')).to_have_text(label);expect(page.locator('#bom-file-download')).to_be_disabled()
        for invalid in [BOM+b'\xc3(',BOM+b'\xc2',BOM+b'\xed\xa0\x80',BOM+b'\xf4\x90\x80\x80']:
            choose(page,invalid,'invalid.txt');expect(page.locator('#bom-file-validation')).to_contain_text('Invalid UTF-8');expect(page.locator('#bom-file-download')).to_be_disabled()
        big=BOM+b'A'*(512*1024-4)+'😀中\r\n'.encode();choose(page,big,'chunk-boundary.txt');expect(page.locator('#bom-file-validation')).to_contain_text('All original file bytes');download(page,big[3:])
        choose(page,source,'<img src=x onerror=window.bomInjected=true>.txt');assert not page.locator('#bom-file-name img').count() and not page.evaluate('window.bomInjected===true')
        page.locator('.share-trigger').click();expect(page.locator('#share-url')).to_have_value('https://parsecove.com/guides/utf8-bom/');page.locator('#share-close').click();assert page.url==url
        page.locator('#bom-file-clear').click();expect(page.locator('#bom-file-result')).to_be_hidden();expect(page.locator('#bom-file-prefix')).to_have_text('—');expect(page.locator('#bom-file-name')).to_have_text('No file selected.');assert page.locator('#bom-file').input_value()==''
        # Late completed workers cannot publish after a new file selection or explicit cancellation.
        delayed=ctx.new_page();delayed.add_init_script('''(()=>{const Native=Worker;window.bomReplies=[];window.Worker=class extends Native{set onmessage(handler){super.onmessage=event=>{if(event.data.type==='result')window.bomReplies.push(()=>handler(event));else handler(event);};}};})();''')
        delayed.goto(base+'/guides/utf8-bom/');ready(delayed);delayed.locator('#bom-file').set_input_files({'name':'old.txt','mimeType':'text/plain','buffer':BOM+b'old'});delayed.wait_for_function('window.bomReplies.length===1');delayed.locator('#bom-file').set_input_files({'name':'new.txt','mimeType':'text/plain','buffer':BOM+b'new'});delayed.wait_for_function('window.bomReplies.length===2');delayed.evaluate('window.bomReplies[0]()');expect(delayed.locator('#bom-file-result')).to_be_hidden();delayed.evaluate('window.bomReplies[1]()');expect(delayed.locator('#bom-file-download')).to_be_enabled();download(delayed,b'new','new.minus-one-utf8-bom.txt')
        delayed.locator('#bom-file-example').click();delayed.wait_for_function('window.bomReplies.length===3');delayed.locator('#bom-file-cancel').click();delayed.evaluate('window.bomReplies[2]()');expect(delayed.locator('#bom-file-result')).to_be_hidden();expect(delayed.locator('#bom-file-download')).to_be_disabled();expect(delayed.locator('#bom-file-prefix')).to_have_text('—');expect(delayed.locator('#bom-file-status')).to_contain_text('cancelled');delayed.close()
        # Input size is checked before a worker is created; simulate metadata without allocating 257 MiB.
        oversized=ctx.new_page();oversized.add_init_script('''(()=>{const size=Object.getOwnPropertyDescriptor(Blob.prototype,'size').get;Object.defineProperty(File.prototype,'size',{get(){return this.name==='too-large.txt'?268435457:size.call(this);}});})();''');oversized.goto(base+'/guides/utf8-bom/');ready(oversized);oversized.locator('#bom-file').set_input_files({'name':'too-large.txt','mimeType':'text/plain','buffer':BOM});expect(oversized.locator('#bom-file-error')).to_contain_text('256 MiB');expect(oversized.locator('#bom-file-download')).to_be_disabled();oversized.close()
        timeout=ctx.new_page();timeout.add_init_script('''(()=>{const wait=setTimeout;window.setTimeout=(fn,ms,...args)=>wait(fn,ms===30000?100:ms,...args);const Native=Worker;window.Worker=class extends Native{set onmessage(handler){super.onmessage=event=>{if(event.data.type!=='result')handler(event);};}};})();''');timeout.goto(base+'/guides/utf8-bom/');ready(timeout);timeout.locator('#bom-file-example').click();expect(timeout.locator('#bom-file-error')).to_contain_text('exceeded 30 seconds');expect(timeout.locator('#bom-file-download')).to_be_disabled();timeout.close()
        broken=ctx.new_page();broken.route('**/bom-file-worker.js',lambda route:route.abort());broken.goto(base+'/guides/utf8-bom/');ready(broken);broken.locator('#bom-file-example').click();expect(broken.locator('#bom-file-error')).to_contain_text('could not complete');expect(broken.locator('#bom-file-result')).to_be_hidden();broken.close()
        unavailable=ctx.new_page();unavailable.add_init_script('window.Worker=undefined');unavailable.goto(base+'/guides/utf8-bom/');expect(unavailable.locator('#bom-file')).to_be_disabled();expect(unavailable.locator('#bom-file-status')).to_contain_text('require browser workers');unavailable.close()
        assert set(page.evaluate('Object.keys(localStorage)'))<={'parsecove.theme.v1'}
        scan=(ROOT/'tests/theme_contrast.js').read_text()
        for width in [320,390,768,1440]:
            for theme in ['light','dark']:
                for state,raw in [('valid',source),('repeated',BOM+BOM+b'A'),('invalid',BOM+b'\xc3('),('utf16',b'\xff\xfeA\0')]:
                    page.set_viewport_size({'width':width,'height':1000});page.goto(base+'/guides/utf8-bom/#bom-file-checker');ready(page);page.locator(f'[data-site-theme="{theme}"]').click();choose(page,raw)
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,theme,state)
                    contrast=page.evaluate(scan);assert not contrast['failures'],(width,theme,state,contrast['failures']);contrasts.append(contrast['checks']);layouts.append([width,theme,state])
                    if width in [390,1440] and state=='valid':page.locator('#bom-file-checker').screenshot(path=str(OUT/f'bom-file-{theme}-{width}.png'))
        ctx.close();nojs=browser.new_context(java_script_enabled=False,reduced_motion='reduce');nojs.route('**/*',guard);static=nojs.new_page();static.goto(base+'/guides/utf8-bom/');expect(static.locator('#bom-file')).to_be_disabled();expect(static.locator('#bom-cases tbody tr')).to_have_count(8);expect(static.locator('#bom-file-status')).to_contain_text('JavaScript');nojs.close();browser.close()
finally:server.shutdown();server.server_close()
assert not errors and not external and not mutations,(errors,external,mutations)
r={'exact_copy_downloads':downloads,'single_prefix_and_embedded_values_preserved':True,'UTF16_UTF32_and_partial_signatures':True,'strict_utf8_and_chunk_boundaries':True,'unchanged_source_file':True,'file_size_worker_cancel_timeout_and_stale_guards':True,'no_worker_and_no_js_fallbacks':True,'clear_removes_diagnostic_bytes':True,'public_share_and_theme_only_storage':True,'responsive_theme_states':len(layouts),'contrast_checks':sum(contrasts),'page_errors':errors,'external_requests':external,'input_uploads':mutations}
(OUT/'bom-file-browser.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
