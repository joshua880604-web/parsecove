"""Indexed file reader: real workers, full-size files, cancellation and exact exports."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import csv,hashlib,io,json,re,time
from playwright.sync_api import sync_playwright,expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1];OUT=Path('/workspace/work/parsecove-jsonl-files-2026-12-01');OUT.mkdir(exist_ok=True)
CASE=json.loads((ROOT/'jsonl-file-case.json').read_text());ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors=[];external=[];uploads=[]
def guard(route):
    if route.request.url==ADS:route.fulfill(content_type='application/javascript',body='/* mock; no advertising traffic */',headers={'Access-Control-Allow-Origin':'*'})
    elif route.request.url.startswith((base+'/', 'data:', 'blob:')):route.continue_()
    else:external.append(route.request.url);route.abort()
def file(page,data,name='records.jsonl'):
    page.locator('#jf-file').set_input_files({'name':name,'mimeType':'application/x-ndjson','buffer':data})
def download(page,name):
    with page.expect_download(timeout=120000) as event:page.locator('#jf-download').click()
    path=OUT/name;event.value.save_as(path);return path
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write']);ctx.route('**/*',guard)
        page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:uploads.append(r.url) if r.method not in ['GET','HEAD'] else None)
        page.goto(base+'/jsonl-viewer/');expect(page.locator('#jsonl-total')).to_have_text('3');page.locator('#jsonl-show-file').click();expect(page.locator('#jsonl-file-workflow')).to_be_visible();expect(page.locator('#jsonl-text-workflow')).to_be_hidden()
        page.locator('#jf-example').click();expect(page.locator('#jf-total')).to_have_text('4');expect(page.locator('#jf-errors')).to_have_text('2');expect(page.locator('#jf-export')).to_be_disabled()
        page.locator('#jf-filter').select_option('valid');expect(page.locator('#jf-rows tr')).to_have_count(2);expect(page.locator('#jf-errors')).to_have_text('2')
        page.locator('#jf-jump').fill('4');page.locator('#jf-go').click();expect(page.locator('#jf-selected')).to_contain_text('Record 4 · source line 4');expect(page.locator('#jf-filter')).to_have_value('all')
        page.locator('[data-copy="jf-record-copy"]').click();assert page.evaluate('navigator.clipboard.readText()')==CASE['expected']['lastSource']
        page.locator('#jf-errors-download').click();expect(page.locator('#jf-download')).to_be_enabled();path=download(page,'diagnostics.jsonl');reports=[json.loads(line) for line in path.read_text().splitlines()];assert [r['record'] for r in reports]==[2,3]
        assert reports[0]['startByte']==CASE['expected']['ranges'][1]['startByte'] and reports[0]['column']==7
        for id,key in [('jf-case-input','input')]:
            page.locator('[data-copy="'+id+'"]').click();assert page.evaluate('navigator.clipboard.readText()')==CASE[key]
        file(page,CASE['validInput'].encode());expect(page.locator('#jf-total')).to_have_text('2');expect(page.locator('#jf-export')).to_be_enabled();page.locator('#jsonl-show-csv').click();expect(page.locator('#jf-format')).to_have_value('csv')
        page.locator('#jf-csv-columns').select_option('flatten');page.locator('#jf-csv-ending').select_option('lf');page.locator('#jf-export').click();expect(page.locator('#jf-download')).to_be_enabled();assert download(page,'exact.csv').read_bytes()==CASE['expectedCsv'].encode()
        page.locator('#jf-csv-ending').select_option('crlf');expect(page.locator('#jf-download')).to_be_disabled();page.locator('#jf-export').click();expect(page.locator('#jf-download')).to_be_enabled();assert download(page,'exact-crlf.csv').read_bytes()==CASE['expectedCsv'].replace('\n','\r\n').encode()
        file(page,CASE['validInput'].replace('\n','\r\n').encode(),'crlf.jsonl');expect(page.locator('#jf-total')).to_have_text('2');expect(page.locator('#jf-cancel')).to_be_disabled();page.locator('[data-copy="jf-record-copy"]').click();assert page.evaluate('navigator.clipboard.readText()')==CASE['validInput'].split('\n')[0]+'\r'
        # A file beyond both the editable byte and record budgets remains browsable.
        lines=[json.dumps({'id':str(i).zfill(5),'big':9007199254740993,'owner':'林😀','pad':'x'*140},ensure_ascii=False,separators=(',',':')) for i in range(15000)];raw=('\n'.join(lines)+'\n').encode();assert len(raw)>2000000
        page.evaluate('window.fileTicks=0;window.fileClock=setInterval(()=>window.fileTicks++,10)');started=time.perf_counter();file(page,raw,'unicode-large.jsonl');expect(page.locator('#jf-total')).to_have_text('15,000',timeout=60000);expect(page.locator('#jf-cancel')).to_be_disabled();elapsed=time.perf_counter()-started;ticks=page.evaluate('clearInterval(window.fileClock);window.fileTicks');assert ticks>=5
        assert len(page.locator('#jsonl-input').input_value())<1000 and page.locator('#jf-rows tr').count()==25
        page.locator('#jf-jump').fill('14999');page.locator('#jf-go').click();expect(page.locator('#jf-selected')).to_contain_text('Record 14999');page.locator('[data-copy="jf-record-copy"]').click();assert page.evaluate('navigator.clipboard.readText()')==lines[14998]
        page.locator('#jf-format').select_option('jsonl');page.locator('#jf-export').click();expect(page.locator('#jf-download')).to_be_enabled(timeout=60000);expect(page.locator('#jf-export-note')).to_contain_text('first 20,000');assert len(page.locator('#jf-output').input_value())<=20000
        assert download(page,'large-exact.jsonl').read_bytes()==raw
        page.locator('#jf-format').select_option('array');page.locator('#jf-export').click();expect(page.locator('#jf-download')).to_be_enabled(timeout=60000);assert download(page,'large-array.json').read_bytes()==('['+','.join(lines)+']\n').encode()
        page.locator('#jf-format').select_option('csv');page.locator('#jf-csv-columns').select_option('top');page.locator('#jf-export').click();expect(page.locator('#jf-download')).to_be_enabled(timeout=60000);path=download(page,'large.csv');rows=list(csv.reader(io.StringIO(path.read_text(),newline='')));assert len(rows)==15001 and rows[0]==['id','big','owner','pad'] and rows[-1][0]=='14999' and rows[-1][1]=='9007199254740993'
        # Exactly 50,000,000 bytes / 100,000 records: the advertised boundary is exercised.
        prefix='{"i":0,"pad":"';suffix='"}\n';record=(prefix+'x'*(500-len(prefix)-len(suffix))+suffix).encode();assert len(record)==500
        boundary=OUT/'boundary-input.jsonl';boundary.write_bytes(record*100000);started=time.perf_counter();page.locator('#jf-file').set_input_files(boundary);expect(page.locator('#jf-total')).to_have_text('100,000',timeout=120000);expect(page.locator('#jf-cancel')).to_be_disabled();boundary_elapsed=time.perf_counter()-started
        page.locator('#jf-search').fill('pad');page.locator('#jf-search-run').click();expect(page.locator('#jf-search-status')).to_contain_text('100,000 of 100,000 source records match',timeout=120000);expect(page.locator('#jf-cancel')).to_be_disabled()
        page.locator('#jf-search').fill('no-such-source-text');page.locator('#jf-search-run').click();expect(page.locator('#jf-search-status')).to_contain_text('0 of 100,000 source records match',timeout=120000);expect(page.locator('#jf-rows button')).to_have_count(0)
        page.locator('#jf-jump').fill('100000');page.locator('#jf-go').click();expect(page.locator('#jf-selected')).to_contain_text('Record 100000')
        page.locator('#jf-format').select_option('jsonl');page.locator('#jf-export').click();expect(page.locator('#jf-download')).to_be_enabled(timeout=120000);large_path=download(page,'boundary-output.jsonl');assert large_path.stat().st_size==50000000 and hashlib.sha256(large_path.read_bytes()).digest()==hashlib.sha256(boundary.read_bytes()).digest();large_path.unlink()
        page.locator('#jf-format').select_option('array');page.locator('#jf-export').click();expect(page.locator('#jf-error')).to_contain_text('Export exceeds 50 MB',timeout=120000);expect(page.locator('#jf-download')).to_be_disabled();expect(page.locator('#jf-total')).to_have_text('100,000')
        # Cancellation preserves a complete index for exports and releases incomplete scans.
        page.locator('#jf-format').select_option('csv');page.locator('#jf-export').click();expect(page.locator('#jf-cancel')).to_be_enabled();page.locator('#jf-cancel').click();expect(page.locator('#jf-export-note')).to_contain_text('cancelled');expect(page.locator('#jf-download')).to_be_disabled();page.locator('#jf-jump').fill('99999');page.locator('#jf-go').click();expect(page.locator('#jf-selected')).to_contain_text('Record 99999')
        page.locator('#jf-file').set_input_files(boundary);expect(page.locator('#jf-cancel')).to_be_enabled();page.locator('#jf-cancel').click();expect(page.locator('#jf-status')).to_contain_text('Inspection cancelled');expect(page.locator('#jf-total')).to_have_text('—')
        file(page,b'1\n2\n');expect(page.locator('#jf-total')).to_have_text('2');expect(page.locator('#jf-cancel')).to_be_disabled();boundary.unlink()
        file(page,b'\xc3(\n1\n','invalid-utf8.jsonl');expect(page.locator('#jf-errors')).to_have_text('1');expect(page.locator('#jf-record-note')).to_contain_text('UTF-8');expect(page.locator('[data-copy="jf-record-copy"]')).to_be_disabled()
        file(page,b'{"html":"<img src=https://example.com/x onerror=window.badFile=true>"}\n','literal.jsonl');expect(page.locator('#jf-valid')).to_have_text('1');assert not page.evaluate('window.badFile===true')
        page.locator('.share-trigger').click();expect(page.locator('#share-url')).to_have_value('https://parsecove.com/jsonl-viewer/');page.locator('#share-close').click();assert page.evaluate('localStorage.length===0 && sessionStorage.length===0')
        for width in [320,390,768,1440]:
            page.set_viewport_size({'width':width,'height':1000});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
            if width in [390,1440]:
                page.evaluate("Promise.all(document.querySelector('#sidebar').getAnimations().map(animation=>animation.finished))")
                page.locator('#jf-status').scroll_into_view_if_needed();page.screenshot(path=str(OUT/f'indexed-{width}.png'))
        failed=ctx.new_page();failed.route(re.compile(r'/jsonl-file-worker\.js$'),lambda route:route.abort());failed.goto(base+'/jsonl-viewer/');failed.locator('#jsonl-show-file').click();failed.locator('#jf-example').click();expect(failed.locator('#jf-error')).to_contain_text('background reader failed');failed.locator('[data-jsonl-workflow="text"]').click();expect(failed.locator('#jsonl-total')).to_have_text('3');failed.close()
        linked=ctx.new_page();linked.goto(base+'/jsonl-viewer/#jsonl-file-workflow');expect(linked.locator('#jsonl-file-workflow')).to_be_visible();expect(linked.locator('#jsonl-text-workflow')).to_be_hidden();linked.close()
        static=browser.new_context(java_script_enabled=False);static.route('**/*',guard);nojs=static.new_page();nojs.goto(base+'/jsonl-viewer/');assert nojs.locator('#jf-case-input').text_content()==CASE['input'];expect(nojs.locator('#jsonl-show-file')).to_be_disabled();static.close()
        ctx.close();browser.close()
finally:server.shutdown();server.server_close()
assert not errors and not external and not uploads,(errors,external,uploads)
report={'unicode_file_bytes':len(raw),'unicode_file_records':15000,'unicode_fixture_seconds':round(elapsed,3),'main_thread_timer_ticks':ticks,'boundary_file_bytes':50000000,'boundary_records':100000,'boundary_fixture_seconds':round(boundary_elapsed,3),'exact_JSONL_JSON_CSV_exports':'passed','UTF8_and_error_report_byte_ranges':'passed','index_and_export_cancellation':'passed','output_budget_without_partial_download':'passed','worker_failure_text_mode_fallback':'passed','responsive_widths':[320,390,768,1440],'readable_static_case_and_clean_sharing':'passed','live_advertising_requests':0,'page_errors':errors,'unexpected_external_requests':external,'input_uploads':uploads,'performance_scope':'Fixture timings on this local environment are not a cross-site benchmark or a guarantee for every device.'}
(OUT/'browser-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
