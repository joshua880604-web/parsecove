"""Check published BOM examples, real local files and receiver-specific behavior."""
from pathlib import Path
import json, os, atexit
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from serve_embed import Site
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
if os.environ.get('PARSECOVE_TEST_URL'):
    BASE=os.environ['PARSECOVE_TEST_URL'].rstrip('/')
else:
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
    Thread(target=server.serve_forever,daemon=True).start();BASE=f'http://127.0.0.1:{server.server_port}'
    atexit.register(lambda:(server.shutdown(),server.server_close()))
OUT = Path('/workspace/work/parsecove-bom-guide-qa'); OUT.mkdir(exist_ok=True)
F = json.loads((ROOT / 'bom-guide-fixtures.json').read_text())
errors = []; external = []; uploads = []; layouts = []; copies = 0; downloads = 0

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path='/usr/bin/chromium', headless=True, args=['--no-sandbox'])
    context = browser.new_context(viewport={'width':1440,'height':950}, reduced_motion='reduce', permissions=['clipboard-read','clipboard-write'], accept_downloads=True)
    def guard(route):
        if route.request.url==ADS:route.fulfill(content_type='application/javascript',body='/* BOM regression: no live ads. */')
        elif route.request.url.startswith((BASE+'/', 'data:', 'blob:', 'about:')):route.continue_()
        else:external.append(route.request.url);route.abort()
    context.route('**/*',guard)
    page = context.new_page(); page.emulate_media(reduced_motion='reduce')
    page.on('pageerror', lambda e: errors.append(str(e)))
    def request(r):
        if r.url!=ADS and not r.url.startswith((BASE, 'data:', 'blob:', 'about:')): external.append(r.url)
        if r.method not in ['GET','HEAD']: uploads.append(r.url)
    page.on('request', request)
    def go(route):
        assert page.goto(BASE+'/'+route+'/').status == 200
    def downloaded(selector, expected=None):
        global downloads
        with page.expect_download() as pending: page.locator(selector).click()
        value = Path(pending.value.path()).read_bytes()
        if expected is not None: assert value == expected
        downloads += 1; return value
    def inspect_hex(value):
        go('hex-to-text'); expect(page.locator('#hex-convert')).to_be_enabled()
        page.locator('#hex-input').fill(value); page.locator('#hex-convert').click()
        return downloaded('#hex-bytes-download', bytes.fromhex(value))

    go('guides'); assert page.locator('.guide-card').count()>=12
    page.locator('.guide-card[href="/guides/utf8-bom/"]').click()
    expect(page.locator('link[rel="canonical"]')).to_have_attribute('href','https://parsecove.com/guides/utf8-bom/')
    schema = json.loads(page.locator('script[type="application/ld+json"]').text_content())
    article = next(x for x in schema['@graph'] if x['@type']=='TechArticle')
    assert article['headline']==page.locator('h1').text_content()
    assert article['datePublished']=='2026-11-30' and article['dateModified']=='2026-12-08'
    expect(page.locator('#bom-cases tbody tr')).to_have_count(8)
    values = {
        'bom-csv-original':F['csv']['original_hex'], 'bom-csv-clean':F['csv']['without_hex'],
        'bom-csv-text':json.dumps(F['csv']['text'],ensure_ascii=False),
        'bom-jsonl-original':F['jsonl']['original_hex'], 'bom-jsonl-clean':F['jsonl']['without_hex'],
        'bom-jsonl-text':F['jsonl']['text'],
    }
    for identifier, value in values.items():
        expect(page.locator('#'+identifier)).to_have_value(value)
        page.locator('[data-copy="'+identifier+'"]').click()
        assert page.evaluate('navigator.clipboard.readText()')==value
        copies += 1

    csv_bytes = inspect_hex(values['bom-csv-original'])
    go('csv-to-json'); expect(page.locator('#data-status')).to_contain_text('records'); expect(page.locator('#data-file')).to_be_enabled()
    expect(page.locator('#data-infer')).not_to_be_checked()
    page.locator('#data-file').set_input_files({'name':'bom-example.csv','mimeType':'text/csv','buffer':csv_bytes})
    expect(page.locator('#data-status')).to_contain_text('1 records')
    assert json.loads(page.locator('#data-output').input_value())==F['csv']['records']
    page.locator('#data-modes [data-mode="reverse"]').click(); page.locator('#data-convert').click()
    generated_csv = downloaded('#data-download')
    assert not generated_csv.startswith(b'\xef\xbb\xbf') and b'001' in generated_csv and '中'.encode() in generated_csv

    original = inspect_hex(values['bom-jsonl-original'])
    go('jsonl-viewer'); expect(page.locator('#jsonl-total')).to_have_text('3'); expect(page.locator('#jsonl-file')).to_be_enabled()
    page.locator('#jsonl-file').set_input_files({'name':'original.jsonl','mimeType':'text/plain','buffer':original})
    expect(page.locator('#jsonl-errors')).to_have_text('1')
    expect(page.locator('#jsonl-valid')).to_have_text('0')
    expect(page.locator('#jsonl-record-note')).to_contain_text('leading U+FEFF BOM')
    expect(page.locator('#jsonl-export')).to_be_disabled()
    cleaned = inspect_hex(values['bom-jsonl-clean'])
    assert original[3:]==cleaned
    go('jsonl-viewer'); expect(page.locator('#jsonl-total')).to_have_text('3'); expect(page.locator('#jsonl-file')).to_be_enabled()
    page.locator('#jsonl-file').set_input_files({'name':'without-signature.jsonl','mimeType':'text/plain','buffer':cleaned})
    expect(page.locator('#jsonl-errors')).to_have_text('0'); expect(page.locator('#jsonl-valid')).to_have_text('1')
    page.locator('#jsonl-export').click()
    records = json.loads(page.locator('#jsonl-output').input_value())
    assert records==F['jsonl']['records'] and records[0]['note']=='A\ufeffB'
    assert json.loads(downloaded('#jsonl-download'))==records

    for route in ['guides/utf8-bytes-characters','guides/csv-json-jsonl','encoding-tools','hex-to-text']:
        go(route)
        assert page.locator('main a[href="/guides/utf8-bom/"]').count()>0, route
    go('guides/utf8-bom')
    expect(page.locator('.hub-guide-callout a[href="/encoding-tools/"]')).to_be_visible()
    for width in [320,390,768,1024,1440]:
        page.set_viewport_size({'width':width,'height':950})
        for route in ['guides/utf8-bom','guides/utf8-bytes-characters','guides/javascript-regex-capture-groups']:
            go(route); assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,route)
            layouts.append({'width':width,'route':route})
            if route=='guides/utf8-bom' and width in [390,1440]:
                page.screenshot(path=str(OUT/f'bom-guide-{width}.png'),animations='disabled')
                page.locator('.guide-toc a[href="#bom-cases"]').click()
                assert page.locator('#bom-cases').bounding_box()['y']>=64
                page.screenshot(path=str(OUT/f'bom-cases-{width}.png'),animations='disabled')
    static = browser.new_context(java_script_enabled=False,viewport={'width':390,'height':844})
    static.route('**/*',guard);nojs = static.new_page(); nojs.goto(BASE+'/guides/utf8-bom/')
    expect(nojs.locator('#bom-cases tbody tr')).to_have_count(8)
    expect(nojs.locator('#bom-csv-original')).to_have_value(values['bom-csv-original'])
    assert nojs.evaluate('document.documentElement.scrollWidth<=innerWidth')
    static.close(); context.close(); browser.close()

assert not errors and not external and not uploads,(errors,external,uploads)
report={'static_boundary_cases':8,'clipboard_checks':copies,'downloads':downloads,'CSV_BOM_file_preserves_ID_and_Unicode':'passed','generated_CSV_has_no_added_BOM':'passed','JSONL_original_signature_rejected_export_blocked':'passed','JSONL_one_prefix_removed_payload_UFEFF_preserved':'passed','guide_tool_collection_links':'passed','canonical_Schema_and_dates':'passed','responsive_layouts':len(layouts),'no_JS_content':'passed','page_errors':errors,'external_requests':external,'input_upload_requests':uploads}
(OUT/'browser-report.json').write_text(json.dumps(report,indent=2)); print(json.dumps(report))
