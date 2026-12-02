"""Validate the 24 rendered topic pages without sending real advertising requests."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import html,json,runpy,os
from playwright.sync_api import sync_playwright, expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-topic-pages-qa');OUT.mkdir(exist_ok=True)
CASES=json.loads((ROOT/'tool-topic-cases.json').read_text())
SCHEME=os.environ.get('PARSECOVE_COLOR_SCHEME','light')
assert SCHEME in ['light','dark']
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
# Audit every public page, including JSON sharing/schema payloads, for the
# competitor URLs formerly rendered by the topic template. Research stays local.
peer_urls={row[1].rstrip('/') for row in runpy.run_path(str(ROOT/'tool_topic_peers.py'))['PEERS'].values()}
public_pages=list((ROOT/'dist').rglob('*.html'))
standard_refs=0
for file in public_pages:
    source=html.unescape(file.read_text())
    assert not any(url in source for url in peer_urls),(file,'Published competitor URL')
    standard_refs+=source.count('https://www.rfc-editor.org/')+source.count('https://developer.mozilla.org/')
assert standard_refs>0,'Keep authoritative technical references'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
errors=[];external=[];copies=0;layouts=0;mocked=[]
def display(value):return value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,indent=2)
def guard(route):
    if route.request.url==ADS:
        mocked.append(route.request.url)
        route.fulfill(status=200,content_type='application/javascript',headers={'Access-Control-Allow-Origin':'*'},body='/* Mocked in topic-page QA; no real advertising request. */')
    elif route.request.url.startswith((base+'/', 'data:', 'blob:', 'about:')):route.continue_()
    else:external.append(route.request.url);route.abort()

try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1440,'height':1000},color_scheme=SCHEME,permissions=['clipboard-read','clipboard-write'])
        ctx.route('**/*',guard)
        page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
        for slug,c in CASES.items():
            page.goto(base+'/'+slug+'/')
            expect(page.locator('h1')).to_have_count(1)
            assert page.locator('link[rel="canonical"]').get_attribute('href')=='https://parsecove.com/'+slug+'/'
            expect(page.locator('.workbench')).to_have_count(1)
            expect(page.locator('.topic-nav a')).to_have_count(7)
            expect(page.locator('.topic-steps li')).to_have_count(4)
            expect(page.locator('#topic-compare h2')).to_have_text('Features and scope')
            expect(page.locator('#topic-compare .topic-capability-grid article')).to_have_count(2)
            assert page.locator('#topic-faq details').count()>=3
            ids=page.locator('[id]').evaluate_all('(els)=>els.map(el=>el.id)')
            assert len(ids)==len(set(ids)),slug
            for href in page.locator('.topic-nav a').evaluate_all('(els)=>els.map(el=>el.getAttribute("href"))'):
                expect(page.locator(href)).to_have_count(1)
            for href in page.locator('#topic-compare a').evaluate_all('(els)=>els.map(el=>el.getAttribute("href"))'):
                assert href.startswith('#'),(slug,href)
                expect(page.locator(href)).to_have_count(1)
            before=page.locator('textarea:not([readonly]),input:not([readonly]):not([type="file"]),select').evaluate_all('(els)=>els.map(el=>[el.id,el.value,el.checked])')
            for id,key in [('topic-case-input','input'),('topic-case-second','second'),('topic-case-result','expected')]:
                button=page.locator('[data-copy="'+id+'"]')
                if not button.count():continue
                button.click();assert page.evaluate('navigator.clipboard.readText()')==display(c[key]),(slug,key)
                copies+=1
            after=page.locator('textarea:not([readonly]),input:not([readonly]):not([type="file"]),select').evaluate_all('(els)=>els.map(el=>[el.id,el.value,el.checked])')
            assert before==after,(slug,'Copy changed workbench settings')
            page.locator('.topic-nav a[href="#topic-case"]').click()
            assert page.evaluate('location.hash')=='#topic-case'
            for width in [320,768,1440]:
                page.set_viewport_size({'width':width,'height':1000})
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(slug,width)
                for card in page.locator('#topic-compare .topic-capability-grid article').all():
                    assert card.evaluate('(e)=>e.getBoundingClientRect().right<=innerWidth+1 && e.scrollWidth<=e.clientWidth'),(slug,width,'scope card')
                layouts+=1
        # Use the actual workbenches with the new complete cases still present.
        page.goto(base+'/json-minify/');c=CASES['json-minify']
        page.locator('#json-input').fill(c['input']);page.locator('#json-run').click()
        expect(page.locator('#json-output')).to_have_value(c['expected'])
        page.locator('.share-trigger').click();expect(page.locator('#share-url')).to_have_value('https://parsecove.com/json-minify/')
        page.locator('#share-close').click();expect(page.locator('#json-output')).to_have_value(c['expected'])
        page.goto(base+'/json-compare/');c=CASES['json-compare']
        page.locator('#compare-left').fill(c['input']);page.locator('#compare-right').fill(c['second']);page.locator('#compare-run').click()
        report=json.loads(page.locator('#compare-report').text_content())
        assert [d['path'] for d in report['differences']]==c['expected']['changedPaths']
        page.goto(base+'/remove-duplicate-lines/');c=CASES['remove-duplicate-lines']
        page.locator('#dedupe-input').fill(c['input']);page.locator('#dedupe-run').click()
        expect(page.locator('#dedupe-output')).to_have_value(c['expected'])
        page.goto(base+'/regex-tester/');c=CASES['regex-tester']
        for id,value in [('regex-pattern',c['settings']['pattern']),('regex-flags','g'),('regex-input',c['input']),('regex-template',c['settings']['replacement'])]:page.locator('#'+id).fill(value)
        page.locator('#regex-run').click();expect(page.locator('#regex-replacement-output')).to_have_value(c['expected'])
        page.goto(base+'/uuid-generator/');page.locator('#uuid-count').fill('2');page.locator('#uuid-generate').click()
        ids=page.locator('#uuid-output').input_value().strip().splitlines();assert len(ids)==2 and len(set(ids))==2
        page.goto(base+'/html-encode-decode/');c=CASES['html-encode-decode']
        page.locator('#enc-input').fill(c['input']);page.locator('#enc-run').click()
        expect(page.locator('#enc-output')).to_have_value(c['expected'])
        page.goto(base+'/base64-to-image/');page.locator('#image-input').fill(CASES['base64-to-image']['input']);page.locator('#image-convert').click()
        expect(page.locator('#image-preview img')).to_be_visible()
        assert page.locator('#image-preview img').evaluate('(i)=>i.naturalWidth===320 && i.naturalHeight===180')
        page.goto(base+'/image-to-base64/');page.locator('#image-file').set_input_files(ROOT/'dist/assets/examples/sample.png')
        expect(page.locator('#image-text')).to_have_value(CASES['image-to-base64']['expected'])
        page.goto(base+'/jsonl-viewer/');c=CASES['jsonl-viewer']
        page.locator('#jsonl-input').fill(c['input']);page.locator('#jsonl-inspect').click()
        expect(page.locator('#jsonl-record')).not_to_be_empty()
        # Capture complete sections at desktop/mobile widths for a separate visual review.
        for slug,width in [('json-compare',1440),('json-compare',390),('image-to-base64',1440),('uuid-generator',320)]:
            page.set_viewport_size({'width':width,'height':1000});page.goto(base+'/'+slug+'/')
            page.locator('#topic-compare').scroll_into_view_if_needed()
            page.screenshot(path=str(OUT/f'{slug}-{width}.png'),full_page=True)
            page.locator('#topic-compare').screenshot(path=str(OUT/f'{slug}-{width}-scope.png'))
        ctx.close()
        static=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':900},color_scheme=SCHEME);static.route('**/*',guard)
        page=static.new_page()
        for slug in CASES:
            page.goto(base+'/'+slug+'/');expect(page.locator('#topic-case')).to_be_visible()
            expect(page.locator('#topic-compare .topic-capability-grid')).to_be_visible()
            faq=page.locator('#topic-faq details').first;faq.locator('summary').click();assert faq.get_attribute('open') is not None
        static.close();browser.close()
finally:server.shutdown();server.server_close()
assert not errors and not external,(errors,external)
result={'tool_pages':len(CASES),'public_pages_without_competitor_urls':len(public_pages),'authoritative_reference_occurrences':standard_refs,'responsive_layout_checks':layouts,'exact_case_copy_checks':copies,'no_javascript_topic_pages':len(CASES),'real_workbench_flows':9,'share_preserves_result':'passed','live_advertising_requests':0,'mocked_ad_loader_requests':len(mocked),'page_errors':errors,'unexpected_external_requests':external}
(OUT/'topic-browser-report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
