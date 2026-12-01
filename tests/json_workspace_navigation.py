"""Replay public JSON cases and move around workspaces without changing user data."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
from playwright.sync_api import sync_playwright, expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-json-workspace-navigation-2026-12-01');OUT.mkdir(exist_ok=True)
TREE=json.loads((ROOT/'json-explorer-case.json').read_text())
KEYED=json.loads((ROOT/'comparison-mapping-cases.json').read_text())['compare']
FILE=json.loads((ROOT/'jsonl-file-case.json').read_text())
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors,external,mutations=[],[],[]
def guard(route):
    url=route.request.url
    if url==ADS:route.fulfill(content_type='application/javascript',body='/* mocked */',headers={'Access-Control-Allow-Origin':'*'})
    elif url.startswith((base+'/', 'data:', 'blob:')):route.continue_()
    else:external.append(url);route.abort()
def example(page,key):return page.locator('[data-workspace-example="'+key+'"]')
def jump(page,key):return page.locator('[data-workspace-jump="'+key+'"]').first
def state(page,selector):
    return page.locator(selector).evaluate('''el=>JSON.stringify({fields:[...el.querySelectorAll('input:not([type=file]),textarea,select')].map(x=>[x.id,x.value,x.checked]),reports:[...el.querySelectorAll('#compare-report,#jsonl-output-copy')].map(x=>x.textContent),mode:[...el.querySelectorAll('[aria-pressed=true]')].map(x=>x.textContent),hash:location.hash})''')
def clipboard(page,selector):
    page.locator(selector).click();return page.evaluate('navigator.clipboard.readText()')
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1440,'height':1000},reduced_motion='reduce',permissions=['clipboard-read','clipboard-write'])
        ctx.route('**/*',guard);page=ctx.new_page();page.set_default_timeout(10000)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:mutations.append(r.url) if r.method not in ['GET','HEAD'] else None)
        # Replay the exact-path case in the reader's chosen format mode.
        page.goto(base+'/json-minify/');expect(example(page,'tree')).to_be_enabled()
        page.locator('#json-modes [data-mode="format"]').click();page.locator('#json-indent').select_option('4')
        example(page,'tree').click();expect(page.locator('#json-input')).to_have_value(TREE['input'])
        expect(page.locator('#jm-pointer')).to_be_focused();assert json.loads(page.locator('#jm-pointer').input_value())==TREE['pointer']
        expect(page.locator('[data-je="selected-path"]')).to_contain_text(TREE['pointer'])
        assert clipboard(page,'[data-je="copy-source"]')==TREE['expectedSource']
        assert page.locator('#json-indent').input_value()=='4'
        before=state(page,'.json-workbench')
        for key,selector in [('input','#json-input'),('result','#json-output-label'),('tree','#jm-explorer summary')]:
            jump(page,key).click();expect(page.locator(selector)).to_be_focused();assert state(page,'.json-workbench')==before,key
        page.locator('#json-input').fill('{"broken":}');jump(page,'tree').click()
        expect(page.locator('#json-output')).to_have_value('');expect(page.locator('[data-je="copy-source"]')).to_be_disabled()
        # Keyed review loads both documents, retains exact report paths and supports nearby action.
        page.goto(base+'/json-compare/');example(page,'keyed').click()
        expect(page.locator('#compare-left')).to_have_value(KEYED['left']);expect(page.locator('#compare-right')).to_have_value(KEYED['right'])
        expect(page.locator('#diff-title')).to_be_focused()
        report=page.locator('#compare-report').text_content();parsed=json.loads(report)
        assert parsed['rules']['arrayMode']=='keyed' and len(parsed['differences'])==1
        assert parsed['differences'][0]['beforePath']=='/items/1/price' and parsed['differences'][0]['afterPath']=='/items/0/price'
        assert clipboard(page,'[data-copy="compare-report"]')==report
        with page.expect_download() as d:page.locator('#compare-download').click()
        d.value.save_as(OUT/'keyed-report.json');assert (OUT/'keyed-report.json').read_bytes()==report.encode()
        before=state(page,'.compare-workbench')
        for key,selector in [('left','#compare-left'),('right','#compare-right'),('rules','#compare-array-mode'),('result','#diff-title'),('trees','#jc-left-explorer summary')]:
            jump(page,key).click();expect(page.locator(selector)).to_be_focused();assert state(page,'.compare-workbench')==before,key
        page.locator('[data-workspace-action="compare"]').click();expect(page.locator('#diff-title')).to_be_focused()
        assert page.locator('#compare-report').text_content()==report
        page.locator('#compare-right').fill('{"a":1,"a":2}')
        page.locator('[data-workspace-action="compare"]').click();expect(page.locator('#compare-error')).to_be_focused()
        expect(page.locator('#compare-error')).to_contain_text('Duplicate');expect(page.locator('#compare-download')).to_be_disabled()
        assert page.locator('#compare-report').text_content()==''
        # New example entry cancels delayed file reads and clears the old file's label.
        page.evaluate('''()=>{File.prototype.arrayBuffer=function(){return new Promise(resolve=>window.finishWorkspaceFile=()=>resolve(new TextEncoder().encode('{"stale":true}').buffer))}}''')
        page.locator('#compare-left-file').set_input_files({'name':'late.json','mimeType':'application/json','buffer':b'{"stale":true}'})
        expect(page.locator('[data-workspace-action="compare"]')).to_be_disabled()
        example(page,'keyed').click();page.evaluate('window.finishWorkspaceFile()')
        expect(page.locator('#compare-left')).to_have_value(KEYED['left']);expect(page.locator('#compare-left-file-note')).to_have_text('')
        expect(page.locator('[data-workspace-action="compare"]')).to_be_enabled()
        assert page.locator('#compare-report').text_content()==report
        # Editable JSONL case chooses CSV rules, but only an explicit Create action exports data.
        page.goto(base+'/jsonl-viewer/');example(page,'jsonl-csv').click()
        page.locator('#jsonl-input').fill('{"new":true}')
        jump(page,'browse').click();expect(page.locator('#jsonl-summary')).to_be_focused()
        expect(page.locator('#jsonl-input')).to_have_value('{"new":true}');expect(page.locator('#jsonl-output')).to_have_value('')
        example(page,'jsonl-csv').click()
        expect(page.locator('#jsonl-output-format')).to_be_focused();expect(page.locator('#jsonl-output-format')).to_have_value('csv')
        expect(page.locator('#jsonl-input')).to_have_value(page.locator('#jsonl-csv-case-input').text_content())
        expect(page.locator('#jsonl-output')).to_have_value('');page.locator('#jsonl-export').click()
        expected=page.locator('#jsonl-csv-case-result').text_content();expect(page.locator('#jsonl-output')).to_have_value(expected)
        assert clipboard(page,'[data-copy="jsonl-output-copy"]')==expected
        with page.expect_download() as d:page.locator('#jsonl-download').click()
        d.value.save_as(OUT/'jsonl-case.csv');assert (OUT/'jsonl-case.csv').read_bytes()==expected.encode()
        before=state(page,'.jsonl-workbench')
        for key,selector in [('input','#jsonl-input'),('browse','#jsonl-search'),('export','#jsonl-output-format')]:
            jump(page,key).click();expect(page.locator(selector)).to_be_focused();assert state(page,'.jsonl-workbench')==before,key
        text_input=page.locator('#jsonl-input').input_value();text_output=page.locator('#jsonl-output').input_value()
        example(page,'indexed').click();expect(page.locator('#jf-status')).to_be_focused()
        expect(page.locator('#jf-total')).to_have_text('4');expect(page.locator('#jf-errors')).to_have_text('2')
        expect(page.locator('#jf-export')).to_be_disabled();expect(page.locator('#jf-errors-download')).to_be_enabled()
        expect(page.locator('#jsonl-input')).to_have_value(text_input);expect(page.locator('#jsonl-output')).to_have_value(text_output)
        before=state(page,'.jsonl-workbench')
        for key,selector in [('input','#jf-file'),('browse','#jf-filter'),('export','#jf-format')]:
            jump(page,key).click();expect(page.locator(selector)).to_be_focused();assert state(page,'.jsonl-workbench')==before,key
        page.locator('#jf-errors-download').click();expect(page.locator('#jf-download')).to_be_enabled()
        with page.expect_download() as d:page.locator('#jf-download').click()
        d.value.save_as(OUT/'indexed-errors.jsonl')
        diagnostics=[json.loads(line) for line in (OUT/'indexed-errors.jsonl').read_text().splitlines()]
        assert len(diagnostics)==2
        page.locator('#jf-format').select_option('csv')
        gap=page.evaluate('''()=>{const settings=document.querySelector('#jf-csv-options').getBoundingClientRect(),action=document.querySelector('#jf-export').getBoundingClientRect();return action.top-settings.bottom}''')
        assert 0<=gap<=40,gap
        example(page,'jsonl-csv').click();expect(page.locator('#jsonl-file-workflow')).to_be_hidden()
        expect(page.locator('#jsonl-input')).to_have_value(text_input);expect(page.locator('#jsonl-output')).to_have_value('')
        page.locator('[data-jsonl-workflow="file"]').click();expect(page.locator('#jf-total')).to_have_text('4')
        for route in ['json-minify','json-compare','jsonl-viewer']:
            page.goto(base+'/'+route+'/');page.locator('.share-trigger').click()
            expect(page.locator('#share-url')).to_have_value('https://parsecove.com/'+route+'/');page.keyboard.press('Escape')
        assert page.evaluate('localStorage.length+sessionStorage.length')==0
        layouts=[]
        for width in [320,390,768,1440]:
            page.set_viewport_size({'width':width,'height':900})
            for route,key in [('json-minify','tree'),('json-compare','keyed'),('jsonl-viewer','indexed')]:
                page.goto(base+'/'+route+'/');example(page,key).click()
                if key=='indexed':expect(page.locator('#jf-total')).to_have_text('4')
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(route,width)
                if width in [390,1440]:page.screenshot(path=str(OUT/(route+'-'+str(width)+'.png')))
                layouts.append({'route':route,'width':width,'overflow':False})
        static=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':900});static.route('**/*',guard);nojs=static.new_page()
        for route,keys in [('json-minify',['tree']),('json-compare',['keyed']),('jsonl-viewer',['jsonl-csv','indexed'])]:
            nojs.goto(base+'/'+route+'/')
            for key in keys:expect(example(nojs,key)).to_be_disabled()
            for href in nojs.locator('[data-workspace-jump]').evaluate_all('(links)=>links.map(a=>a.getAttribute("href"))'):
                expect(nojs.locator(href)).to_have_count(1)
            if route=='json-minify':assert nojs.locator('#json-tree-case-input').text_content()==TREE['input']
            if route=='json-compare':assert nojs.locator('#compare-keyed-left').text_content()==KEYED['left']
            if route=='jsonl-viewer':assert nojs.locator('#jf-case-input').text_content()==FILE['input']
        static.close();ctx.close();browser.close()
    assert not errors,errors
    assert not external,external
    assert not mutations,mutations
    report={'status':'passed','checks':['exact-source tree case','navigation preserves sources, rules, outputs and URL','keyed report original pointers and exact download','rules action and error focus','pending-file action guards and case cancellation','CSV case exact copy/download','separate editable/indexed inputs','indexed error diagnostic export','indexed actions follow CSV settings','clean sharing and empty storage','readable no-JS cases'],'responsive':layouts,'pageErrors':errors,'unexpectedExternalRequests':external,'mutationRequests':mutations}
    (OUT/'browser-report.json').write_text(json.dumps(report,indent=2));print(json.dumps({'status':'passed','report':str(OUT/'browser-report.json')}))
finally:server.shutdown();server.server_close()
