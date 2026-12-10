"""Editable draft isolation, per-sample checks, races and original-schema selection."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
from playwright.sync_api import sync_playwright,expect
from serve_embed import ROOT,Site,ADS

OUT=Path('/workspace/work/parsecove-schema-review-qa-2026-12-10');OUT.mkdir(exist_ok=True)
SCAN=(ROOT/'tests/theme_contrast.js').read_text();PRIVATE='PRIVATE_REVIEW_7291'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors,external,uploads,requests,layouts,contrasts=[],[],[],[],[],[]
def guard(route):
    url=route.request.url
    if url==ADS:route.fulfill(content_type='application/javascript',body='/* Ads mocked for schema review QA. */')
    elif url.startswith((base+'/', 'data:','blob:','about:')):route.continue_()
    else:external.append(url);route.abort()
def setup(context):
    context.route('**/*',guard);context.on('page',lambda p:p.on('pageerror',lambda e:errors.append(str(e))))
    context.on('request',lambda r:requests.append(r.url));context.on('request',lambda r:uploads.append(r.url) if r.method not in ['GET','HEAD'] else None);return context
def generate(page):
    page.locator('#sg-run').click();expect(page.locator('#sg-cancel')).to_be_disabled(timeout=15000);assert page.locator('#sg-output').input_value();return page.locator('#sg-output').input_value()
def check_samples(page,message):
    page.locator('#sg-review-run').click();expect(page.locator('#sg-review-cancel')).to_be_disabled(timeout=15000);expect(page.locator('#sg-review-status')).to_contain_text(message)
def check_trial(page,source,message):
    page.locator('#sg-trial-input').fill(source);page.locator('#sg-check').click();expect(page.locator('#sg-cancel')).to_be_disabled(timeout=15000);expect(page.locator('#sg-trial-status')).to_contain_text(message)
try:
 with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    context=setup(browser.new_context(viewport={'width':1440,'height':1100},permissions=['clipboard-read','clipboard-write'],reduced_motion='reduce'))
    page=context.new_page();page.goto(base+'/json-to-json-schema/');expect(page.locator('#sg-run')).to_be_enabled();expect(page.locator('#sg-edit-copy')).to_be_disabled()
    public_samples=page.locator('#sg-review-example-input code').text_content();public_schema=page.locator('#sg-review-example-schema code').text_content()
    assert [json.loads(line)['quantity'] for line in public_samples.splitlines()]==[1,0]
    page.locator('#sg-input').fill(public_samples);page.locator('#sg-mode').select_option('jsonl');original=generate(page);url=page.url
    page.locator('#sg-edit-copy').click();expect(page.locator('#sg-review-schema')).to_be_focused();expect(page.locator('#sg-review-schema')).to_have_value(original);expect(page.locator('#sg-trial-schema')).to_have_value('edited')
    schema={'$schema':'https://json-schema.org/draft/2020-12/schema','type':'object','properties':{'id':{'type':'string'},'quantity':{'type':'integer','minimum':1}},'required':['id','quantity']}
    assert json.loads(public_schema)==schema
    edited=public_schema;page.locator('#sg-review-schema').fill(edited);expect(page.locator('#sg-output')).to_have_value(original)
    page.locator('#sg-review-case').evaluate('el=>el.open=true');page.locator('[data-copy="sg-review-example-schema"]').click();assert page.evaluate('navigator.clipboard.readText()')==edited
    check_samples(page,'2 of 2 samples checked: 1 pass, 1 fail');expect(page.locator('#sg-review-issues')).to_contain_text('source line 2');expect(page.locator('#sg-review-issues')).to_contain_text('minimum')
    with page.expect_download() as pending:page.locator('#sg-review-report-download').click()
    pending.value.save_as(OUT/'sample-check.json');report=json.loads((OUT/'sample-check.json').read_text());assert report['complete'] and report['failed']==1 and report['allSamplesMatch'] is False
    page.locator('[data-copy="sg-review-schema"]').click();assert page.evaluate('navigator.clipboard.readText()')==edited
    with page.expect_download() as pending:page.locator('#sg-review-download').click()
    pending.value.save_as(OUT/'edited-schema.json');assert (OUT/'edited-schema.json').read_text()==edited
    check_trial(page,'{"id":"003","quantity":0}','does not satisfy the edited draft')
    page.locator('#sg-trial-schema').select_option('generated');expect(page.locator('#sg-trial-download')).to_be_disabled();check_trial(page,'{"id":"003","quantity":0}','Valid against this generated schema')
    page.locator('#sg-trial-schema').select_option('edited');check_trial(page,'{"id":"003","quantity":2}','Valid against this edited draft')
    # Source edits and new generation retain hand-written rules and invalidate previous verdicts.
    page.locator('#sg-input').fill('{"id":"003","quantity":2}');expect(page.locator('#sg-review-schema')).to_have_value(edited);expect(page.locator('#sg-review-report-download')).to_be_disabled();expect(page.locator('#sg-trial-download')).to_be_disabled();expect(page.locator('#sg-download')).to_be_disabled()
    check_samples(page,'1 of 1 samples checked: 1 pass, 0 fail');generate(page);expect(page.locator('#sg-review-schema')).to_have_value(edited);expect(page.locator('#sg-review-report-download')).to_be_disabled()
    # Local refs keep their root scope; Draft 7 does not inherit the generation draft selection.
    ref_schema=json.dumps({'$schema':'http://json-schema.org/draft-07/schema#','$defs':{'order':schema},'$ref':'#/$defs/order'})
    # Nested dialect declarations are intentionally outside the existing validator scope.
    ref_schema=json.loads(ref_schema);ref_schema['$defs']['order'].pop('$schema');ref_schema=json.dumps(ref_schema)
    page.locator('#sg-review-schema').fill(ref_schema);check_samples(page,'Draft 7');check_trial(page,'{"id":"003","quantity":0}','does not satisfy the edited draft')
    # Formats are explicitly enabled and invalidate both sample and separate-document reports.
    mail_schema='{"type":"object","properties":{"email":{"type":"string","format":"email"}}}'
    page.locator('#sg-review-schema').fill(mail_schema);page.locator('#sg-input').fill('{"email":"bad"}');check_samples(page,'1 pass, 0 fail');page.locator('#sg-review-formats').check();expect(page.locator('#sg-review-report-download')).to_be_disabled();check_samples(page,'0 pass, 1 fail');check_trial(page,'{"email":"bad"}','does not satisfy the edited draft')
    page.locator('#sg-review-schema').fill('{"$ref":"https://example.test/never-fetch"}');check_samples(page,'No complete sample verdict');expect(page.locator('#sg-review-issues')).to_contain_text('unsupported')
    page.locator('#sg-review-schema').fill('{"type":"object",}');check_samples(page,'No complete sample verdict');expect(page.locator('#sg-review-issues')).to_contain_text('schema-error')
    # Editing during an in-flight worker and cancellation never restore old reports.
    pattern='**/json-schema-generator-worker.js';context.route(pattern,lambda r:r.fulfill(content_type='application/javascript',body='self.postMessage({type:"ready"});self.onmessage=()=>{};'))
    page.locator('#sg-review-schema').fill(edited);page.locator('#sg-review-run').click();expect(page.locator('#sg-review-cancel')).to_be_enabled();page.locator('#sg-review-cancel').click();expect(page.locator('#sg-review-report-download')).to_be_disabled();expect(page.locator('#sg-review-schema')).to_have_value(edited)
    page.locator('#sg-review-run').click();page.locator('#sg-review-schema').fill(edited+'\n');expect(page.locator('#sg-review-cancel')).to_be_disabled();expect(page.locator('#sg-review-report-download')).to_be_disabled()
    page.locator('#sg-trial-input').fill('{"quantity":1}');page.locator('#sg-check').click();expect(page.locator('#sg-cancel')).to_be_enabled();page.locator('#sg-review-formats').uncheck();expect(page.locator('#sg-cancel')).to_be_disabled();expect(page.locator('#sg-trial-download')).to_be_disabled()
    # Exercise the real five-second deadline independently of worker startup.
    page.locator('#sg-review-run').click();expect(page.locator('#sg-review-error')).to_contain_text('five seconds',timeout=12000);expect(page.locator('#sg-review-schema')).to_have_value(edited+'\n');context.unroute(pattern)
    context.route(pattern,lambda r:r.abort());page.locator('#sg-review-run').click();expect(page.locator('#sg-review-error')).to_contain_text('could not complete');context.unroute(pattern)
    # Pending local reads retain the copy, suppress checks, and cannot override later edits.
    page.evaluate('()=>{window.originalArrayBuffer=File.prototype.arrayBuffer;File.prototype.arrayBuffer=function(){return new Promise(resolve=>window.releaseFile=()=>resolve(new TextEncoder().encode("{\\"late\\":1}").buffer))}}')
    page.locator('#sg-file').set_input_files({'name':'slow.json','mimeType':'application/json','buffer':b'{}'});expect(page.locator('#sg-review-run')).to_be_disabled();expect(page.locator('#sg-review-schema')).to_be_disabled();page.locator('#sg-input').fill('{"fresh":1}');page.evaluate('()=>{window.releaseFile();File.prototype.arrayBuffer=window.originalArrayBuffer;}');expect(page.locator('#sg-input')).to_have_value('{"fresh":1}');expect(page.locator('#sg-review-schema')).to_have_value(edited+'\n')
    # Draft content stays out of network, sharing and browser storage, including schema annotations.
    private_schema=json.dumps({'type':'object','description':PRIVATE,'properties':{'fresh':{'type':'integer'}}});page.locator('#sg-review-schema').fill(private_schema);check_samples(page,'1 pass, 0 fail');page.locator('.share-trigger').click();expect(page.locator('#share-url')).to_have_value('https://parsecove.com/json-to-json-schema/');assert PRIVATE not in page.locator('#share-dialog').inner_text();page.keyboard.press('Escape');assert page.url==url
    for width in [320,390,768,1440]:
        page.set_viewport_size({'width':width,'height':1000})
        for theme in ['light','dark']:
            page.locator(f'[data-site-theme="{theme}"]').click();assert not page.evaluate('document.documentElement.scrollWidth>innerWidth+1'),(width,theme)
            c=page.evaluate(SCAN);assert not c['failures'],c['failures'];contrasts.append({'width':width,'theme':theme,**c});layouts.append([width,theme])
            if width in [390,1440]:page.locator('#sg-review').screenshot(path=str(OUT/f'review-{width}-{theme}.png'),animations='disabled')
    assert page.evaluate('Object.keys(localStorage)')==['parsecove.theme.v1'];assert page.evaluate('Object.keys(sessionStorage)')==[];assert all(PRIVATE not in r for r in requests)
    # Reset is explicit; generation alone never replaced the edited text above.
    fresh=generate(page);page.locator('#sg-edit-copy').click();expect(page.locator('#sg-review-schema')).to_have_value(fresh);page.locator('#sg-clear').click();expect(page.locator('#sg-review-schema')).to_have_value('');expect(page.locator('#sg-review-schema')).to_be_disabled();expect(page.locator('#sg-review-report-download')).to_be_disabled()
    static=setup(browser.new_context(java_script_enabled=False)).new_page();static.goto(base+'/json-to-json-schema/');expect(static.locator('#sg-edit-copy')).to_be_disabled();expect(static.locator('#sg-review-run')).to_be_disabled()
    browser.close()
 assert not errors and not external and not uploads,(errors,external,uploads)
 result={'original_and_edited_schema_isolation':'passed','all_source_samples_and_independent_trial_selection':'passed','refs_dialects_formats_and_no_false_verdicts':'passed','authored_draft_retention_after_source_edit_generation_cancel_and_timeout':'passed','worker_failure_and_file_races':'passed','current_draft_and_report_exports':'passed','privacy':'passed','responsive_theme_layouts':layouts,'text_contrast_checks':sum(c['checks'] for c in contrasts),'page_errors':errors,'external_requests':external,'uploads':uploads}
 (OUT/'browser-results.json').write_text(json.dumps(result,indent=2)+'\n');(OUT/'contrast-results.json').write_text(json.dumps(contrasts,indent=2)+'\n');print(json.dumps(result,indent=2))
finally:server.shutdown()
