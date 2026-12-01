"""Exercise v4/v7 generation and independent timestamp inspection; mock ads."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json,re
from playwright.sync_api import sync_playwright,expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1];OUT=Path('/workspace/work/parsecove-competitive-2026-12-01');OUT.mkdir(exist_ok=True)
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors=[];unexpected=[];v7=re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$')
reference='017f22e2-79b0-7cc3-98c4-dc0c0c07398f'
def guard(route):
    if route.request.url==ADS:route.fulfill(content_type='application/javascript',body='/* mocked */',headers={'Access-Control-Allow-Origin':'*'})
    elif route.request.url.startswith((base+'/', 'data:','blob:')):route.continue_()
    else:unexpected.append(route.request.url);route.abort()
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(permissions=['clipboard-read','clipboard-write'],viewport={'width':1440,'height':1000});ctx.route('**/*',guard)
        ctx.add_init_script('''window.__uuidDraws=0;const draw=Crypto.prototype.getRandomValues;Crypto.prototype.getRandomValues=function(bytes){window.__uuidDraws++;return draw.call(this,bytes);};''')
        page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.goto(base+'/uuid-generator/')
        expect(page.locator('#uuid-status')).to_contain_text('10 UUIDs · version 4')
        page.locator('#uuid-version').select_option('7');expect(page.locator('#uuid-output')).to_have_value('');expect(page.locator('#uuid-time-options')).to_be_visible()
        page.locator('#uuid-time-mode').select_option('milliseconds');page.locator('#uuid-time-value').fill('1645557742000');page.locator('#uuid-count').fill('1000');page.locator('#uuid-generate').click()
        expect(page.locator('#uuid-status')).to_contain_text('1,000 UUIDs · version 7')
        ids=page.locator('#uuid-output').input_value().splitlines();assert len(ids)==len(set(ids))==1000 and all(v7.fullmatch(id) for id in ids)
        assert all(id.startswith('017f22e2-79b0-7') for id in ids)
        draws=page.evaluate('window.__uuidDraws');page.locator('#uuid-uppercase').check();page.locator('#uuid-format').select_option('json')
        expected=json.dumps([id.upper() for id in ids],indent=2)+'\n';expect(page.locator('#uuid-output')).to_have_value(expected);assert page.evaluate('window.__uuidDraws')==draws
        page.locator('[data-copy="uuid-copy"]').click();assert page.evaluate('navigator.clipboard.readText()')==expected
        with page.expect_download() as downloaded:page.locator('#uuid-download').click()
        target=OUT/'v7-batch.json';downloaded.value.save_as(target);assert target.read_bytes()==expected.encode()
        page.locator('#uuid-inspect-first').click();result=json.loads(page.locator('#uuid-inspect-output').text_content());assert result['uuid']==ids[0] and result['utc']=='2022-02-22T19:22:22.000Z'
        page.locator('#uuid-inspect-example').click();result=json.loads(page.locator('#uuid-inspect-output').text_content());assert result['uuid']==reference and result['unixMilliseconds']=='1645557742000'
        page.locator('[data-copy="uuid-inspect-output"]').click();exact=page.evaluate('navigator.clipboard.readText()');assert json.loads(exact)==result
        with page.expect_download() as downloaded:page.locator('#uuid-inspect-download').click()
        target=OUT/'inspection.json';downloaded.value.save_as(target);assert target.read_bytes()==exact.encode()
        # Batch changes do not invalidate an independently inspected value.
        page.locator('#uuid-count').fill('2');expect(page.locator('#uuid-output')).to_have_value('');expect(page.locator('[data-copy="uuid-copy"]')).to_be_disabled();expect(page.locator('[data-copy="uuid-inspect-output"]')).to_be_enabled()
        page.locator('#uuid-time-mode').select_option('iso');page.locator('#uuid-time-value').fill('2024-01-01T00:00:00+02:00');page.locator('#uuid-generate').click();page.locator('#uuid-inspect-first').click()
        result=json.loads(page.locator('#uuid-inspect-output').text_content());assert result['unixMilliseconds']=='1704060000000' and result['utc']=='2023-12-31T22:00:00.000Z'
        for bad in ['2024-01-01T00:00:00','2023-02-29T00:00:00Z','1969-12-31T23:59:59Z']:
            page.locator('#uuid-time-value').fill(bad);page.locator('#uuid-generate').click();expect(page.locator('#uuid-error')).to_be_visible();expect(page.locator('#uuid-output')).to_have_value('')
        page.locator('#uuid-time-mode').select_option('milliseconds')
        for bad in ['','-1','281474976710656','1.5','1e3']:
            page.locator('#uuid-time-value').fill(bad);page.locator('#uuid-generate').click();expect(page.locator('#uuid-error')).to_be_visible();expect(page.locator('#uuid-download')).to_be_disabled()
        page.locator('#uuid-time-mode').select_option('now');before=page.evaluate('Date.now()');page.locator('#uuid-generate').click();page.locator('#uuid-inspect-first').click();result=json.loads(page.locator('#uuid-inspect-output').text_content());after=page.evaluate('Date.now()');assert before<=int(result['unixMilliseconds'])<=after
        page.locator('#uuid-version').select_option('4');expect(page.locator('#uuid-time-options')).not_to_be_visible();page.locator('#uuid-generate').click();page.locator('#uuid-inspect-first').click();result=json.loads(page.locator('#uuid-inspect-output').text_content());assert result['version']==4 and result['utc'] is None
        for bad in ['<img src=x onerror=alert(1)>','017f22e2-79b0-7cc3-78c4-dc0c0c07398f','urn:uuid:'+reference]:
            page.locator('#uuid-inspect-input').fill(bad);expect(page.locator('#uuid-inspect-output')).to_have_text('');page.locator('#uuid-inspect-run').click();expect(page.locator('#uuid-inspect-error')).to_be_visible();expect(page.locator('#uuid-inspect-download')).to_be_disabled()
        page.locator('#uuid-inspect-example').click();page.locator('.share-trigger').click();expect(page.locator('#share-url')).to_have_value('https://parsecove.com/uuid-generator/');page.locator('#share-close').click()
        assert page.evaluate('localStorage.length===0 && sessionStorage.length===0')
        for width in [320,390,768,1440]:
            page.set_viewport_size({'width':width,'height':1000});page.locator('#uuid-version').select_option('7');page.locator('#uuid-time-mode').select_option('iso');page.locator('#uuid-time-value').fill('2024-01-01T00:00:00Z');page.locator('#uuid-generate').click()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
            if width in [390,1440]:page.locator('.uuid-inspector').scroll_into_view_if_needed();page.screenshot(path=str(OUT/f'uuid-inspector-{width}.png'))
        ctx.close()
        absent=browser.new_context();absent.route('**/*',guard);absent.add_init_script("Object.defineProperty(Crypto.prototype,'getRandomValues',{value:undefined});Object.defineProperty(Crypto.prototype,'randomUUID',{value:undefined});")
        page=absent.new_page();page.goto(base+'/uuid-generator/');expect(page.locator('#uuid-error')).to_contain_text('Web Crypto is unavailable');page.locator('#uuid-version').select_option('7');page.locator('#uuid-generate').click();expect(page.locator('#uuid-error')).to_contain_text('Web Crypto is unavailable');page.locator('#uuid-inspect-example').click();expect(page.locator('#uuid-inspect-output')).to_contain_text('1645557742000');absent.close()
        static=browser.new_context(java_script_enabled=False);static.route('**/*',guard);page=static.new_page();page.goto(base+'/uuid-generator/');expect(page.locator('#uuid-version')).to_be_disabled();page.locator('.uuid-reference summary').click();expect(page.locator('.uuid-reference')).to_contain_text(reference);static.close();browser.close()
finally:server.shutdown();server.server_close()
assert not errors and not unexpected,(errors,unexpected)
report={'v4_default':'passed','v7_batch':1000,'rfc_vector':'passed','custom_ms_iso_and_now':'passed','stable_reformat_and_exact_downloads':'passed','independent_inspection':'passed','stale_result_and_invalid_inputs':'passed','no_crypto_inspection':'passed','no_javascript_reference':'passed','responsive_widths':[320,390,768,1440],'share_excludes_inputs':'passed','real_ad_requests':0,'page_errors':errors,'unexpected_external_requests':unexpected}
(OUT/'uuid-v7-browser-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
