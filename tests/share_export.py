"""Exact public text/PNG downloads, file names, clipboard and modal navigation."""
from pathlib import Path
from urllib.parse import urlsplit
import json,re
from playwright.sync_api import sync_playwright,expect
from serve_embed import SITE

ROOT=Path(__file__).resolve().parents[1];OUT=Path('/workspace/work/parsecove-share-export-qa');OUT.mkdir(exist_ok=True)
pages=[]
for file in (ROOT/'dist').rglob('*.html'):
    match=re.search(r'id="share-page-data">([\s\S]*?)</script>',file.read_text())
    if match:pages.append(json.loads(match[1]))
errors=[];external=[];uploads=[];downloads=0;covers=0;copies=0;layouts=[]
MARKER='PRIVATE_EXPORT_729'
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'],accept_downloads=True)
    page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
    def requested(r):
        if not r.url.startswith((SITE,'blob:','data:','about:')):external.append(r.url)
        if r.method not in ['GET','HEAD']:uploads.append(r.url)
    ctx.on('request',requested)
    for info in pages:
        slug=urlsplit(info['url']).path.strip('/').replace('/','-')
        page.goto(SITE+urlsplit(info['url']).path+'?input='+MARKER+'#'+MARKER)
        expect(page.locator('.share-trigger')).to_be_enabled();page.locator('.share-trigger').click()
        if info['examples']:page.locator('#share-example').select_option(info['examples'][0]['value'])
        page.locator('#share-tab-export').click();expect(page.locator('#share-export-panel')).to_be_visible()
        assert page.locator('#share-dialog').get_attribute('aria-describedby')=='export-intro'
        page.evaluate("()=>{window.exportTypes=[];const create=URL.createObjectURL.bind(URL);URL.createObjectURL=b=>{exportTypes.push(b.type);return create(b)}}")
        for format,extension,mime in [('markdown','md','text/markdown;charset=utf-8'),('text','txt','text/plain;charset=utf-8')]:
            page.locator('#share-export-format').select_option(format)
            value=page.locator('#share-export-text').input_value()
            assert MARKER not in value and info['url'] in value and '?example=' not in value and '#theme=' not in value
            filename='parsecove-'+slug+'-page.'+extension
            expect(page.locator('#share-export-filename')).to_have_text(filename)
            with page.expect_download() as waiting:page.locator('#share-export-download').click()
            file=waiting.value;assert file.suggested_filename==filename
            assert Path(file.path()).read_bytes()==value.encode('utf-8');downloads+=1
            expect(page.locator('#share-status')).to_have_text('Download requested: '+filename)
            assert page.evaluate('exportTypes.at(-1)')==mime
            page.locator('#share-export-copy').click();expect(page.locator('#share-export-copy')).to_have_text('Copied')
            assert page.evaluate('navigator.clipboard.readText()')==value;copies+=1
        with page.expect_download() as waiting:page.locator('#share-export-cover').click()
        file=waiting.value;assert file.suggested_filename=='parsecove-'+slug+'-public-cover.png'
        assert Path(file.path()).read_bytes()==(ROOT/'dist'/info['cover'].lstrip('/')).read_bytes();covers+=1
        page.locator('#share-close').click();expect(page.locator('.share-trigger')).to_be_focused()
    assert downloads==copies==76 and covers==38
    print('Passed 76 text downloads/copies and 38 byte-identical public PNG downloads.',flush=True)

    # Actual private conversion input/output remains separate from exported public page metadata.
    page.goto(SITE+'/csv-to-json/');expect(page.locator('#data-input')).to_be_enabled()
    private='secret\n'+MARKER;page.locator('#data-input').fill(private);page.locator('#data-convert').click()
    assert MARKER in page.locator('#data-output').input_value()
    page.locator('.share-trigger').click();page.locator('#share-tab-export').click()
    assert MARKER not in page.locator('#share-export-text').input_value()
    page.locator('#share-close').click();expect(page.locator('#data-input')).to_have_value(private)
    assert MARKER in page.locator('#data-output').input_value()

    # Blob URLs are revoked after a request, even if the dialog has closed.
    page.locator('.share-trigger').click();page.locator('#share-tab-export').click()
    page.evaluate("()=>{window.exportCreated=[];window.exportRevoked=[];const create=URL.createObjectURL.bind(URL),revoke=URL.revokeObjectURL.bind(URL);URL.createObjectURL=b=>{const u=create(b);exportCreated.push(u);return u};URL.revokeObjectURL=u=>{exportRevoked.push(u);revoke(u)}}")
    with page.expect_download() as waiting:page.locator('#share-export-download').click()
    assert waiting.value.path();page.locator('#share-close').click()
    page.wait_for_function('exportCreated.length===1&&exportRevoked.includes(exportCreated[0])')

    # A blocked download leaves copy available; clipboard denial selects the exact public text.
    page.locator('.share-trigger').click();page.locator('#share-tab-export').click()
    page.evaluate("()=>{URL.createObjectURL=()=>{throw new DOMException('Blocked','NotAllowedError')}}")
    page.locator('#share-export-download').click();expect(page.locator('#share-status')).to_contain_text('Copy the export text instead')
    page.locator('#share-export-copy').click();expect(page.locator('#share-status')).to_have_text('Export text copied.')
    page.evaluate("()=>{Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async()=>{throw new DOMException('Denied','NotAllowedError')}}})}")
    page.locator('#share-export-copy').click();expect(page.locator('#share-status')).to_contain_text('copy it manually')
    expect(page.locator('#share-export-text')).to_be_focused();assert page.locator('#share-export-text').evaluate('e=>e.selectionStart===0&&e.selectionEnd===e.value.length')
    page.evaluate("()=>{navigator.clipboard.writeText=()=>new Promise(resolve=>window.finishExportCopy=resolve)}")
    page.locator('#share-export-copy').click();page.locator('#share-export-format').select_option('text');page.evaluate('window.finishExportCopy()')
    expect(page.locator('#share-status')).to_be_empty();expect(page.locator('#share-export-copy')).to_have_text('Copy text')
    page.locator('#share-close').click();page.locator('.share-trigger').click();page.locator('#share-tab-export').click()
    expect(page.locator('#share-export-format')).to_have_value('markdown');page.locator('#share-close').click()

    for width in [280,320,390,768,1440]:
        page.set_viewport_size({'width':width,'height':900})
        for slug in ['hex-to-rgba','csv-to-json','guides/utf8-bom']:
            page.goto(SITE+'/'+slug+'/');page.locator('.share-trigger').click();page.locator('#share-tab-export').click()
            assert page.locator('#share-dialog').evaluate('e=>e.scrollWidth<=e.clientWidth'),(width,slug)
            for tab in page.locator('.share-tabs button').all():
                box=tab.bounding_box();assert box['width']>=44 and box['height']>=44
                assert tab.evaluate('e=>e.scrollWidth<=e.clientWidth'),(width,slug,tab.inner_text())
            page.locator('.share-dialog-content').evaluate('e=>e.scrollTop=e.scrollHeight')
            expect(page.locator('.share-export-cover img')).to_have_js_property('naturalWidth',1200)
            assert page.locator('#share-close').bounding_box()['y']>=0
            status=page.locator('#share-status').bounding_box();assert status['y']+status['height']<=900
            if width in [320,1440] and slug=='hex-to-rgba':
                page.screenshot(path=str(OUT/f'export-scrolled-{width}.png'))
                page.locator('.share-dialog-content').evaluate('e=>e.scrollTop=0');page.screenshot(path=str(OUT/f'export-top-{width}.png'))
            page.locator('#share-tab-share').focus();page.keyboard.press('End');expect(page.locator('#share-tab-export')).to_be_focused()
            page.keyboard.press('ArrowRight');expect(page.locator('#share-tab-share')).to_be_focused()
            page.keyboard.press('ArrowLeft');expect(page.locator('#share-tab-export')).to_be_focused()
            page.keyboard.press('Escape');expect(page.locator('.share-trigger')).to_be_focused();layouts.append({'width':width,'slug':slug})
    ctx.close();browser.close()
assert not errors and not external and not uploads,(errors,external,uploads)
report={'shareable_pages':38,'exact_UTF8_text_downloads':downloads,'exact_clipboard_checks':copies,'byte_identical_public_cover_downloads':covers,'filename_and_MIME_checks':'passed','actual_private_input_and_output_excluded':'passed','Blob_URL_revocation':'passed','download_block_and_clipboard_denial_fallback':'passed','stale_copy_feedback_guard':'passed','responsive_layouts':len(layouts),'four_tab_keyboard_and_focus':'passed','page_errors':errors,'external_requests':external,'input_upload_requests':uploads}
(OUT/'export-browser-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
