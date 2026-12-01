"""Verify original-value navigation and keyed diff selection with advertising mocked."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
from playwright.sync_api import sync_playwright, expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-json-explorer-2026-12-01')
OUT.mkdir(exist_ok=True)
CASE=json.loads((ROOT/'json-explorer-case.json').read_text())
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
errors,external,mutations=[],[],[]
def guard(route):
    url=route.request.url
    if url==ADS: route.fulfill(content_type='application/javascript',body='/* mocked ad loader */',headers={'Access-Control-Allow-Origin':'*'})
    elif url.startswith((base+'/', 'data:', 'blob:')): route.continue_()
    else: external.append(url);route.abort()
def field(widget,key): return widget.locator(f'[data-je="{key}"]')
def go(widget,pointer):
    field(widget,'pointer').fill(pointer)
    field(widget,'go').click()
def clipboard(page): return page.evaluate('navigator.clipboard.readText()')
def copy_value(page,widget,kind='source'):
    field(widget,'copy-'+kind).click()
    return clipboard(page)
def selection(page,selector): return page.locator(selector).evaluate('(e)=>({start:e.selectionStart,end:e.selectionEnd,text:e.value.slice(e.selectionStart,e.selectionEnd)})')

try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'])
        ctx.route('**/*',guard)
        page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:mutations.append(r.url) if r.method not in ['GET','HEAD'] else None)
        page.goto(base+'/json-minify/')
        widget=page.locator('[data-json-explorer="jm"]')
        expect(field(widget,'tree').locator('[role="treeitem"]')).to_have_count(4)
        page.locator('#json-explorer-example').click()
        expect(page.locator('#json-output')).to_have_value(CASE['expectedMinified'])
        original=page.locator('#json-input').input_value()
        go(widget,CASE['pointer'])
        expect(field(widget,'source-code')).to_have_text('1e+500')
        assert copy_value(page,widget)=='1e+500'
        assert copy_value(page,widget,'path')==CASE['pointer']
        field(widget,'locate').click()
        chosen=selection(page,'#json-input')
        assert chosen=={'start':87,'end':93,'text':'1e+500'},chosen
        expect(page.locator('#json-selection-note')).to_contain_text('line 5, column 35')
        field(widget,'query').fill('Ada');field(widget,'search').click()
        expect(field(widget,'search-status')).to_contain_text('1 matches')
        field(widget,'matches').locator('button').click()
        assert copy_value(page,widget)=='"\\u0041da"'
        go(widget,'/id');assert copy_value(page,widget)=='9007199254740993'
        go(widget,'');assert copy_value(page,widget,'path')==''
        assert copy_value(page,widget)==original
        go(widget,'/');assert copy_value(page,widget)=='{"note":"keep  two spaces"}'
        go(widget,'/missing');expect(field(widget,'error')).to_contain_text('not found')
        assert page.locator('#json-input').input_value()==original
        assert page.locator('#json-output').input_value()==CASE['expectedMinified']
        # Keyboard navigation keeps source selection synchronized with the tree.
        field(widget,'root').click()
        root=field(widget,'tree').locator('[data-node="0"]');root.focus();root.press('ArrowRight');root.press('ArrowDown')
        expect(field(widget,'selected-path')).to_have_text('"/id"')
        # Wide lists stay bounded while exact pointer jumps reach later pages.
        wide=json.dumps(list(range(1200)),separators=(',',':'))
        page.locator('#json-input').fill(wide);expect(field(widget,'copy-source')).to_be_disabled()
        page.locator('#json-run').click();expect(field(widget,'tree').locator('[role="treeitem"]')).to_have_count(51)
        go(widget,'/1199');assert copy_value(page,widget)=='1199'
        expect(field(widget,'page-label')).to_have_text('Children 24 / 24')
        field(widget,'prev').click();expect(field(widget,'page-label')).to_have_text('Children 23 / 24')
        # A displayed string can contain HTML; no element or request is created.
        dangerous='{"value":"<img src=x onerror=alert(1)>"}'
        page.locator('#json-input').fill(dangerous);page.locator('#json-run').click();go(widget,'/value')
        assert copy_value(page,widget)=='"<img src=x onerror=alert(1)>"'
        assert field(widget,'source-code').locator('img,script').count()==0
        # Input-event invalidation and the programmatic stale snapshot guard.
        page.locator('#json-input').evaluate('(e)=>e.value="{}"')
        field(widget,'copy-source').click();expect(field(widget,'copy-source')).to_be_disabled()
        page.locator('#json-input').fill('{"a":1,"a":2}');page.locator('#json-run').click()
        expect(page.locator('#json-error')).to_contain_text('Duplicate')
        expect(field(widget,'tree').locator('[role="treeitem"]')).to_have_count(0)
        # A late file read must not revive old source trees after a new example.
        page.evaluate('''() => {File.prototype.arrayBuffer=function(){return new Promise(resolve=>window.releaseFile=()=>resolve(new TextEncoder().encode('{"stale":1}').buffer))}}''')
        page.locator('#json-file').set_input_files({'name':'delayed.json','mimeType':'application/json','buffer':b'{}'})
        expect(page.locator('#json-run')).to_be_disabled();page.locator('#json-explorer-example').click();page.evaluate('window.releaseFile()')
        go(widget,CASE['pointer']);assert copy_value(page,widget)=='1e+500'
        for id in ['json-tree-case-input','json-tree-case-expected']:
            page.locator(f'[data-copy="{id}"]').click();assert clipboard(page)==page.locator('#'+id).text_content()
        page.locator('.share-trigger').click();expect(page.locator('#share-url')).to_have_value('https://parsecove.com/json-minify/')
        page.keyboard.press('Escape')
        # Keyed arrays report their respective original indexes, not an invented shared position.
        page.goto(base+'/json-compare/');expect(page.locator('#compare-summary')).to_contain_text('4 differences')
        page.locator('#compare-keyed-example').click()
        report=page.locator('#compare-report').text_content();data=json.loads(report)
        assert 'documents' not in data and 'document' not in data
        for side,path,expected in [('left','/items/1/price','2'),('right','/items/0/price','3')]:
            page.locator(f'[data-locate-side="{side}"][data-locate-path="{path}"]').click()
            assert selection(page,'#compare-'+side)['text']==expected
            w=page.locator(f'[data-json-explorer="jc-{side}"]');assert copy_value(page,w)==expected
            expect(page.locator(f'#compare-{side}-selection-note')).to_contain_text('Selected original')
        assert page.locator('#compare-report').text_content()==report
        page.locator('[data-copy="compare-report"]').click();assert clipboard(page)==report
        with page.expect_download() as dl: page.locator('#compare-download').click()
        dl.value.save_as(OUT/'keyed-report.json');assert (OUT/'keyed-report.json').read_text()==report
        # Ignores do not hide original values from the trees.
        left=page.locator('[data-json-explorer="jc-left"]');go(left,'/updatedAt');assert '2026' in copy_value(page,left)
        page.locator('#compare-ignore-paths').fill('/updatedAt\n/meta')
        expect(field(left,'copy-source')).to_be_disabled();expect(page.locator('#compare-report')).to_have_text('')
        page.locator('[data-compare-example="basic"]').click()
        page.locator('#compare-left').fill('{}');page.locator('#compare-right').fill('{"x":1}');page.locator('#compare-run').click()
        assert page.locator('[data-locate-side="left"]').count()==0 and page.locator('[data-locate-side="right"]').count()==1
        page.locator('#compare-left').fill('1');page.locator('#compare-right').fill('"1"');page.locator('#compare-run').click()
        page.locator('[data-locate-side="left"][data-locate-path=""]').click();assert selection(page,'#compare-left')['text']=='1'
        # Responsive document bounds and readable disabled widgets without JS.
        widths=[]
        for route in ['json-minify','json-compare']:
            for width in [320,390,768,1440]:
                page.set_viewport_size({'width':width,'height':1000});page.goto(base+'/'+route+'/');page.wait_for_timeout(350)
                if route=='json-minify': page.locator('#json-explorer-example').click();w=page.locator('[data-json-explorer="jm"]');go(w,CASE['pointer'])
                else: page.locator('#compare-keyed-example').click()
                size=page.evaluate('({width:innerWidth,scroll:document.documentElement.scrollWidth})');assert size['scroll']<=size['width']+1,(route,width,size)
                page.locator('[data-json-explorer]').first.scroll_into_view_if_needed()
                page.screenshot(path=str(OUT/f'{route}-{width}.png'))
                widths.append({'route':route,'width':width,'documentWidth':size['scroll']})
        nojs=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':900});nojs.route('**/*',guard)
        static=nojs.new_page();static.goto(base+'/json-minify/')
        assert static.locator('#json-tree-case-input').text_content()==CASE['input']
        expect(static.locator('#jm-query')).to_be_disabled();expect(static.locator('#json-tree-case-expected')).to_contain_text('1e+500')
        static.goto(base+'/json-compare/');expect(static.locator('#jc-left-pointer')).to_be_disabled();expect(static.locator('#compare-keyed-case')).to_contain_text('/items/1/price')
        nojs.close()
        assert page.evaluate('localStorage.length')==0
        ctx.close();browser.close()
    assert not errors,errors
    assert not external,external
    assert not mutations,mutations
    (OUT/'browser-report.json').write_text(json.dumps({'status':'passed','checks':['lossless copy','exact UTF-16 selection','decoded search','escaped pointers','root and empty key','keyboard tree','1200-child paging','HTML text safety','stale input invalidation','async file race','keyed original positions','AST-free copy/download','ignored source access','root/added differences','no-JS examples','private share links'], 'responsive':widths,'pageErrors':errors,'externalRequests':external,'mutationRequests':mutations},indent=2))
    print(json.dumps({'status':'passed','report':str(OUT/'browser-report.json')}))
finally:
    server.shutdown();server.server_close()
