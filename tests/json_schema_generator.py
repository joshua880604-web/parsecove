"""Real disposable workers, inference/check loop, stale-state and privacy checks."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
from playwright.sync_api import sync_playwright,expect
from serve_embed import ROOT,Site,ADS

OUT=Path('/workspace/work/parsecove-schema-generator-qa-2026-12-10');OUT.mkdir(exist_ok=True)
SCAN=(ROOT/'tests/theme_contrast.js').read_text()
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors,external,uploads,requests,layouts,contrasts=[],[],[],[],[],[]
PRIVATE='PRIVATE_SCHEMA_SAMPLE_72919'
def guard(route):
    url=route.request.url
    if url==ADS:route.fulfill(content_type='application/javascript',body='/* Ads mocked during generator QA. */')
    elif url.startswith((base+'/', 'blob:','data:','about:')):route.continue_()
    else:external.append(url);route.abort()
def setup(context):
    context.route('**/*',guard);context.on('page',lambda p:p.on('pageerror',lambda e:errors.append(str(e))))
    context.on('request',lambda r:requests.append(r.url));context.on('request',lambda r:uploads.append(r.url) if r.method not in ['GET','HEAD'] else None)
    return context
def generate(page):
    page.locator('#sg-run').click();expect(page.locator('#sg-cancel')).to_be_disabled(timeout=15000)
    assert page.locator('#sg-output').input_value(),page.locator('#sg-error').text_content()
    return json.loads(page.locator('#sg-output').input_value())
def trial(page,source,verdict):
    page.locator('#sg-trial-input').fill(source);expect(page.locator('#sg-trial-download')).to_be_disabled()
    page.locator('#sg-check').click();expect(page.locator('#sg-cancel')).to_be_disabled(timeout=15000)
    assert verdict in page.locator('#sg-trial-status').inner_text()
try:
 with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    context=setup(browser.new_context(viewport={'width':1440,'height':1100},permissions=['clipboard-read','clipboard-write'],reduced_motion='reduce'))
    page=context.new_page();page.goto(base+'/json-to-json-schema/');expect(page.locator('#sg-run')).to_be_enabled()
    assert not any('json-schema-generator-worker' in url for url in requests),'No automatic processing'
    initial=page.locator('#sg-input').input_value();schema=generate(page);assert schema['items'].get('required') is None
    expect(page.locator('#sg-input')).to_have_value(initial)
    page.locator('#sg-example-array').click();expect(page.locator('#sg-download')).to_be_disabled();assert generate(page)['items']['required']==['id','note']
    raw=page.locator('#sg-output').input_value();page.locator('[data-copy="sg-output"]').click();assert page.evaluate('navigator.clipboard.readText()')==raw
    with page.expect_download() as pending:page.locator('#sg-download').click()
    pending.value.save_as(OUT/'generated-schema.json');assert (OUT/'generated-schema.json').read_text()==raw
    trial(page,'[{"id":"003","note":null}]','Valid against')
    trial(page,'[{"id":"003"}]','does not satisfy');assert 'required' in page.locator('#sg-trial-issues').inner_text()
    with page.expect_download() as pending:page.locator('#sg-trial-download').click()
    pending.value.save_as(OUT/'check-report.json');assert json.loads((OUT/'check-report.json').read_text())['valid'] is False
    page.locator('#sg-dialect').select_option('draft7');expect(page.locator('#sg-download')).to_be_disabled();expect(page.locator('#sg-trial-download')).to_be_disabled()
    assert generate(page)['$schema']=='http://json-schema.org/draft-07/schema#'
    page.locator('#sg-example-jsonl').click();assert generate(page)['required']==['id','active'];assert '2 of 2' in page.locator('#sg-status').inner_text()
    page.locator('#sg-input').fill('{}\n\n{}');page.locator('#sg-run').click();expect(page.locator('#sg-error')).to_contain_text('line 2');expect(page.locator('#sg-download')).to_be_disabled()
    for source,message in [('9007199254740993','exact decimal'),('{"x":1,"\\u0078":2}','Duplicate JSON key'),('{"__proto__":1}','compiler scope')]:
        page.locator('#sg-mode').select_option('json');page.locator('#sg-input').fill(source);page.locator('#sg-run').click();expect(page.locator('#sg-error')).to_contain_text(message);assert page.locator('#sg-output').input_value()==''
    # Reading stays local; failed reads and superseded reads cannot publish stale content.
    page.locator('#sg-file').set_input_files({'name':'sample.jsonl','mimeType':'application/json','buffer':b'{"x":1}\n{"x":"two"}'})
    expect(page.locator('#sg-file-note')).to_contain_text('read locally');page.locator('#sg-mode').select_option('jsonl');assert generate(page)['properties']['x']['type']==['integer','string']
    before=page.locator('#sg-input').input_value();page.locator('#sg-file').set_input_files({'name':'invalid.json','mimeType':'application/json','buffer':b'\xff\xfe'})
    expect(page.locator('#sg-error')).to_contain_text('valid UTF-8');expect(page.locator('#sg-input')).to_have_value(before);expect(page.locator('#sg-download')).to_be_disabled()
    page.evaluate('''()=>{window.originalArrayBuffer=File.prototype.arrayBuffer;File.prototype.arrayBuffer=function(){return new Promise(resolve=>window.releaseFile=()=>resolve(new TextEncoder().encode('{"late":1}').buffer))}}''')
    page.locator('#sg-file').set_input_files({'name':'slow.json','mimeType':'application/json','buffer':b'{}'})
    expect(page.locator('#sg-run')).to_be_disabled();page.locator('#sg-input').fill('{"fresh":true}');page.evaluate('()=>{window.releaseFile();File.prototype.arrayBuffer=window.originalArrayBuffer;}');expect(page.locator('#sg-input')).to_have_value('{"fresh":true}')
    page.locator('#sg-mode').select_option('json');assert generate(page)['properties']['fresh']['type']=='boolean'
    # Hold the worker at startup, then cancel or edit; late results never restore exports.
    worker_pattern='**/json-schema-generator-worker.js'
    context.route(worker_pattern,lambda r:r.fulfill(content_type='application/javascript',body='/* Intentionally no ready message. */'))
    page.locator('#sg-run').click();expect(page.locator('#sg-cancel')).to_be_enabled();page.locator('#sg-cancel').click();expect(page.locator('#sg-output')).to_have_value('');expect(page.locator('#sg-download')).to_be_disabled()
    page.locator('#sg-run').click();page.locator('#sg-input').fill('{"edited":1}');expect(page.locator('#sg-cancel')).to_be_disabled();expect(page.locator('#sg-download')).to_be_disabled()
    context.unroute(worker_pattern)
    context.route(worker_pattern,lambda r:r.abort())
    page.locator('#sg-run').click();expect(page.locator('#sg-error')).to_contain_text('could not complete');expect(page.locator('#sg-download')).to_be_disabled();context.unroute(worker_pattern)
    # Inputs/results do not appear in share or feedback drafts, network URLs or storage.
    page.locator('#sg-input').fill(json.dumps({'id':PRIVATE}));generate(page);assert PRIVATE not in page.locator('#sg-output').input_value()
    page.locator('.share-trigger').click();expect(page.locator('#share-dialog')).to_be_visible();assert page.locator('#share-url').input_value()=='https://parsecove.com/json-to-json-schema/';assert PRIVATE not in page.locator('#share-dialog').inner_text();page.keyboard.press('Escape')
    assert PRIVATE not in page.url and not uploads
    for width in [320,390,768,1440]:
        page.set_viewport_size({'width':width,'height':1000})
        for theme in ['light','dark']:
            page.locator(f'[data-site-theme="{theme}"]').click();expect(page.locator('html')).to_have_attribute('data-theme',theme)
            assert not page.evaluate('document.documentElement.scrollWidth>innerWidth+1'),(width,theme)
            c=page.evaluate(SCAN);assert not c['failures'],c['failures'];contrasts.append({'width':width,'theme':theme,**c});layouts.append([width,theme])
            if width in [390,1440]:page.screenshot(path=str(OUT/f'generator-{width}-{theme}.png'),full_page=True,animations='disabled')
    assert page.evaluate('Object.keys(localStorage)')==['parsecove.theme.v1'];assert page.evaluate('Object.keys(sessionStorage)')==[]
    assert all(PRIVATE not in url for url in requests)
    # Real keyboard activation, progressive content, navigation and generated metadata.
    page.locator('#sg-run').focus();page.keyboard.press('Enter');expect(page.locator('#sg-cancel')).to_be_disabled();expect(page.locator('#sg-download')).to_be_enabled()
    static=setup(browser.new_context(java_script_enabled=False)).new_page();static.goto(base+'/json-to-json-schema/');expect(static.locator('#sg-run')).to_be_disabled();expect(static.locator('#sg-worked-case')).to_be_visible();assert static.locator('h1').count()==1
    assert static.locator('link[rel="canonical"]').get_attribute('href')=='https://parsecove.com/json-to-json-schema/'
    assert 'JSON Schema' in static.locator('#sg-worked-case').inner_text() or '$schema' in static.locator('#sg-worked-case').inner_text()
    browser.close()
 assert not errors and not external and not uploads,(errors,external,uploads)
 report={'core_flows':'passed','required_null_and_all_array_items':'passed','jsonl_samples_and_dialects':'passed','schema_copy_download_and_new_document_checks':'passed','precision_syntax_limits_and_file_races':'passed','cancellation_worker_failure_and_edit_invalidation':'passed','private_input_isolation':'passed','responsive_theme_layouts':layouts,'text_contrast_checks':sum(c['checks'] for c in contrasts),'page_errors':errors,'external_requests':external,'uploads':uploads}
 (OUT/'browser-results.json').write_text(json.dumps(report,indent=2)+'\n');(OUT/'contrast-results.json').write_text(json.dumps(contrasts,indent=2)+'\n');print(json.dumps(report,indent=2))
finally:server.shutdown()
