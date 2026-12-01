"""Exercise contextual help, advanced collection routes and reciprocal guide anchors."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json,re
from playwright.sync_api import sync_playwright,expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-data-workflow-links-2026-12-01');OUT.mkdir(exist_ok=True)
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors,external,mutations=[],[],[]
TOOLS=['json-minify','json-compare','csv-to-json','jsonl-viewer']
ADVANCED={'source-path':('json-minify','json-tree-case'),'order-items':('csv-to-json','json-csv-expand-case'),'indexed-jsonl':('jsonl-viewer','jsonl-file-workflow'),'keyed-review':('json-compare','compare-keyed-case')}
GUIDES={'guides/csv-json-jsonl':['indexed-jsonl-files','nested-header-mapping','json-export-paths','array-expansion','column-contracts'],'guides/compare-json-files':['explicit-review-rules'],'guides/json-parse-errors':['regex-pattern-escaping']}
def guard(route):
    url=route.request.url
    if url==ADS:route.fulfill(content_type='application/javascript',body='/* mocked */',headers={'Access-Control-Allow-Origin':'*'})
    elif url.startswith((base+'/', 'data:', 'blob:')):route.continue_()
    else:external.append(url);route.abort()
def help_for(page,id):return page.locator('#'+id+' + .workflow-error-help')
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1440,'height':1000},reduced_motion='reduce',permissions=['clipboard-read','clipboard-write'])
        ctx.route('**/*',guard);page=ctx.new_page();page.set_default_timeout(10000)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:mutations.append(r.url) if r.method not in ['GET','HEAD'] else None)
        # Collection entries arrive at real supported workflows, with no automatic case loading.
        for task,(tool,anchor) in ADVANCED.items():
            page.goto(base+'/data-format-tools/');expect(page.locator('#collection-task')).to_be_enabled()
            expect(page.locator('#collection-task option')).to_have_count(14)
            page.locator('#collection-task').select_option(task)
            target='/'+tool+'/#'+anchor
            expect(page.locator('#collection-choice-link')).to_have_attribute('href',target)
            expect(page.locator('.hub-comparison a[href="'+target+'"]')).to_have_count(1)
            page.locator('#collection-choice-link').click();page.wait_for_url(base+target)
            expect(page.locator('#'+anchor)).to_be_visible()
            expect(page.locator('link[rel="canonical"]')).to_have_attribute('href','https://parsecove.com/'+tool+'/')
            if task=='source-path':expect(page.locator('#json-input')).not_to_have_value(json.loads((ROOT/'json-explorer-case.json').read_text())['input'])
            if task=='order-items':expect(page.locator('#data-modes [data-mode="forward"]')).to_have_attribute('aria-pressed','true')
            if task=='indexed-jsonl':expect(page.locator('#jsonl-text-workflow')).to_be_hidden()
            if task=='keyed-review':expect(page.locator('#compare-array-mode')).to_have_value('ordered')
        for hub,task,tool in [('data-format-tools','yaml','yaml-to-json'),('css-tools','px','px-to-rem'),('encoding-tools','text','base64')]:
            page.goto(base+'/'+hub+'/');page.locator('#collection-task').select_option(task)
            expect(page.locator('#collection-choice-link')).to_have_attribute('href','/'+tool+'/')
        # Guide navigation exposes the existing advanced sections and returns to live worked cases.
        for route,anchors in GUIDES.items():
            page.goto(base+'/'+route+'/')
            for anchor in anchors:
                page.locator('.guide-toc a[href="#'+anchor+'"]').click()
                assert page.url==base+'/'+route+'/#'+anchor
                expect(page.locator('#'+anchor)).to_be_in_viewport()
            expect(page.locator('#workflow-case' if route!='guides/compare-json-files' else '#decision-case')).to_be_enabled()
        # Contextual links precede the long topic cases; reading links does not alter user input.
        marker='PRIVATE_WORKFLOW_618'
        for route in TOOLS:
            page.goto(base+'/'+route+'/');expect(page.locator('#workflow-next')).to_have_count(1)
            expect(page.locator('#workflow-next li')).to_have_count(3)
            assert page.evaluate("document.querySelector('#workflow-next').compareDocumentPosition(document.querySelector('#topic-case')) & Node.DOCUMENT_POSITION_FOLLOWING")
            selector={'json-minify':'#json-input','json-compare':'#compare-left','csv-to-json':'#data-input','jsonl-viewer':'#jsonl-input'}[route]
            page.locator(selector).fill('{"private":"'+marker+'"}')
            before=page.locator(selector).input_value()
            hrefs=page.locator('#workflow-next a').evaluate_all('(links)=>links.map(a=>a.getAttribute("href"))')
            assert all(href.startswith('/') and '?' not in href and marker not in href for href in hrefs)
            assert page.locator(selector).input_value()==before
            assert marker not in page.locator('#workflow-next').text_content()
        page.goto(base+'/csv-to-json/');page.locator('#data-input').fill('private\n'+marker)
        page.locator('#workflow-next a[href="/jsonl-viewer/#topic-tool"]').click();page.wait_for_url(base+'/jsonl-viewer/#topic-tool')
        assert marker not in page.locator('#jsonl-input').input_value()
        # Help follows actual error/diagnostic visibility and disappears after a successful rerun.
        page.goto(base+'/json-minify/');expect(help_for(page,'json-error')).to_be_hidden()
        page.locator('#json-input').fill('{"a":1,"a":2}');page.locator('#json-run').click()
        expect(help_for(page,'json-error')).to_be_visible();expect(help_for(page,'json-error').locator('a')).to_have_count(2)
        page.locator('#json-input').fill('{"n":9007199254740993}');page.locator('#json-run').click()
        expect(help_for(page,'json-error')).to_be_hidden();expect(page.locator('#json-output')).to_have_value('{"n":9007199254740993}')
        page.goto(base+'/json-compare/');expect(help_for(page,'compare-error')).to_be_hidden()
        page.locator('#compare-left').fill('{"a":1,"a":2}');page.locator('#compare-run').click()
        expect(help_for(page,'compare-error')).to_be_visible()
        page.locator('#compare-left').fill('{"a":1}');page.locator('#compare-right').fill('{"a":1}');page.locator('#compare-run').click()
        expect(help_for(page,'compare-error')).to_be_hidden();expect(page.locator('#compare-summary')).to_contain_text('Same JSON values')
        page.goto(base+'/csv-to-json/');expect(help_for(page,'data-error')).to_be_hidden()
        page.locator('#data-input').fill('name\n"unterminated');page.locator('#data-convert').click()
        expect(help_for(page,'data-error')).to_be_visible();expect(help_for(page,'data-error').locator('a')).to_have_count(3)
        page.locator('[data-data-example="basic"]').click();expect(help_for(page,'data-error')).to_be_hidden()
        page.goto(base+'/jsonl-viewer/');expect(help_for(page,'jsonl-diagnostics')).to_be_hidden()
        page.locator('#jsonl-input').fill('{"ok":true}\n{"id":}\n');page.locator('#jsonl-inspect').click()
        expect(help_for(page,'jsonl-diagnostics')).to_be_visible();expect(help_for(page,'jsonl-error')).to_be_hidden()
        expect(page.locator('#jsonl-export')).to_be_disabled()
        page.locator('#jsonl-input').fill('1\n');page.locator('#jsonl-inspect').click()
        expect(help_for(page,'jsonl-diagnostics')).to_be_hidden();page.locator('#jsonl-output-format').select_option('csv');page.locator('#jsonl-export').click()
        expect(help_for(page,'jsonl-export-error')).to_be_visible();expect(page.locator('#jsonl-valid')).to_have_text('1')
        page.locator('#jsonl-output-format').select_option('array');page.locator('#jsonl-export').click()
        expect(help_for(page,'jsonl-export-error')).to_be_hidden();expect(page.locator('#jsonl-output')).to_have_value(re.compile('1'))
        page.locator('#jsonl-input-mode').select_option('array');page.locator('#jsonl-input').fill('[');page.locator('#jsonl-inspect').click()
        expect(help_for(page,'jsonl-error')).to_be_visible()
        page.locator('[data-jsonl-example="basic"]').click();expect(help_for(page,'jsonl-error')).to_be_hidden()
        page.evaluate("()=>{window.savedWorkflowWorker=window.Worker;window.Worker=class{constructor(){throw Error('Worker unavailable for this check')}}}")
        page.locator('#jsonl-show-file').click();page.locator('#jf-example').click();expect(help_for(page,'jf-error')).to_be_visible()
        page.evaluate('()=>{window.Worker=window.savedWorkflowWorker}');page.locator('#jf-example').click()
        expect(page.locator('#jf-total')).to_have_text('4');expect(help_for(page,'jf-error')).to_be_hidden()
        assert page.evaluate('localStorage.length+sessionStorage.length')==0
        # New links and visible recovery help fit narrow screens; all static paths remain available.
        layouts=[]
        for width in [320,390,768,1440]:
            page.set_viewport_size({'width':width,'height':900})
            for route in TOOLS+['data-format-tools']+list(GUIDES):
                page.goto(base+'/'+route+'/')
                if route=='csv-to-json':
                    page.locator('#data-input').fill('name\n"unterminated');page.locator('#data-convert').click()
                    expect(help_for(page,'data-error')).to_be_visible()
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(route,width)
                if width==390 and route in ['csv-to-json','data-format-tools','guides/csv-json-jsonl']:
                    target=help_for(page,'data-error') if route=='csv-to-json' else page.locator('#choose-tool' if route=='data-format-tools' else '.guide-toc')
                    target.scroll_into_view_if_needed();page.screenshot(path=str(OUT/(route.replace('/','-')+'-390.png')))
                layouts.append({'route':route,'width':width,'overflow':False})
        static=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':900});static.route('**/*',guard);nojs=static.new_page()
        for route in TOOLS:
            nojs.goto(base+'/'+route+'/');expect(nojs.locator('#workflow-next')).to_be_visible();expect(nojs.locator('#workflow-next a')).to_have_count(3)
            for help in nojs.locator('.workflow-error-help').all():expect(help).to_be_hidden()
        nojs.goto(base+'/data-format-tools/')
        for tool,anchor in ADVANCED.values():expect(nojs.locator('.hub-comparison a[href="/'+tool+'/#'+anchor+'"]').first).to_be_visible()
        for route,anchors in GUIDES.items():
            nojs.goto(base+'/'+route+'/')
            for anchor in anchors:expect(nojs.locator('.guide-toc a[href="#'+anchor+'"]').first).to_be_visible()
        static.close();ctx.close();browser.close()
    assert not errors,errors
    assert not external,external
    assert not mutations,mutations
    report={'status':'passed','advancedCollectionDestinations':4,'guideTOCAdditions':7,'contextualToolPages':4,'recoveryContexts':7,'checks':['explicit public-case loading','indexed hash activates file workflow','unchanged existing hub destinations','guide anchors and controls','no private input in link URLs or destinations','help follows error visibility and successful recovery','indexed worker failure recovery','no-JS content paths'],'responsive':layouts,'pageErrors':errors,'unexpectedExternalRequests':external,'mutationRequests':mutations}
    (OUT/'browser-report.json').write_text(json.dumps(report,indent=2));print(json.dumps({'status':'passed','report':str(OUT/'browser-report.json')}))
finally:server.shutdown();server.server_close()
