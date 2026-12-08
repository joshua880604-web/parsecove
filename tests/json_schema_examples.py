"""Public examples use real workers, preserve comparison sources and expose exact locations."""
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import json
from playwright.sync_api import sync_playwright,expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-schema-examples-qa-2026-12-08');OUT.mkdir(parents=True,exist_ok=True)
EXAMPLES=json.loads((ROOT/'json-schema-examples.json').read_text())['cases']
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors=[];external=[];mutations=[];layouts=[];checks=[];contrasts=[]

def guard(route):
    if route.request.url==ADS:route.fulfill(content_type='application/javascript',body='/* Example QA: no live ads. */')
    elif route.request.url.startswith((base+'/', 'blob:', 'data:')):route.continue_()
    else:external.append(route.request.url);route.abort()

def open_examples(page):
    if not page.locator('#jschema-examples').evaluate('el=>el.open'):page.locator('#jschema-examples>summary').click()

def report(page):
    expect(page.locator('#jschema-cancel')).to_be_disabled(timeout=15000)
    raw=page.locator('#jschema-report').text_content();assert raw,page.locator('#jschema-status').inner_text();return json.loads(raw)

def selected(page,id):return page.locator(id).evaluate('el=>el.value.slice(el.selectionStart,el.selectionEnd)')

