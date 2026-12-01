"""Measure generated vw/cqw CSS and inherited tokens in a real, isolated browser."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json,re
from playwright.sync_api import sync_playwright, expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-clamp-tokens-2026-12-01');OUT.mkdir(exist_ok=True)
CASE=json.loads((ROOT/'clamp-token-cases.json').read_text())
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors=[];external=[];uploads=[]
def guard(route):
    if route.request.url==ADS:route.fulfill(content_type='application/javascript',body='/* mock; no live advertising */',headers={'Access-Control-Allow-Origin':'*'})
    elif route.request.url.startswith((base+'/', 'data:', 'blob:')):route.continue_()
    else:external.append(route.request.url);route.abort()

try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write']);ctx.route('**/*',guard)
        page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:uploads.append(r.url) if r.method not in ['GET','HEAD'] else None)
        page.goto(base+'/css-clamp-generator/')
        expect(page.locator('#clamp-measure')).to_contain_text('24px font · 800px viewport · 16px root')
        original='clamp(1rem, calc(0.5rem + 2vw), 2rem)'
        expect(page.locator('#clamp-output')).to_have_value(original)
        page.locator('[data-copy="clamp-css"]').click();assert page.evaluate('navigator.clipboard.readText()')=='.fluid-text {\n  font-size: '+original+';\n}'
        page.locator('#clamp-width-unit').select_option('cqw')
        expect(page.locator('#clamp-measure')).to_contain_text('24px font · 800px container · 1280px viewport')
        expect(page.locator('#clamp-css')).to_contain_text('container-type: inline-size')
        def measure(width,expected,viewport=1280,root='reference'):
            page.locator('#clamp-preview-root').select_option(root)
            page.locator('#clamp-preview-width').fill(str(width));page.locator('#clamp-preview-viewport').fill(str(viewport))
            expect(page.locator('#clamp-measure')).to_contain_text(f'{expected}px font · {width}px container · {viewport}px viewport')
            actual=page.locator('#clamp-frame').evaluate('f=>({font:parseFloat(f.contentWindow.getComputedStyle(f.contentDocument.getElementById("specimen")).fontSize),container:f.contentDocument.getElementById("query-container").getBoundingClientRect().width,viewport:f.contentWindow.innerWidth})')
            assert abs(actual['font']-expected)<.005 and actual['container']==width and actual['viewport']==viewport,actual
        for viewport in [600,1280,1600]:measure(800,24,viewport)
        for width,size in [(100,16),(400,16),(1200,32),(1600,32)]:measure(width,size)
        measure(800,26,1280,'20');expect(page.locator('#clamp-output')).to_have_value('clamp(1rem, calc(0.5rem + 2cqw), 2rem)')
        page.locator('#clamp-output-unit').select_option('px');measure(800,24,1280,'32')
        page.locator('[data-clamp-example="decreasing"]').click();page.locator('#clamp-width-unit').select_option('cqw')
        expect(page.locator('#clamp-output')).to_have_value('clamp(1rem, calc(2.5rem - 2cqw), 2rem)')
        measure(400,32);measure(800,24);measure(1200,16)
        page.locator('#clamp-end').fill('32');measure(800,32)
        page.locator('#clamp-preview-viewport').fill('');expect(page.locator('#clamp-frame')).to_be_hidden();expect(page.locator('#clamp-measure')).to_have_text('Invalid frame viewport')
        for key,value in [('start',''),('min-width','1200'),('root','101'),('start','1001')]:
            page.locator('#clamp-reset').click();page.locator('#clamp-'+key).fill(value)
            expect(page.locator('#clamp-error')).to_be_visible();expect(page.locator('#clamp-output')).to_have_value('');expect(page.locator('#clamp-css')).to_have_text('');expect(page.locator('#clamp-frame')).to_be_hidden();expect(page.locator('[data-copy="clamp-css"]')).to_be_disabled()
        page.locator('.tool-task-links a[href="#clamp-tokens"]').click();assert page.evaluate('location.hash')=='#clamp-tokens'
        page.locator('#clamp-tokens-example').click()
        expect(page.locator('#clamp-tokens-output')).to_have_value(CASE['expectedCss'])
        measure(800,36)
        assert page.locator('#clamp-tokens-rows tr').count()==3
        page.locator('#clamp-tokens-checks a[href="#clamp-preview-title"]').click();assert page.evaluate('location.hash')=='#clamp-preview-title'
        for choice,size in [('0',20),('1',36),('2',8)]:page.locator('#clamp-preview-token').select_option(choice);measure(800,size)
        for choice,size in [('0',23),('1',39),('2',6)]:page.locator('#clamp-preview-token').select_option(choice);measure(800,size,root='20')
        expect(page.locator('#clamp-tokens-output')).to_have_value(CASE['expectedCss'])
        page.locator('[data-copy="clamp-tokens-output"]').click();assert page.evaluate('navigator.clipboard.readText()')==CASE['expectedCss']
        with page.expect_download() as d:page.locator('#clamp-tokens-download').click()
        target=OUT/'fluid-tokens.css';d.value.save_as(target);assert target.read_bytes()==CASE['expectedCss'].encode()
        with page.expect_download() as d:page.locator('#clamp-tokens-json').click()
        target=OUT/'fluid-tokens.json';d.value.save_as(target);manifest=json.loads(target.read_text());assert manifest['reference']['root']==16 and manifest['reference']['widthUnit']=='cqw' and len(manifest['tokens'])==3
        exact_json=page.evaluate('''async()=>{const {generateClampTokens}=await import('/assets/clamp-tokens-core.js');const {CLAMP_TOKEN_CASE:c}=await import('/assets/clamp-token-cases.js');return generateClampTokens(c.input,c.settings,{prefix:c.prefix}).json;}''')
        assert target.read_bytes()==exact_json.encode()
        for id,expected in [('clamp-token-case-input',CASE['input']),('clamp-token-case-css',CASE['expectedCss'])]:
            page.locator('[data-copy="'+id+'"]').click();assert page.evaluate('navigator.clipboard.readText()')==expected
        # Preview changes retain the exported batch; shared generation changes invalidate it.
        page.locator('#clamp-root').fill('20');expect(page.locator('#clamp-tokens-output')).to_have_value('');expect(page.locator('#clamp-tokens-download')).to_be_disabled();expect(page.locator('#clamp-preview-token option')).to_have_count(1)
        page.locator('#clamp-tokens-run').click();assert 'reference root 20px' in page.locator('#clamp-tokens-status').text_content()
        page.locator('#clamp-start').fill('18');expect(page.locator('#clamp-tokens-output')).not_to_be_empty()
        page.locator('#clamp-tokens-prefix').fill('site');expect(page.locator('#clamp-tokens-output')).to_have_value('');page.locator('#clamp-tokens-run').click();expect(page.locator('#clamp-tokens-output')).to_have_value(re.compile('--site-body'))
        for raw,message in [('a,1,2\na,3,4','duplicate'),('ok,1,2\nbad,2,NaN','Line 2'),('a,1,2\n\nb,3,4','Line 2'),('<img src=x onerror=window.__badToken=true>,1,2','token names')]:
            page.locator('#clamp-tokens-input').fill(raw);page.locator('#clamp-tokens-run').click();expect(page.locator('#clamp-tokens-error')).to_contain_text(message)
            expect(page.locator('#clamp-tokens-output')).to_have_value('');expect(page.locator('#clamp-tokens-download')).to_be_disabled();expect(page.locator('[data-copy="clamp-tokens-output"]')).to_be_disabled();expect(page.locator('#clamp-tokens-checks')).to_be_hidden()
        assert not page.evaluate('window.__badToken===true')
        # Independently test the real exported custom properties, inherited from :root.
        cases=[]
        for unit in ['vw','cqw']:
            for output in ['rem','px']:
                for root in [16,20,32]:
                    for container in [100,400,800,1200,1600]:
                        for viewport in [600,1600]:
                            scale=root/16 if output=='rem' else 1;reference=container if unit=='cqw' else viewport
                            expected=[max(min(a,b)*scale,min(max(a,b)*scale,(a-(b-a)/800*400)*scale+(b-a)/800*reference)) for a,b in [(16,24),(24,48),(0,16)]]
                            cases.append({'unit':unit,'output':output,'root':root,'container':container,'viewport':viewport,'expected':expected})
        actual=page.evaluate('''async cases=>{
            const {generateClampTokens}=await import('/assets/clamp-tokens-core.js');
            const {CLAMP_TOKEN_CASE:c}=await import('/assets/clamp-token-cases.js');
            const f=document.createElement('iframe');f.style.border='0';document.body.append(f);
            const d=f.contentDocument,style=d.createElement('style');d.head.append(style);
            const wrapper=d.createElement('section');wrapper.className='fluid-container';wrapper.style.boxSizing='content-box';d.body.append(wrapper);
            const elements=['body','heading','space'].map(name=>{const el=d.createElement('span');el.textContent='Example';el.style.fontSize=`var(--fluid-${name})`;wrapper.append(el);return el;});
            const out=cases.map(test=>{
                const batch=generateClampTokens(c.input,{...c.settings,widthUnit:test.unit,outputUnit:test.output});
                style.textContent=batch.css;f.style.width=test.viewport+'px';wrapper.style.width=test.container+'px';d.documentElement.style.fontSize=test.root+'px';
                f.getBoundingClientRect();d.documentElement.getBoundingClientRect();
                return {font:elements.map(el=>parseFloat(f.contentWindow.getComputedStyle(el).fontSize)),container:wrapper.getBoundingClientRect().width,viewport:f.contentWindow.innerWidth};
            });f.remove();return out;
        }''',cases)
        for c,r in zip(cases,actual):
            assert r['container']==c['container'] and r['viewport']==c['viewport'] and all(abs(a-b)<.005 for a,b in zip(r['font'],c['expected'])),(c,r)
        page.locator('#clamp-tokens-example').click()
        page.locator('.share-trigger').click();expect(page.locator('#share-url')).to_have_value('https://parsecove.com/css-clamp-generator/');page.locator('#share-close').click()
        assert page.evaluate('localStorage.length===0 && sessionStorage.length===0')
        for width in [320,390,768,1440]:
            page.set_viewport_size({'width':width,'height':1000});measure(800,36)
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
            for control in ['#clamp-width-unit','#clamp-preview-token','#clamp-preview-viewport','#clamp-tokens-input','#clamp-tokens-output']:
                box=page.locator(control).bounding_box();assert box['x']>=0 and box['x']+box['width']<=width+.5,(control,width,box)
            if width in [390,1440]:
                for id in ['clamp-preview-title','clamp-tokens-title']:
                    page.locator('#'+id).scroll_into_view_if_needed();page.screenshot(path=str(OUT/f'{id}-{width}.png'))
        # Unsupported-unit capability affects the preview, not valid generated CSS.
        page.evaluate("window.nativeSupports=CSS.supports.bind(CSS);CSS.supports=(name,value)=>value==='1cqw'?false:window.nativeSupports(name,value)")
        page.locator('#clamp-preview-width').fill('801');expect(page.locator('#clamp-measure')).to_have_text('cqw preview unavailable');expect(page.locator('#clamp-frame')).to_be_hidden();expect(page.locator('#clamp-tokens-download')).to_be_enabled()
        static=browser.new_context(java_script_enabled=False);static.route('**/*',guard);nojs=static.new_page();nojs.goto(base+'/css-clamp-generator/')
        expect(nojs.locator('#clamp-token-case-css')).to_have_text(CASE['expectedCss'],use_inner_text=False);expect(nojs.locator('#clamp-tokens-example')).to_be_disabled();expect(nojs.locator('#clamp-output')).to_have_value(original);static.close()
        ctx.close();browser.close()
finally:server.shutdown();server.server_close()
assert not errors and not external and not uploads,(errors,external,uploads)
report={'independent_exported_CSS_measurements':len(cases)*3,'viewport_container_independence':'passed','root_frozen_CSS_and_px_output':'passed','descending_and_constant_rules':'passed','complete_case_exact_CSS_and_JSON_downloads':'passed','batch_invalidation_and_all_row_errors':'passed','unsupported_cqw_preview':'passed','responsive_widths':[320,390,768,1440],'no_javascript_content':'passed','share_excludes_inputs_and_storage':'passed','live_advertising_requests':0,'page_errors':errors,'unexpected_external_requests':external,'input_uploads':uploads,'zoom_limit':'Preview scaling is not a real browser zoom or accessibility certification.'}
(OUT/'browser-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
