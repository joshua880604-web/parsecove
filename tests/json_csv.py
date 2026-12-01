"""Verify source-aware JSON to CSV controls and exact local exports with ads mocked."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
from playwright.sync_api import sync_playwright, expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-json-csv-2026-12-01');OUT.mkdir(exist_ok=True)
CASE=json.loads((ROOT/'json-csv-case.json').read_text())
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
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'])
        ctx.route('**/*',guard);page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:mutations.append(r.url) if r.method not in ['GET','HEAD'] else None)
        page.goto(base+'/csv-to-json/');expect(page.locator('#json-csv-example')).to_be_enabled()
        expect(page.locator('#json-csv-options')).to_be_hidden()
        page.locator('#json-csv-example').click();expect(page.locator('#data-error')).to_be_hidden()
        expect(page.locator('#data-output')).to_have_value(CASE['expected'])
        expect(page.locator('#data-nested-option')).to_be_hidden()
        assert copy_output(page)==CASE['expected']
        with page.expect_download() as d:page.locator('#data-download').click()
        d.value.save_as(OUT/'selected.csv');assert (OUT/'selected.csv').read_bytes()==CASE['expected'].encode()
        page.locator('#data-headers').uncheck();expect(page.locator('#data-output')).to_have_value('');convert(page)
        assert output(page)==CASE['expected'].split('\n',1)[1]
        page.locator('#data-headers').check();page.locator('#data-newline').select_option('crlf');convert(page)
        assert copy_output(page)==CASE['expected'].replace('\n','\r\n')
        with page.expect_download() as d:page.locator('#data-download').click()
        d.value.save_as(OUT/'selected-crlf.csv')
        assert (OUT/'selected-crlf.csv').read_bytes()==CASE['expected'].replace('\n','\r\n').encode()
        page.locator('#json-csv-paths').fill('/id\n/customer/name');page.locator('#json-csv-headers').fill('record\nname')
        expect(page.locator('#data-download')).to_be_disabled();convert(page)
        assert output(page).startswith('"record","name"\n"9007199254740993","Ada"')
        page.locator('#json-csv-paths').fill('/absent\n/customer/name');convert(page)
        expect(page.locator('#data-error')).to_contain_text('not found in any record')
        expect(page.locator('[data-copy="data-copy"]')).to_be_disabled()
        page.locator('#json-csv-headers').fill('one');convert(page)
        expect(page.locator('#data-error')).to_contain_text('one custom header per')
        page.locator('#json-csv-example').click();page.locator('#json-csv-discover-flat').click()
        expect(page.locator('#data-output')).to_have_value('')
        paths=[json.loads(line) for line in page.locator('#json-csv-paths').input_value().splitlines()]
        assert paths==['/id','/customer/name','/items','/amount','/internal']
        convert(page);assert output(page).startswith('"/id","/customer/name","/items","/amount","/internal"')
        assert '[{""sku"":""A-1"",""qty"":2}]' in output(page)
        page.locator('#json-csv-discover-top').click();convert(page)
        assert output(page).startswith('"id","customer","items","amount","internal"')
        page.locator('#json-csv-mode').select_option('flatten');convert(page)
        assert output(page).startswith('"/id","/customer/name","/items","/amount","/internal"')
        page.locator('#json-csv-mode').select_option('top');page.locator('#data-nested').uncheck();convert(page)
        expect(page.locator('#data-error')).to_contain_text('Nested')
        page.locator('#data-nested').check();convert(page);expect(page.locator('#data-error')).to_be_hidden()
        assert '9007199254740993' in output(page) and '1e+500' in output(page) and '"-0"' in output(page)
        page.locator('#json-csv-mode').select_option('selected')
        page.locator('#json-csv-paths').fill('/a');page.locator('#json-csv-headers').fill('a')
        page.locator('#data-input').fill('[{"a":null},{},{"a":""}]');convert(page)
        assert output(page)=='"a"\n""\n""\n""'
        expect(page.locator('#data-status')).to_contain_text('1 null and 1 missing')
        page.locator('#data-input').fill('[{"a":1,"bad":1,"bad":2}]');convert(page)
        expect(page.locator('#data-error')).to_contain_text('Duplicate')
        page.locator('#data-input').fill('[{"a":1},null]');convert(page)
        expect(page.locator('#data-error')).to_contain_text('object records')
        page.locator('#json-csv-example').click()
        page.locator('#json-csv-paths').fill('/id\n/amount');page.locator('#json-csv-headers').fill("=x\n'=x");convert(page)
        expect(page.locator('#data-error')).to_contain_text('duplicate CSV headers')
        page.locator('#data-protect').uncheck();convert(page);expect(page.locator('#data-error')).to_be_hidden()
        page.locator('#json-csv-example').click()
        page.evaluate("""()=>{File.prototype.arrayBuffer=function(){return new Promise(resolve=>window.releaseJSONCSV=()=>resolve(new TextEncoder().encode('[{"stale":1}]').buffer))}}""")
        page.locator('#data-file').set_input_files({'name':'late.json','mimeType':'application/json','buffer':b'[{"stale":1}]'})
        page.locator('#json-csv-headers').fill('name\nid\nsku\namount');page.evaluate('window.releaseJSONCSV()')
        expect(page.locator('#data-input')).to_have_value(CASE['input'])
        expect(page.locator('#data-output')).to_have_value('')
        expect(page.locator('#data-file-note')).to_contain_text('cancelled');convert(page)
        assert output(page).startswith('"name","id","sku","amount"')
        malicious='<img src=x onerror=window.badJSONCSV=true>'
        page.locator('#data-input').fill(json.dumps([{malicious:'safe'}]))
        page.locator('#json-csv-discover-top').click();convert(page)
        assert malicious in output(page) and not page.evaluate('window.badJSONCSV===true')
        assert page.locator('#json-csv-options img').count()==0
        page.locator('#data-input').fill('[]');convert(page);assert output(page)==''
        page.locator('#csv-column-example').click();expect(page.locator('#json-csv-options')).to_be_hidden()
        assert json.loads(output(page))[0]['customer']['id']=='001'
        page.locator('#data-modes [data-mode="reverse"]').click();page.locator('#data-nested').check();convert(page)
        assert '"customer"' in output(page)
        for id in ['json-csv-case-input','json-csv-case-expected','json-csv-case-paths','json-csv-case-headers']:
            page.locator(f'[data-copy="{id}"]').click()
            assert page.evaluate('navigator.clipboard.readText()')==page.locator('#'+id).text_content()
        page.locator('.share-trigger').click()
        expect(page.locator('#share-url')).to_have_value('https://parsecove.com/csv-to-json/')
        page.keyboard.press('Escape')
        widths=[]
        for width in [320,390,768,1440]:
            page.set_viewport_size({'width':width,'height':1000});page.goto(base+'/csv-to-json/')
            page.locator('#json-csv-example').click();page.wait_for_timeout(350)
            size=page.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth})')
            assert size['scroll']<=size['width']+1,(width,size)
            page.locator('#json-csv-options').scroll_into_view_if_needed()
            page.screenshot(path=str(OUT/f'json-csv-{width}.png'));widths.append({'width':width,'documentWidth':size['scroll']})
        static=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':900})
        static.route('**/*',guard);nojs=static.new_page();nojs.goto(base+'/csv-to-json/')
        assert nojs.locator('#json-csv-case-input').text_content()==CASE['input']
        assert nojs.locator('#json-csv-case-expected').text_content()==CASE['expected']
        expect(nojs.locator('#json-csv-example')).to_be_disabled()
        assert page.evaluate('localStorage.length')==0
        static.close();ctx.close();browser.close()
    assert not errors,errors
    assert not external,external
    assert not mutations,mutations
    report={'status':'passed','checks':['exact source-number CSV/CRLF exports','selection/order/headers','missing/null counts','validation and path errors','complete discovery','object flattening','protection collisions','file revision guards','HTML text safety','empty arrays','forward/reverse handoff','case copying','private sharing','no-JS content'],'responsive':widths,'pageErrors':errors,'externalRequests':external,'mutationRequests':mutations}
    (OUT/'browser-report.json').write_text(json.dumps(report,indent=2))
    print(json.dumps({'status':'passed','report':str(OUT/'browser-report.json')}))
finally:
    server.shutdown();server.server_close()
