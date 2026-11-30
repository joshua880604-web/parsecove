"""Browser-verified guide math, published CSS, exact reports and public tool handoffs."""
from pathlib import Path
from urllib.parse import urlsplit
import json,sys
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from decision_guides import FIXTURES,FLUID_HTML
from serve_embed import SITE

OUT=Path('/workspace/work/parsecove-decision-guides-qa');OUT.mkdir(exist_ok=True)
FLUID='/guides/css-clamp-fluid-typography/';COMPARE='/guides/compare-json-files/'
errors=[];external=[];uploads=[];layouts=[];measurements=[];handoffs=0;copies=0
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'])
    page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
    def requested(r):
        if not r.url.startswith((SITE,'about:','data:','blob:')):external.append(r.url)
        if r.method not in ['GET','HEAD']:uploads.append(r.url)
    ctx.on('request',requested)
    page.goto(SITE+FLUID);expect(page.locator('#fluid-width')).to_be_enabled()
    original_root=page.locator('html').evaluate('e=>getComputedStyle(e).fontSize')
    expression=page.locator('#fluid-expression').input_value()
    for root,key in [('16','at16'),('20','at20')]:
        page.locator('#fluid-root-size').select_option(root)
        for width,expected in zip(FIXTURES['fluid']['widths'],FIXTURES['fluid'][key]):
            page.locator('#fluid-width').fill(str(width));expect(page.locator('#fluid-browser')).to_contain_text(f'Browser computed {expected}px')
            frame=page.frame_locator('#fluid-measure-frame')
            assert abs(float(frame.locator('#specimen').evaluate('e=>parseFloat(getComputedStyle(e).fontSize)'))-expected)<.001
            assert abs(float(page.locator('#fluid-sample').evaluate('e=>parseFloat(getComputedStyle(e).fontSize)'))-expected)<.001
            expect(page.locator('#fluid-expression')).to_have_value(expression)
            measurements.append({'root':root,'width':width,'font_px':expected})
    assert page.locator('html').evaluate('e=>getComputedStyle(e).fontSize')==original_root
    for invalid in ['', '0','1601','800.5']:
        page.locator('#fluid-width').fill(invalid);expect(page.locator('#decision-error')).to_be_visible();expect(page.locator('#fluid-live')).to_be_hidden()
    page.locator('#fluid-width').fill('800');expect(page.locator('#decision-error')).to_be_hidden()
    page.locator('#fluid-width-range').focus();page.keyboard.press('End');expect(page.locator('#fluid-width')).to_have_value('1600')
    page.locator('[data-copy="fluid-expression"]').click();assert page.evaluate('navigator.clipboard.readText()')==expression;copies+=1
    page.locator('a[href="/css-clamp-generator/?example=guide-fluid"]').first.click()
    expect(page.locator('#clamp-output')).to_have_value(expression);expect(page.locator('#clamp-end')).to_have_value('24');handoffs+=1
    for width,expected in [(800,20),(320,16),(1200,24),(1600,24),(800,20)]:
        page.locator('#clamp-preview-width').fill(str(width));expect(page.locator('#clamp-measure')).to_contain_text(f'{expected}px font · {width}px viewport')
    page.goto(SITE+'/css-clamp-generator/?example=unlisted-private&input=PRIVATE_MARKER')
    expect(page.locator('#clamp-end')).to_have_value('32');assert 'PRIVATE_MARKER' not in page.locator('#clamp-output').input_value()

    for c in FIXTURES['compare']:
        page.goto(SITE+COMPARE);expect(page.locator('#decision-case')).to_be_enabled();page.locator('#decision-case').select_option(c['id'])
        expect(page.locator('#decision-left')).to_have_value(c['left']);expect(page.locator('#decision-right')).to_have_value(c['right'])
        if c.get('error'):
            expect(page.locator('#decision-error')).to_contain_text(c['error']);expect(page.locator('#decision-report')).to_have_value('')
            expect(page.locator('#decision-comparison')).to_be_hidden();expect(page.locator('#decision-copy-report')).to_be_disabled()
        else:
            report=json.loads(page.locator('#decision-report').input_value())
            assert [d['path'] for d in report['differences']]==c['paths']
            assert [d['change'] for d in report['differences']]==c['changes']
            assert page.locator('#decision-rows tr').count()==len(c['paths'])
            page.locator('#decision-copy-report').click();expect(page.locator('#decision-copy-status')).to_have_text('Report copied.')
            assert page.evaluate('navigator.clipboard.readText()')==page.locator('#decision-report').input_value();copies+=1
        expect(page.locator('#decision-open-tool')).to_be_visible();page.locator('#decision-open-tool').click()
        assert urlsplit(page.url).query=='example=guide-'+c['id']
        expect(page.locator('#compare-left')).to_have_value(c['left']);expect(page.locator('#compare-right')).to_have_value(c['right'])
        if c.get('error'):expect(page.locator('#compare-error')).to_contain_text(c['error'])
        else:
            report=json.loads(page.locator('#compare-report').inner_text());assert [d['path'] for d in report['differences']]==c['paths']
        handoffs+=1
    page.goto(SITE+'/json-compare/?example=guide-PRIVATE_MARKER&input=PRIVATE_MARKER')
    expect(page.locator('#compare-report')).not_to_be_empty();assert 'PRIVATE_MARKER' not in page.locator('#compare-left').input_value()
    for tool,guide in [('/css-clamp-generator/',FLUID),('/json-compare/',COMPARE)]:
        page.goto(SITE+tool);expect(page.locator('main a[href="'+guide+'"]').first).to_be_visible()

    # Test the exact published HTML, separately from the guide lab implementation.
    snippet=ctx.new_page()
    for width,font in [(400,16),(800,20),(1200,24)]:
        snippet.set_viewport_size({'width':width,'height':600});snippet.set_content(FLUID_HTML)
        assert abs(snippet.locator('.fluid-text').evaluate('e=>parseFloat(getComputedStyle(e).fontSize)')-font)<.001
    snippet.close()
    denied=browser.new_context();denied.add_init_script("Object.defineProperty(navigator,'clipboard',{value:{writeText:async()=>{throw new DOMException('Denied','NotAllowedError')}}})")
    d=denied.new_page();d.goto(SITE+COMPARE);expect(d.locator('#decision-copy-report')).to_be_enabled();d.locator('#decision-copy-report').click()
    expect(d.locator('#decision-report')).to_be_focused();expect(d.locator('#decision-copy-status')).to_contain_text('copy it manually')
    d.locator('#decision-case').select_option('duplicate');expect(d.locator('#decision-copy-status')).to_be_empty();denied.close()

    for width in [320,390,768,1024,1440]:
        page.set_viewport_size({'width':width,'height':1000})
        for route in [FLUID,COMPARE]:
            page.goto(SITE+route);expect(page.locator('#fluid-width' if route==FLUID else '#decision-case')).to_be_enabled()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,route)
            if width in [390,1440]:
                page.screenshot(path=str(OUT/f'{"fluid" if route==FLUID else "comparison"}-top-{width}.png'))
                page.locator('#fluid-lab' if route==FLUID else '#comparison-lab').screenshot(path=str(OUT/f'{"fluid" if route==FLUID else "comparison"}-lab-{width}.png'))
            page.locator('.share-trigger').click();expect(page.locator('#share-url')).to_have_value('https://parsecove.com'+route)
            page.locator('#share-tab-export').click();assert 'https://parsecove.com'+route in page.locator('#share-export-text').input_value()
            page.locator('#share-close').click();layouts.append({'width':width,'route':route})
    static=browser.new_context(java_script_enabled=False);s=static.new_page()
    for route in [FLUID,COMPARE]:
        s.goto(SITE+route);expect(s.locator('main h1')).to_have_count(1)
        expect(s.locator('#fluid-width' if route==FLUID else '#decision-case')).to_be_disabled()
        assert s.locator('article').inner_text() and s.locator('.guide-section').count()>=6
    static.close();ctx.close();browser.close()
assert not errors and not external and not uploads,(errors,external,uploads)
report={'new_guides':[FLUID,COMPARE],'independent_browser_measurements':measurements,'JSON_public_cases':len(FIXTURES['compare']),'exact_public_tool_handoffs':handoffs,'exact_clipboard_checks':copies,'published_HTML_browser_results':'passed','published_pointer_JS':'tested by node suite','invalid_and_duplicate_case_clearing':'passed','unknown_presets_and_private_URL_values':'ignored','no_JS_static_examples':'passed','responsive_layouts':len(layouts),'share_export_integration':'passed','page_errors':errors,'external_requests':external,'input_upload_requests':uploads}
(OUT/'guide-browser-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='independent_browser_measurements'},indent=2))