try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1440,'height':1000},reduced_motion='reduce')
        ctx.route('**/*',guard);ctx.on('page',lambda pg:pg.on('pageerror',lambda e:errors.append(str(e))));ctx.on('request',lambda r:mutations.append(r.url) if r.method not in ['GET','HEAD'] else None)
        page=ctx.new_page();page.set_default_timeout(15000)
        for route in ['json-minify','json-compare']:
            deep=ctx.new_page();deep.goto(base+'/'+route+'/#jschema-case-extra-field');expect(deep.locator('#jschema-case-select')).to_have_value('extra-field');expect(deep.locator('[data-schema-example-panel="extra-field"]')).to_be_visible();expect(deep.locator('#jschema-report')).to_have_text('');expect(deep.locator('#jschema-formats')).not_to_be_checked()
            deep.evaluate("location.hash='jschema-case-email-format'");expect(deep.locator('#jschema-case-select')).to_have_value('email-format');expect(deep.locator('#jschema-report')).to_have_text('');expect(deep.locator('#jschema-formats')).not_to_be_checked();deep.evaluate("location.hash='%E0%A4%A'");expect(deep.locator('#jschema-case-select')).to_have_value('email-format');deep.close()
        for route in ['json-minify','json-compare']:
            page.goto(base+'/'+route+'/'+('#json-patch' if route=='json-compare' else '#json-schema'));expect(page.locator('#jschema-case-select')).to_be_enabled()
            if route=='json-compare':
                page.locator('#jpatch-apply').click();page.locator('#jpatch-schema').click();source=[page.locator('#compare-'+side).input_value() for side in ['left','right']];patch=page.locator('#jpatch-result').text_content();input='#patch-schema-instance'
            else:page.locator('#json-input').fill('{"sentinel":"keep"}');input='#json-input'
            page.locator('#jschema-input').fill('{}');page.locator('#jschema-run').click();assert report(page)['valid'] is True
            open_examples(page);url=page.url
            for example in EXAMPLES:
                before=[page.locator(s).input_value() for s in [input,'#jschema-input']];before_report=page.locator('#jschema-report').text_content()
                page.locator('#jschema-case-select').select_option(example['id']);expect(page.locator('[data-schema-example-panel]:visible')).to_have_count(1)
                expect(page.locator(f'[data-schema-example-panel="{example["id"]}"]')).to_be_visible();expect(page.locator('#jschema-case-settings')).to_contain_text('Preview only')
                assert before==[page.locator(s).input_value() for s in [input,'#jschema-input']];assert page.locator('#jschema-report').text_content()==before_report
                page.locator('#jschema-case-invalid').click();r=report(page);assert r['valid'] is False
                assert r['issues'][0]['keyword']==example['expected']['keyword'] and r['issues'][0]['instanceTarget']==example['expected']['instanceTarget']
                expect(page.locator(input)).to_have_value(example['invalid']);expect(page.locator('#jschema-input')).to_have_value(example['schema']);expect(page.locator('#jschema-dialect')).to_have_value('auto')
                assert page.locator('#jschema-formats').is_checked()==example['options']['formats']
                assert r['dialect']==('draft7' if example['id']=='email-format' else '2020-12')
                page.locator('[data-schema-locate=instance]').click();assert selected(page,input)==example['expected']['selectedInstance'],example['id']
                page.locator('[data-schema-locate=schema]').click();assert selected(page,'#jschema-input')==example['expected']['selectedSchema'],example['id']
                page.locator('#jschema-search').fill('no matching issue');page.locator('#jschema-case-valid').click();assert report(page)['valid'] is True
                expect(page.locator('#jschema-search')).to_have_value('');expect(page.locator(input)).to_have_value(example['valid'])
                if route=='json-compare':
                    assert source==[page.locator('#compare-'+side).input_value() for side in ['left','right']];expect(page.locator('#jpatch-result')).to_have_text(patch)
                assert page.url==url;checks.append([route,example['id']])
            # Selecting another preview does not alter a completed verdict or assertion options.
            page.locator('#jschema-case-select').select_option('nullable-required');expect(page.locator('#jschema-formats')).to_be_checked();assert report(page)['valid'] is True
            page.locator('#jschema-case-invalid').click();assert report(page)['valid'] is False;expect(page.locator('#jschema-formats')).not_to_be_checked()
        # A pending schema file cannot be overwritten by selecting a preview, and loading is disabled.
        page.goto(base+'/json-minify/');expect(page.locator('#jschema-case-select')).to_be_enabled();open_examples(page)
        page.evaluate('''()=>{const native=File.prototype.arrayBuffer;File.prototype.arrayBuffer=async function(){if(this.name==='slow-example-schema.json')await new Promise(resolve=>window.releaseExampleRead=resolve);const value=await native.call(this);window.exampleReadDone=true;return value;};}''')
        page.locator('#jschema-file').set_input_files({'name':'slow-example-schema.json','mimeType':'application/json','buffer':b'{"type":"number"}'})
        expect(page.locator('#jschema-case-invalid')).to_be_disabled();before=page.locator('#json-input').input_value();page.locator('#jschema-case-select').select_option('email-format');expect(page.locator('#json-input')).to_have_value(before)
        page.evaluate('window.releaseExampleRead()');page.wait_for_function('window.exampleReadDone');expect(page.locator('#jschema-input')).to_have_value('{"type":"number"}');expect(page.locator('#jschema-case-invalid')).to_be_enabled()
        # An older worker result cannot overwrite a newly loaded example's live check.
        delayed=ctx.new_page();delayed.add_init_script('''(()=>{const Native=Worker;window.exampleReplies=[];window.Worker=class extends Native{set onmessage(handler){super.onmessage=event=>{if(event.data.type==='result')window.exampleReplies.push(()=>handler(event));else handler(event);};}};})();''')
        delayed.goto(base+'/json-minify/');expect(delayed.locator('#jschema-case-select')).to_be_enabled();open_examples(delayed);delayed.locator('#jschema-case-invalid').click();delayed.wait_for_function('window.exampleReplies.length===1')
        delayed.locator('#jschema-case-select').select_option('nullable-required');delayed.locator('#jschema-case-valid').click();delayed.wait_for_function('window.exampleReplies.length===2');delayed.evaluate('window.exampleReplies[0]()');expect(delayed.locator('#jschema-report')).to_have_text('');delayed.evaluate('window.exampleReplies[1]()');assert report(delayed)['valid'] is True;expect(delayed.locator('#json-input')).to_have_value('{\n  "nickname": null\n}');delayed.close()
        unavailable=ctx.new_page();unavailable.add_init_script('window.Worker=undefined');unavailable.goto(base+'/json-minify/');expect(unavailable.locator('#jschema-case-select')).to_be_enabled();open_examples(unavailable);unavailable.locator('#jschema-case-valid').click();expect(unavailable.locator('#jschema-error')).to_contain_text('unavailable');expect(unavailable.locator('#jschema-report')).to_have_text('');unavailable.close()
        assert set(page.evaluate('Object.keys(localStorage)'))<={'parsecove.theme.v1'}
        scan=(ROOT/'tests/theme_contrast.js').read_text()
        for width in [320,390,768,1440]:
            for theme in ['light','dark']:
                for route in ['json-minify','json-compare']:
                    page.set_viewport_size({'width':width,'height':1000});page.goto(base+'/'+route+'/#jschema-case-array-ref');expect(page.locator('#jschema-case-select')).to_be_enabled();page.locator(f'[data-site-theme="{theme}"]').click();open_examples(page);page.locator('#jschema-case-select').select_option('array-ref');page.locator('#jschema-case-invalid').click();assert report(page)['valid'] is False
                    page.locator('[data-schema-example-panel="array-ref"] .schema-example-sources>summary').click()
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,theme,route)
                    contrast=page.evaluate(scan);assert not contrast['failures'],(width,theme,route,contrast['failures']);contrasts.append(contrast['checks']);layouts.append([width,theme,route])
                    if width in [390,1440] and route=='json-minify':page.locator('#jschema-examples').screenshot(path=str(OUT/f'examples-{theme}-{width}.png'))
        ctx.close();nojs=browser.new_context(java_script_enabled=False,reduced_motion='reduce');nojs.route('**/*',guard);static=nojs.new_page();static.goto(base+'/json-minify/');open_examples(static);expect(static.locator('[data-schema-example-panel]:visible')).to_have_count(6);expect(static.locator('#jschema-case-select')).to_be_disabled();expect(static.locator('#jschema-case-invalid')).to_be_disabled();assert 'debug/trace' in static.locator('#jschema-case-panels').text_content();nojs.close();browser.close()
finally:server.shutdown();server.server_close()
assert not errors and not external and not mutations,(errors,external,mutations)
r={'case_checks_on_both_routes':len(checks),'public_case_deep_links_preview_only':True,'real_passing_and_failing_worker_verdicts':True,'exact_instance_and_schema_locations':True,'preview_only_selection_and_explicit_replacement':True,'comparison_sources_and_patch_result_retained':True,'format_and_dialect_options_correct':True,'file_and_worker_race_guards':True,'no_worker_has_no_verdict':True,'no_js_six_complete_cases':True,'responsive_theme_layouts':len(layouts),'contrast_checks':sum(contrasts),'page_errors':errors,'external_requests':external,'input_uploads':mutations}
(OUT/'examples-browser.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
