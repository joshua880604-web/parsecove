"""Sharing with real clipboard, public examples and mocked OS handoffs only."""
from pathlib import Path
from urllib.parse import urlsplit, urlencode
import json, os, re
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
BASE=os.environ.get('PARSECOVE_TEST_URL','http://127.0.0.1:3027').rstrip('/')
OUT=Path('/workspace/work/parsecove-sharing-qa');OUT.mkdir(exist_ok=True)
pages=[]
for file in (ROOT/'dist').rglob('*.html'):
    match=re.search(r'<script type="application/json" id="share-page-data">([\s\S]*?)</script>',file.read_text())
    if match:pages.append(json.loads(match[1]))
MARKER='PRIVATE_SHARE_TEST_7391'
errors=[];external=[];uploads=[];copies=0;examples=0;layouts=[]
NATIVE_MOCK='''
window.__nativeCalls=[];window.__shareMode='success';
Object.defineProperty(navigator,'share',{configurable:true,value:async data=>{
 window.__nativeCalls.push(JSON.parse(JSON.stringify(data)));
 if(window.__shareMode==='cancel')throw new DOMException('Cancelled','AbortError');
 if(window.__shareMode==='error')throw new DOMException('Unavailable','NotAllowedError');
 if(window.__shareMode==='pending')return await new Promise(resolve=>{window.__finishShare=resolve});
}});
'''
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    context=browser.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'],accept_downloads=True)
    context.add_init_script(NATIVE_MOCK)
    page=context.new_page();page.emulate_media(reduced_motion='reduce');page.on('pageerror',lambda e:errors.append(str(e)))
    def requested(r):
        if not r.url.startswith((BASE,'blob:','data:','about:')):external.append(r.url)
        if r.method not in ['GET','HEAD']:uploads.append(r.url)
    context.on('request',requested)
    def go(route):
        assert page.goto(BASE+route).status==200
        expect(page.locator('.share-trigger')).to_be_enabled()
    def open_share():
        page.locator('.share-trigger').click();expect(page.locator('#share-dialog')).to_be_visible()
        expect(page.locator('#share-copy-link')).to_be_focused()
    def copy(button,field):
        global copies
        if button=='#share-copy-markdown':page.locator('#share-tab-cite').click()
        value=page.locator(field).input_value();page.locator(button).click()
        assert page.evaluate('navigator.clipboard.readText()')==value
        assert MARKER not in value;copies+=1
        if button=='#share-copy-markdown':page.locator('#share-tab-share').click()
        return value
    for info in pages:
        route=urlsplit(info['url']).path
        go(route+'?source='+MARKER+'#'+MARKER)
        open_share();expect(page.locator('#share-url')).to_have_value(info['url'])
        copy('#share-copy-link','#share-url');copy('#share-copy-markdown','#share-markdown')
        assert page.locator('#share-example-field').is_visible()==bool(info['examples'])
        for example in info['examples']:
            page.locator('#share-example').select_option(example['value'])
            expected=info['url']+'?'+urlencode({'example':example['value']})
            expect(page.locator('#share-url')).to_have_value(expected)
            assert copy('#share-copy-link','#share-url')==expected;examples+=1
        page.keyboard.press('Escape');expect(page.locator('#share-dialog')).not_to_be_visible()
        expect(page.locator('.share-trigger')).to_be_focused();assert not page.evaluate('document.body.classList.contains("share-open")')

    # Arbitrary input, generated output and the current URL never become share data.
    go('/csv-to-json/');expect(page.locator('#data-input')).to_be_enabled()
    private_csv='id,secret\n001,'+MARKER
    page.locator('#data-input').fill(private_csv);page.locator('#data-convert').click()
    assert MARKER in page.locator('#data-output').input_value()
    page.evaluate('(marker)=>history.replaceState(null,"","?input="+marker+"#"+marker)',MARKER)
    open_share();copy('#share-copy-link','#share-url');copy('#share-copy-markdown','#share-markdown')
    page.locator('#share-native').click();expect(page.locator('#share-status')).to_contain_text('Handed to your device')
    calls=page.evaluate('window.__nativeCalls');assert len(calls)==1 and MARKER not in json.dumps(calls)
    assert calls[0]['url']=='https://parsecove.com/csv-to-json/'
    page.locator('#share-close').click();expect(page.locator('#data-input')).to_have_value(private_csv)
    assert MARKER in page.locator('#data-output').input_value()

    # Device sharing is mocked; tests never post to any service or open a real OS share target.
    go('/base64url-decode/');open_share();page.locator('#share-example').select_option('emoji')
    page.locator('#share-native').click();expect(page.locator('#share-status')).to_contain_text('Handed to your device')
    assert page.evaluate('window.__nativeCalls.at(-1).url')=='https://parsecove.com/base64url-decode/?example=emoji'
    page.evaluate('window.__shareMode="cancel"');page.locator('#share-native').click()
    expect(page.locator('#share-status')).to_contain_text('Sharing cancelled')
    page.evaluate('window.__shareMode="error"');page.locator('#share-native').click()
    expect(page.locator('#share-status')).to_contain_text('Copy the link instead');copy('#share-copy-link','#share-url')
    page.evaluate('window.__shareMode="pending"');page.locator('#share-native').click()
    expect(page.locator('#share-native')).to_be_disabled();expect(page.locator('#share-example')).to_be_disabled()
    page.locator('#share-close').click();open_share();expect(page.locator('#share-url')).to_have_value('https://parsecove.com/base64url-decode/')
    page.evaluate('window.__finishShare()');expect(page.locator('#share-status')).to_be_empty()
    page.locator('#share-close').focus();page.keyboard.press('/')
    expect(page.locator('#search-dialog')).not_to_be_visible()
    for _ in range(12):
        page.keyboard.press('Tab');assert page.evaluate('!!document.activeElement.closest("#share-dialog")')
    page.keyboard.press('Escape');page.keyboard.press('Control+k')
    expect(page.locator('#search-dialog')).to_be_visible();page.keyboard.press('Escape')

    # A cover is a fixed, downloadable PNG and remains independent of the selected input.
    go('/hex-to-rgba/');open_share();page.locator('.share-preview summary').click()
    image=page.locator('.share-preview img');expect(image).to_be_visible()
    expect(image).to_have_js_property('naturalWidth',1200);expect(image).to_have_js_property('naturalHeight',630)
    with page.expect_download() as pending:page.locator('.share-preview a[download]').click()
    expected=(ROOT/'dist/assets/share/cards/hex-to-rgba.png').read_bytes()
    assert Path(pending.value.path()).read_bytes()==expected
    page.locator('#share-close').click()

    for width in [320,390,768,1024,1440]:
        page.set_viewport_size({'width':width,'height':900})
        for route in ['/base64url-decode/','/csv-to-json/','/guides/javascript-regex-capture-groups/']:
            go(route);assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            open_share();box=page.locator('#share-dialog').bounding_box()
            assert box['x']>=0 and box['x']+box['width']<=width+1 and box['y']>=0 and box['height']<=900
            assert page.locator('#share-dialog').evaluate('el=>el.scrollWidth<=el.clientWidth')
            if route=='/base64url-decode/' and width in [390,1440]:
                page.screenshot(path=str(OUT/f'share-dialog-{width}.png'),animations='disabled')
                page.locator('.share-preview summary').click();expect(page.locator('.share-preview img')).to_have_js_property('naturalWidth',1200)
                assert page.locator('#share-dialog').evaluate('el=>el.scrollWidth<=el.clientWidth')
                page.screenshot(path=str(OUT/f'share-cover-{width}.png'),animations='disabled')
            page.locator('#share-close').click();layouts.append({'width':width,'route':route})

    # Unsupported native sharing still offers a real clipboard path.
    fallback=browser.new_context(permissions=['clipboard-read','clipboard-write'])
    fallback.add_init_script("Object.defineProperty(navigator,'share',{configurable:true,value:undefined})")
    f=fallback.new_page();f.goto(BASE+'/hex-to-rgba/');expect(f.locator('.share-trigger')).to_be_enabled();f.locator('.share-trigger').click()
    expect(f.locator('#share-native')).to_be_hidden();f.locator('#share-copy-link').click()
    assert f.evaluate('navigator.clipboard.readText()')=='https://parsecove.com/hex-to-rgba/'
    # Clipboard denial selects the exact public field for manual copying.
    f.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async()=>{throw new DOMException('Denied','NotAllowedError')}}})")
    f.locator('#share-tab-cite').click();f.locator('#share-copy-markdown').click();expect(f.locator('#share-status')).to_contain_text('copy it manually')
    expect(f.locator('#share-markdown')).to_be_focused()
    assert f.locator('#share-markdown').evaluate('el=>el.selectionStart===0&&el.selectionEnd===el.value.length')
    fallback.close()
    static=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':844})
    nojs=static.new_page();nojs.goto(BASE+'/hex-to-rgba/');expect(nojs.locator('.share-trigger')).to_be_disabled()
    expect(nojs.locator('main h1')).to_have_count(1);assert nojs.evaluate('document.documentElement.scrollWidth<=innerWidth')
    static.close();context.close();browser.close()
assert len(pages)==36 and examples==17 and not errors and not external and not uploads,(errors,external,uploads)
report={'shareable_pages':len(pages),'public_examples':examples,'exact_clipboard_checks':copies,'private_input_output_and_URL_excluded':'passed','native_share_success_cancel_error_pending':'mocked and passed; no real messages sent','native_unavailable_and_clipboard_denial':'passed','cover_download_byte_identical':True,'Escape_focus_return_and_modal_keyboard':'passed','responsive_layouts':len(layouts),'no_JS_content':'passed','page_errors':errors,'external_requests':external,'input_upload_requests':uploads}
(OUT/'browser-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
