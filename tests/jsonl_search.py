"""Real indexed-file search, source snippets, cancellation and full-file export invariants."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import csv,io,json,re
from playwright.sync_api import sync_playwright,expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-jsonl-search-2026-12-01');OUT.mkdir(exist_ok=True)
CASE=json.loads((ROOT/'jsonl-search-case.json').read_text())
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors,external,mutations=[],[],[]
def guard(route):
    url=route.request.url
    if url==ADS:route.fulfill(content_type='application/javascript',body='/* mocked */',headers={'Access-Control-Allow-Origin':'*'})
    elif url.startswith((base+'/', 'data:', 'blob:')):route.continue_()
    else:external.append(url);route.abort()
def numbers(page):return page.locator('#jf-rows button').evaluate_all('(buttons)=>buttons.map(b=>Number(b.dataset.record))')
def search(page,query,matched):
    page.locator('#jf-search').fill(query);page.locator('#jf-search-run').click()
    expect(page.locator('#jf-search-status')).to_have_text(re.compile('^'+str(matched)+' of '),timeout=60000)
    expect(page.locator('#jf-cancel')).to_be_disabled()
def file(page,raw,total,name='source.jsonl'):
    page.locator('#jf-file').set_input_files({'name':name,'mimeType':'application/x-ndjson','buffer':raw})
    expect(page.locator('#jf-total')).to_have_text(f'{total:,}',timeout=60000);expect(page.locator('#jf-cancel')).to_be_disabled()
def download(page,name):
    with page.expect_download() as d:page.locator('#jf-download').click()
    path=OUT/name;d.value.save_as(path);return path
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1440,'height':1000},reduced_motion='reduce',permissions=['clipboard-read','clipboard-write'])
        ctx.route('**/*',guard);page=ctx.new_page();page.set_default_timeout(15000)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:mutations.append(r.url) if r.method not in ['GET','HEAD'] else None)
        page.goto(base+'/jsonl-viewer/');expect(page.locator('[data-workspace-example="indexed-search"]')).to_be_enabled()
        editable=page.locator('#jsonl-input').input_value()
        page.locator('[data-workspace-example="indexed-search"]').click()
        expect(page.locator('#jf-search-status')).to_contain_text('3 of 5 source records match')
        assert numbers(page)==CASE['expected']['matchingRecords'];expect(page.locator('#jf-errors')).to_have_text('1')
        expect(page.locator('#jf-export')).to_be_disabled();expect(page.locator('#jsonl-input')).to_have_value(editable)
        page.locator('#jf-filter').select_option('errors');expect(page.locator('#jf-rows button')).to_have_count(1);assert numbers(page)==[3]
        page.locator('[data-copy="jf-record-copy"]').click();assert page.evaluate('navigator.clipboard.readText()')==CASE['input'].splitlines()[2]
        page.locator('#jf-filter').select_option('all');page.locator('#jf-search-case').check()
        expect(page.locator('#jf-rows button')).to_have_count(0);expect(page.locator('#jf-next')).to_be_disabled()
        page.locator('#jf-search').press('Enter');expect(page.locator('#jf-search-status')).to_contain_text('2 of 5 source records match');assert numbers(page)==[1,3]
        search(page,'\\u0041lpha',1);assert numbers(page)==[4]
        search(page,'absent',0);expect(page.locator('#jf-errors')).to_have_text('1');expect(page.locator('#jf-export')).to_be_disabled()
        page.locator('#jf-errors-download').click();expect(page.locator('#jf-download')).to_be_enabled()
        diagnostics=[json.loads(line) for line in download(page,'hidden-errors.jsonl').read_text().splitlines()];assert [r['record'] for r in diagnostics]==[3]
        page.locator('#jf-jump').fill('5');page.locator('#jf-go').click();expect(page.locator('#jf-selected')).to_contain_text('Record 5')
        expect(page.locator('#jf-search')).to_have_value('');expect(page.locator('#jf-filter')).to_have_value('all')
        # A match beyond both previews is visible without changing the source or its exact copy.
        values=[{'id':'001','pad':'x'*120000,'note':'İ 😀 NEEDLE','amount':1},{'id':'002','note':'needle'},{'id':'003','note':'other.*[x]'},{'id':'004','note':'NEEDLE'}]
        lines=[json.dumps(v,ensure_ascii=False,separators=(',',':')) for v in values]
        raw=('\n'.join(lines)+'\n').encode();file(page,raw,4)
        page.locator('#jf-format').select_option('jsonl');page.locator('#jf-export').click();expect(page.locator('#jf-download')).to_be_enabled()
        assert download(page,'before-search.jsonl').read_bytes()==raw
        search(page,'needle',3);assert numbers(page)==[1,2,4]
        expect(page.locator('#jf-search-snippet')).to_contain_text('NEEDLE');expect(page.locator('#jf-record')).not_to_have_value(lines[0])
        assert 'NEEDLE' not in page.locator('#jf-record').input_value()
        offset=len(lines[0].split('NEEDLE')[0].encode('utf-16-le'))//2
        expect(page.locator('#jf-search-match-note')).to_contain_text('offsets '+str(offset)+'–'+str(offset+6))
        page.locator('[data-copy="jf-record-copy"]').click();assert page.evaluate('navigator.clipboard.readText()')==lines[0]
        search(page,'absent',0);expect(page.locator('#jf-download')).to_be_enabled()
        assert download(page,'after-zero-matches.jsonl').read_bytes()==raw
        page.locator('#jf-format').select_option('csv');page.locator('#jf-export').click();expect(page.locator('#jf-download')).to_be_enabled()
        rows=list(csv.DictReader(io.StringIO(download(page,'all-records.csv').read_text(),newline='')));assert [r['id'] for r in rows]==['001','002','003','004']
        search(page,'.*[',1);assert numbers(page)==[3]
        # Query edits invalidate only browsing; complete exported data remains available.
        page.locator('#jf-search').fill('new-query');expect(page.locator('#jf-rows button')).to_have_count(0)
        expect(page.locator('#jf-search-match')).to_be_hidden();expect(page.locator('#jf-download')).to_be_enabled()
        page.locator('#jf-search-clear').click();expect(page.locator('#jf-rows button')).to_have_count(4)
        page.evaluate("()=>{const field=document.querySelector('#jf-search');field.value='needle';field.dispatchEvent(new Event('input'));document.querySelector('#jf-search-run').click();document.querySelector('#jf-cancel').click()}")
        expect(page.locator('#jf-search-status')).to_contain_text('cancelled');page.wait_for_timeout(200)
        expect(page.locator('#jf-rows button')).to_have_count(0);expect(page.locator('#jf-search-run')).to_be_enabled()
        page.locator('#jf-search-clear').click();expect(page.locator('#jf-rows button')).to_have_count(4)
        # Whole-source UTF-8 errors and oversized records are explicitly excluded from search counts.
        mixed=b'\xc3(\n'+b'x'*1000001+b'\n{"hit":"needle"}\n{"hit":}\n';file(page,mixed,4)
        search(page,'hit',2);assert numbers(page)==[3,4]
        expect(page.locator('#jf-search-status')).to_contain_text('Records searched: 2. Not searched: 1 invalid UTF-8 / 1 over 1 MB.')
        expect(page.locator('#jf-errors')).to_have_text('3');expect(page.locator('#jf-export')).to_be_disabled()
        # Match paging retains original record numbers; Jump deliberately clears the search.
        paged=''.join(json.dumps({'id':i,'note':'needle' if i%2==0 else 'other'})+'\n' for i in range(100)).encode();file(page,paged,100)
        search(page,'needle',50);assert numbers(page)==list(range(1,50,2))
        page.locator('#jf-next').click();expect(page.locator('#jf-page-label')).to_contain_text('Page 2');assert numbers(page)==list(range(51,100,2))
        page.locator('#jf-jump').fill('100');page.locator('#jf-go').click();expect(page.locator('#jf-selected')).to_contain_text('Record 100');expect(page.locator('#jf-search')).to_have_value('')
        hostile='<img src=x onerror=window.badSearch=true>';file(page,(json.dumps({'note':hostile})+'\n').encode(),1)
        search(page,'<img',1);expect(page.locator('#jf-search-snippet')).to_contain_text(hostile)
        assert page.locator('#jf-search-match img').count()==0 and not page.evaluate('window.badSearch===true')
        page.evaluate("()=>{const field=document.querySelector('#jf-search');field.value='x'.repeat(257);field.dispatchEvent(new Event('input'))}")
        page.locator('#jf-search-run').click();expect(page.locator('#jf-search-error')).to_contain_text('1–256');expect(page.locator('#jf-rows button')).to_have_count(0)
        page.locator('#jf-search-clear').click();expect(page.locator('#jf-rows button')).to_have_count(1)
        # A completed worker reply delivered late cannot revive an old query or file view.
        late=ctx.new_page();late.on('pageerror',lambda e:errors.append(str(e)))
        late.add_init_script("""(()=>{const Native=Worker;window.delayedSearchReplies=0;window.Worker=class extends Native{constructor(...args){super(...args);this.searchIds=new Set();}postMessage(message,...rest){if(message.type==='search')this.searchIds.add(message.id);super.postMessage(message,...rest);}set onmessage(handler){super.onmessage=event=>{if(this.searchIds.has(event.data.id)&&event.data.type==='result'){window.delayedSearchReplies++;setTimeout(()=>handler(event),1000);}else handler(event);};}};})()""")
        late.goto(base+'/jsonl-viewer/#jf-search-area');expect(late.locator('#jf-file')).to_be_enabled();file(late,raw,4)
        late.locator('#jf-search').fill('needle');late.locator('#jf-search-run').click();late.wait_for_function('window.delayedSearchReplies===1')
        late.locator('#jf-search').fill('absent');late.wait_for_timeout(1100);expect(late.locator('#jf-rows button')).to_have_count(0)
        expect(late.locator('#jf-search-status')).to_contain_text('Search changed')
        late.locator('#jf-search-clear').click();expect(late.locator('#jf-rows button')).to_have_count(4)
        late.locator('#jf-search').fill('needle');late.locator('#jf-search-run').click();late.wait_for_function('window.delayedSearchReplies===2')
        file(late,b'{"fresh":1}\n{"fresh":2}\n',2);late.wait_for_timeout(1100)
        expect(late.locator('#jf-rows button')).to_have_count(2);expect(late.locator('#jf-search')).to_have_value('');late.close()
        page.goto(base+'/data-format-tools/');page.locator('#collection-task').select_option('search-jsonl')
        page.locator('#collection-choice-link').click();page.wait_for_url(base+'/jsonl-viewer/#jf-search-area')
        expect(page.locator('#jsonl-file-workflow')).to_be_visible();expect(page.locator('#jf-search-area')).to_be_in_viewport()
        expect(page.locator('#jf-search')).to_be_disabled();page.locator('#jf-search-choose').click();expect(page.locator('#jf-file')).to_be_focused()
        page.locator('#jf-search-example').click();expect(page.locator('#jf-search-status')).to_contain_text('3 of 5')
        page.locator('.share-trigger').click();expect(page.locator('#share-url')).to_have_value('https://parsecove.com/jsonl-viewer/');page.keyboard.press('Escape')
        assert page.evaluate('localStorage.length+sessionStorage.length')==0
        widths=[]
        for width in [320,390,768,1440]:
            page.set_viewport_size({'width':width,'height':900});page.goto(base+'/jsonl-viewer/#jf-search-area')
            page.locator('#jf-search-example').click();expect(page.locator('#jf-search-status')).to_contain_text('3 of 5')
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
            bounds=page.evaluate("()=>{const box=document.querySelector('#jf-search-case').getBoundingClientRect(),label=document.querySelector('.jf-search-case').getBoundingClientRect(),form=document.querySelector('#jf-search-area').getBoundingClientRect();return {checkboxWidth:box.width,labelRight:label.right,formRight:form.right}}")
            assert 16<=bounds['checkboxWidth']<=24 and bounds['labelRight']<=bounds['formRight'],(width,bounds)
            page.locator('#jf-search-area').scroll_into_view_if_needed();page.screenshot(path=str(OUT/('search-'+str(width)+'.png')));widths.append(width)
        static=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':900});static.route('**/*',guard);nojs=static.new_page();nojs.goto(base+'/jsonl-viewer/')
        assert nojs.locator('#jf-search-case-input').text_content()==CASE['input'];expect(nojs.locator('[data-workspace-example="indexed-search"]')).to_be_disabled()
        static.close();ctx.close();browser.close()
    assert not errors,errors
    assert not external,external
    assert not mutations,mutations
    report={'status':'passed','checks':['full public search case','case-sensitive and source-escape behavior','error/status intersection','source match beyond both previews','original Unicode source offsets and exact copying','zero-match exports include all source records','literal query and paged original numbers','query edits and immediate cancellation','invalid UTF-8 and oversized skip counts','late reply and replaced-file guards','inert snippets','named hub anchor','private sharing and empty storage','no-JS complete case'],'responsiveWidths':widths,'pageErrors':errors,'unexpectedExternalRequests':external,'mutationRequests':mutations}
    (OUT/'browser-report.json').write_text(json.dumps(report,indent=2));print(json.dumps({'status':'passed','report':str(OUT/'browser-report.json')}))
finally:server.shutdown();server.server_close()
