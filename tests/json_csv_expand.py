"""Exercise one-array expansion, policies, provenance and local export bytes with ads mocked."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import csv,io,json
from playwright.sync_api import sync_playwright, expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-json-csv-expand-2026-12-01');OUT.mkdir(exist_ok=True)
CASE=json.loads((ROOT/'json-csv-expand-case.json').read_text())
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors,external,mutations=[],[],[]
def guard(route):
    url=route.request.url
    if url==ADS:route.fulfill(content_type='application/javascript',body='/* mocked */',headers={'Access-Control-Allow-Origin':'*'})
    elif url.startswith((base+'/', 'data:', 'blob:')):route.continue_()
    else:external.append(url);route.abort()
def convert(page):page.locator('#data-convert').click()
def output(page):return page.locator('#data-output').input_value()
def copy_output(page):
    page.locator('[data-copy="data-copy"]').click()
    return page.evaluate('navigator.clipboard.readText()')
def simple_columns(page):
    for id,value in [('parent-paths','/id'),('parent-headers','id'),('item-paths','""'),('item-headers','value')]:
        page.locator('#json-csv-'+id).fill(value)
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'])
        ctx.route('**/*',guard);page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:mutations.append(r.url) if r.method not in ['GET','HEAD'] else None)
        page.goto(base+'/csv-to-json/');expect(page.locator('#json-csv-expand-example')).to_be_enabled()
        expect(page.locator('#json-csv-options')).to_be_hidden()
        page.locator('#json-csv-expand-example').click()
        expect(page.locator('#data-error')).to_be_hidden();expect(page.locator('#data-output')).to_have_value(CASE['expected'])
        expect(page.locator('#json-csv-expansion-result')).to_contain_text('3 parents → 4 CSV rows: 2 actual items, 2 blank item rows kept, 0 parents skipped')
        expect(page.locator('#json-csv-selection')).to_be_hidden()
        assert copy_output(page)==CASE['expected']
        with page.expect_download() as d:page.locator('#data-download').click()
        d.value.save_as(OUT/'order-items.csv');assert (OUT/'order-items.csv').read_bytes()==CASE['expected'].encode()
        page.locator('#data-newline').select_option('crlf');convert(page)
        assert copy_output(page)==CASE['expected'].replace('\n','\r\n')
        with page.expect_download() as d:page.locator('#data-download').click()
        d.value.save_as(OUT/'order-items-crlf.csv');assert (OUT/'order-items-crlf.csv').read_bytes()==CASE['expected'].replace('\n','\r\n').encode()
        page.locator('#data-headers').uncheck();convert(page)
        assert output(page)==CASE['expected'].split('\n',1)[1]
        # Policy changes immediately clear current output/counters and never renumber source positions.
        page.locator('#json-csv-empty-array').select_option('skip')
        expect(page.locator('#data-output')).to_have_value('');expect(page.locator('#json-csv-expansion-result')).to_be_hidden()
        expect(page.locator('#data-download')).to_be_disabled()
        page.locator('#json-csv-absent-array').select_option('skip');convert(page)
        rows=list(csv.reader(io.StringIO(output(page))));assert len(rows)==2 and rows[0][:2]==['1','0']
        expect(page.locator('#json-csv-expansion-result')).to_contain_text('2 parents skipped')
        page.locator('#json-csv-absent-array').select_option('error');convert(page)
        expect(page.locator('#data-error')).to_contain_text('record 3: missing');expect(page.locator('[data-copy="data-copy"]')).to_be_disabled()
        page.locator('#json-csv-empty-array').select_option('error');convert(page)
        expect(page.locator('#data-error')).to_contain_text('record 2: empty')
        page.locator('#json-csv-expand-example').click();simple_columns(page)
        page.locator('#data-input').fill('[{"id":"p","items":[null,-0,1e+500,"=SUM(1,2)",[1,2]]}]');convert(page)
        rows=list(csv.reader(io.StringIO(output(page))))
        assert len(rows)==6 and [row[1] for row in rows[1:]]==['0','1','2','3','4']
        assert [row[-1] for row in rows[1:]]==['','-0','1e+500',"'=SUM(1,2)",'[1,2]']
        expect(page.locator('#json-csv-expansion-result')).to_contain_text('5 actual items, 0 blank item rows')
        # Empty rows are disclosed as unverified item paths, while real-item typos block export.
        page.locator('#data-input').fill('[{"id":"p","items":[]}]');page.locator('#json-csv-item-paths').fill('/typo');convert(page)
        expect(page.locator('#json-csv-expansion-result')).to_contain_text('No actual items were available')
        page.locator('#data-input').fill('[{"id":"p","items":[{"sku":"x"}]}]');convert(page)
        expect(page.locator('#data-error')).to_contain_text('selected item pointer')
        page.locator('#data-input').fill('[{"id":"p","items":{"sku":"x"}}]');page.locator('#json-csv-absent-array').select_option('skip');convert(page)
        expect(page.locator('#data-error')).to_contain_text('not an array')
        page.locator('#json-csv-item-paths').fill('""');page.locator('#json-csv-parent-headers').fill('source_record');convert(page)
        expect(page.locator('#data-error')).to_contain_text('reserved')
        # Expansion output budgets block all copy/download, even for a modest source document.
        page.locator('#json-csv-parent-headers').fill('id')
        page.locator('#data-input').fill(json.dumps([{'id':'x'*100000,'items':[0]*31}]))
        convert(page);expect(page.locator('#data-error')).to_contain_text('3,000,000')
        expect(page.locator('#data-output')).to_have_value('');expect(page.locator('#data-download')).to_be_disabled()
        # Full-source strict validation remains active even for skipped parent arrays.
        page.locator('#data-input').fill('[{"id":1,"items":[],"bad":1,"bad":2}]');convert(page)
        expect(page.locator('#data-error')).to_contain_text('Duplicate')
        # Escaped array keys, safe literal text and an asynchronous file cancellation.
        malicious='<img src=x onerror=window.badExpand=true>'
        page.locator('#data-input').fill(json.dumps([{'id':malicious,'a/b':[1]}]))
        page.locator('#json-csv-array-path').fill('/a~1b');convert(page)
        assert malicious in output(page) and not page.evaluate('window.badExpand===true')
        assert page.locator('#json-csv-expansion img').count()==0
        page.locator('#json-csv-expand-example').click()
        page.evaluate("""()=>{File.prototype.arrayBuffer=function(){return new Promise(resolve=>window.releaseExpansionFile=()=>resolve(new TextEncoder().encode('[{"stale":1}]').buffer))}}""")
        page.locator('#data-file').set_input_files({'name':'late.json','mimeType':'application/json','buffer':b'[{"stale":1}]'})
        page.locator('#json-csv-empty-array').select_option('skip');page.evaluate('window.releaseExpansionFile()')
        expect(page.locator('#data-input')).to_have_value(CASE['input']);expect(page.locator('#data-file-note')).to_contain_text('cancelled')
        expect(page.locator('#data-output')).to_have_value('');convert(page)
        expect(page.locator('#json-csv-expansion-result')).to_contain_text('1 parents skipped')
        # Existing selected-pointer and forward-column workflows stay separate.
        page.locator('#json-csv-example').click();expect(page.locator('#json-csv-expansion')).to_be_hidden()
        assert output(page).startswith('"customer","record_id"')
        page.locator('#csv-column-example').click();expect(page.locator('#json-csv-options')).to_be_hidden()
        assert json.loads(output(page))[0]['customer']['id']=='001'
        for id in ['json-csv-expand-input','json-csv-expand-expected','json-csv-expand-counts']:
            page.locator(f'[data-copy="{id}"]').click()
            assert page.evaluate('navigator.clipboard.readText()')==page.locator('#'+id).text_content()
        page.locator('.share-trigger').click();expect(page.locator('#share-url')).to_have_value('https://parsecove.com/csv-to-json/')
        page.keyboard.press('Escape')
        widths=[]
        for width in [320,390,768,1440]:
            page.set_viewport_size({'width':width,'height':1000});page.goto(base+'/csv-to-json/')
            page.locator('#json-csv-expand-example').click();page.wait_for_timeout(350)
            size=page.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth})')
            assert size['scroll']<=size['width']+1,(width,size)
            page.locator('#json-csv-expansion').scroll_into_view_if_needed()
            page.screenshot(path=str(OUT/f'array-expansion-{width}.png'));widths.append({'width':width,'documentWidth':size['scroll']})
        static=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':900})
        static.route('**/*',guard);nojs=static.new_page();nojs.goto(base+'/csv-to-json/')
        assert nojs.locator('#json-csv-expand-input').text_content()==CASE['input']
        assert nojs.locator('#json-csv-expand-expected').text_content()==CASE['expected']
        expect(nojs.locator('#json-csv-expand-example')).to_be_disabled()
        assert page.evaluate('localStorage.length')==0
        static.close();ctx.close();browser.close()
    assert not errors,errors
    assert not external,external
    assert not mutations,mutations
    report={'status':'passed','checks':['exact LF/CRLF downloads','parent/item provenance','keep/skip/error policies','scalar/null items','unverified item paths','non-array and wrong-path errors','reserved headers','no partial export on budget failure','full-source validation','HTML text safety','late file guards','existing CSV workflows','exact static case copying','private sharing','no-JS content'],'responsive':widths,'pageErrors':errors,'externalRequests':external,'mutationRequests':mutations}
    (OUT/'browser-report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({'status':'passed','report':str(OUT/'browser-report.json')}))
finally:
    server.shutdown();server.server_close()
