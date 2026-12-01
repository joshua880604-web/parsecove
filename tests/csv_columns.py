"""Exercise selected-column contracts, local exports and stale settings without live ads."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
from playwright.sync_api import sync_playwright, expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-csv-columns-2026-12-01');OUT.mkdir(exist_ok=True)
CASE=json.loads((ROOT/'csv-column-case.json').read_text())
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors,external,mutations=[],[],[]
def guard(route):
    url=route.request.url
    if url==ADS:route.fulfill(content_type='application/javascript',body='/* mocked */',headers={'Access-Control-Allow-Origin':'*'})
    elif url.startswith((base+'/', 'data:', 'blob:')):route.continue_()
    else:external.append(url);route.abort()
def column(page,index,key):return page.locator(f'[data-csv-column="{index}"] [data-column-rule="{key}"]')
def convert(page):page.locator('#data-convert').click()
def result(page):return json.loads(page.locator('#data-output').input_value())
def copy_output(page):
    page.locator('[data-copy="data-copy"]').click()
    return page.evaluate('navigator.clipboard.readText()')
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'])
        ctx.route('**/*',guard);page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:mutations.append(r.url) if r.method not in ['GET','HEAD'] else None)
        page.goto(base+'/csv-to-json/')
        expect(page.locator('#csv-column-example')).to_be_enabled()
        assert result(page)[0]=={'id':'001','name':'Ada','active':'true'}
        page.locator('#csv-column-example').click();expect(page.locator('#data-error')).to_be_hidden()
        expect(page.locator('#data-output')).to_have_value(CASE['expectedOutput'])
        assert column(page,1,'target').input_value()=='customer/id'
        expect(column(page,5,'include')).not_to_be_checked();expect(column(page,5,'type')).to_be_disabled()
        assert page.locator('#data-mapping-rows tr').count()==4
        assert copy_output(page)==CASE['expectedOutput']
        with page.expect_download() as d:page.locator('#data-download').click()
        d.value.save_as(OUT/'typed-records.json');assert (OUT/'typed-records.json').read_bytes()==CASE['expectedOutput'].encode()
        # One-column changes invalidate all stale copy/download and mapping data.
        column(page,3,'empty').select_option('string');expect(page.locator('#data-output')).to_have_value('')
        expect(page.locator('#data-download')).to_be_disabled();expect(page.locator('#data-mapping-preview')).to_be_hidden()
        convert(page);assert result(page)[1]['score']==''
        column(page,3,'empty').select_option('error');convert(page)
        expect(page.locator('#data-error')).to_contain_text('CSV record 3, column 3: Empty cell')
        expect(page.locator('[data-copy="data-copy"]')).to_be_disabled()
        column(page,3,'empty').select_option('null');convert(page);assert result(page)==CASE['expected']
        # Changed source headers cannot silently apply a positional rule to another field.
        changed=CASE['input'].replace('source_id,','customer_id,',1)
        page.locator('#data-input').fill(changed);convert(page)
        expect(page.locator('#data-error')).to_contain_text('headers or column count changed')
        page.locator('#csv-columns-load').click();expect(page.locator('#data-output')).to_have_value('')
        assert column(page,1,'target').input_value()=='customer_id'
        convert(page);assert result(page)[0]['customer_id']=='001'
        # JSON and booleans are opt-in; invalid cells show original record/column positions.
        page.locator('#csv-column-example').click()
        page.locator('#data-input').fill(CASE['input'].replace('001,true,12.50','001,TRUE,12.50'))
        convert(page);expect(page.locator('#data-error')).to_contain_text('record 2, column 2')
        page.locator('#data-input').fill(CASE['input'].replace('12.50','1.0000000000000001'))
        convert(page);expect(page.locator('#data-error')).to_contain_text('lose precision')
        column(page,3,'type').select_option('string');convert(page);assert result(page)[0]['score']=='1.0000000000000001'
        # Selected columns can use literal targets; unsafe HTML remains source text.
        page.locator('#csv-column-example').click();column(page,1,'target').fill('profile')
        convert(page);expect(page.locator('#data-error')).to_contain_text('duplicate targets')
        column(page,4,'include').uncheck();convert(page);expect(page.locator('#data-error')).to_be_hidden()
        for index in [1,2,3]:column(page,index,'include').uncheck()
        convert(page);expect(page.locator('#data-error')).to_contain_text('at least one')
        page.locator('#csv-columns-reset').click();page.locator('#data-header-mode').select_option('flat')
        malicious='<img src=x onerror=window.badCSV=true>'
        page.locator('#data-input').fill(malicious+',b\nsafe,2');page.locator('#csv-columns-load').click()
        assert page.locator('#csv-columns-rows img').count()==0 and not page.evaluate('window.badCSV===true')
        column(page,1,'target').fill('__proto__');column(page,2,'include').uncheck();convert(page)
        assert result(page)==[{'__proto__':'safe'}]
        # Headerless selection compacts columns; the disabled targets are never interpreted.
        page.locator('#csv-columns-reset').click();page.locator('#data-headers').uncheck()
        page.locator('#data-input').fill('001,true,3');page.locator('#csv-columns-load').click()
        expect(column(page,1,'target')).to_be_disabled();column(page,2,'include').uncheck();column(page,3,'type').select_option('number')
        convert(page);assert result(page)==[['001',3]]
        # JSONL uses the same successful typed records and exact final LF.
        page.locator('#csv-column-example').click();page.locator('#data-csv-format').select_option('jsonl');convert(page)
        lines=''.join(json.dumps(row,separators=(',',':'))+'\n' for row in CASE['expected'])
        assert copy_output(page)==lines
        with page.expect_download() as d:page.locator('#data-download').click()
        d.value.save_as(OUT/'typed-records.jsonl');assert (OUT/'typed-records.jsonl').read_bytes()==lines.encode()
        page.locator('#data-modes [data-mode="reverse"]').click();expect(page.locator('#csv-columns-wrap')).to_be_hidden()
        page.locator('#data-nested').check();convert(page);expect(page.locator('#data-error')).to_be_hidden()
        assert '"enabled"' in page.locator('#data-output').input_value()
        # A delayed local read cannot override a later change to column controls.
        page.locator('#csv-column-example').click()
        page.evaluate('''()=>{File.prototype.arrayBuffer=function(){return new Promise(resolve=>window.releaseCSV=()=>resolve(new TextEncoder().encode('a,b\\nstale,1').buffer))}}''')
        page.locator('#data-file').set_input_files({'name':'late.csv','mimeType':'text/csv','buffer':b'a,b\nstale,1'})
        column(page,1,'target').fill('account/id');page.evaluate('window.releaseCSV()')
        expect(page.locator('#data-input')).to_have_value(CASE['input']);expect(page.locator('#data-output')).to_have_value('')
        expect(page.locator('#data-file-note')).to_contain_text('cancelled')
        convert(page);assert result(page)[0]['account']['id']=='001'
        for id in ['csv-column-case-input','csv-column-case-expected']:
            page.locator(f'[data-copy="{id}"]').click();assert page.evaluate('navigator.clipboard.readText()')==page.locator('#'+id).text_content()
        page.locator('.share-trigger').click();expect(page.locator('#share-url')).to_have_value('https://parsecove.com/csv-to-json/')
        page.keyboard.press('Escape')
        widths=[]
        for width in [320,390,768,1440]:
            page.set_viewport_size({'width':width,'height':1000});page.goto(base+'/csv-to-json/');page.locator('#csv-column-example').click();page.wait_for_timeout(350)
            size=page.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth})');assert size['scroll']<=size['width']+1,(width,size)
            page.locator('#csv-columns-wrap').scroll_into_view_if_needed();page.screenshot(path=str(OUT/f'column-controls-{width}.png'))
            widths.append({'width':width,'documentWidth':size['scroll']})
        static=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':900});static.route('**/*',guard)
        nojs=static.new_page();nojs.goto(base+'/csv-to-json/')
        assert nojs.locator('#csv-column-case-input').text_content()==CASE['input']
        assert nojs.locator('#csv-column-case-expected').text_content()==CASE['expectedOutput']
        nojs.locator('#csv-columns-wrap summary').click();expect(nojs.locator('#csv-columns-load')).to_be_disabled()
        assert page.evaluate('localStorage.length')==0
        static.close();ctx.close();browser.close()
    assert not errors,errors
    assert not external,external
    assert not mutations,mutations
    report={'status':'passed','checks':['typed nested case','byte-exact JSON/JSONL exports','stale output invalidation','empty string/null/required','header signatures','per-column type errors','precision preservation','column selection and targets','literal HTML rendering','headerless selection','reverse handoff','late file cancellation','case copying','private share link','no-JS example'],'responsive':widths,'pageErrors':errors,'externalRequests':external,'mutationRequests':mutations}
    (OUT/'browser-report.json').write_text(json.dumps(report,indent=2));print(json.dumps({'status':'passed','report':str(OUT/'browser-report.json')}))
finally:
    server.shutdown();server.server_close()
