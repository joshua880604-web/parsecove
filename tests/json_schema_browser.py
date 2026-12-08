"""Local schema workers, exact source locations, cancellation, limits and privacy."""
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import json,re
from playwright.sync_api import sync_playwright,expect
from serve_embed import Site
ROOT=Path(__file__).resolve().parents[1];OUT=Path('/workspace/work/parsecove-tasks-schema-qa-2026-12-08');CASE=json.loads((ROOT/'json-schema-case.json').read_text());SCAN=(ROOT/'tests/theme_contrast.js').read_text()
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors=[];external=[];mutations=[];layouts=[];contrasts=[]
def guard(route):
 if route.request.url==ADS:route.fulfill(content_type='application/javascript',body='/* Schema QA ad loader mocked. */')
 elif route.request.url.startswith((base+'/', 'data:', 'blob:')):route.continue_()
 else:external.append(route.request.url);route.abort()
def check(page,state):
 page.locator('#jschema-run').click();expect(page.locator('#jschema-cancel')).to_be_disabled(timeout=15000);report=page.locator('#jschema-report').text_content();assert report, page.locator('#jschema-status').inner_text();r=json.loads(report);assert r['state']==state,r;return r
def selection(page,id):return page.locator(id).evaluate('el=>el.value.slice(el.selectionStart,el.selectionEnd)')
try:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
  ctx=browser.new_context(viewport={'width':1440,'height':1100},reduced_motion='reduce',permissions=['clipboard-read','clipboard-write']);ctx.route('**/*',guard);ctx.on('page',lambda page:page.on('pageerror',lambda e:errors.append(str(e))));ctx.on('request',lambda r:mutations.append(r.url) if r.method not in ['GET','HEAD'] else None)
  page=ctx.new_page();page.set_default_timeout(15000);page.goto(base+'/json-minify/#json-schema');expect(page.locator('#jschema-run')).to_be_enabled();original=page.locator('#json-input').input_value();output=page.locator('#json-output').input_value();url=page.url
  r=check(page,'precision-unsupported');assert r['valid'] is None;expect(page.locator('#json-input')).to_have_value(original);expect(page.locator('#json-output')).to_have_value(output)
  page.locator('[data-schema-locate=instance]').click();assert selection(page,'#json-input')=='9007199254740993'
  page.locator('#jschema-example-invalid').click();expect(page.locator('#jschema-cancel')).to_be_disabled();r=json.loads(page.locator('#jschema-report').text_content());assert r['valid'] is False and r['issues'][0]['instancePath']==CASE['expected']['instancePath']
  page.locator('[data-schema-locate=instance]').click();assert selection(page,'#json-input')=='0'
  page.locator('[data-schema-locate=schema]').click();assert selection(page,'#jschema-input')=='1'
  expect(page.locator('#json-input')).to_have_value(CASE['invalid']);expect(page.locator('#jschema-input')).to_have_value(CASE['schema'])
  page.locator('[data-copy=jschema-report]').click();assert json.loads(page.evaluate('navigator.clipboard.readText()'))==r
  with page.expect_download() as pending:page.locator('#jschema-download').click()
  pending.value.save_as(OUT/'validation-report.json');assert json.loads((OUT/'validation-report.json').read_text())==r
  page.locator('#jschema-example-valid').click();expect(page.locator('#jschema-cancel')).to_be_disabled();assert json.loads(page.locator('#jschema-report').text_content())['valid'] is True
  # Format assertions are explicit and never coerce the original instance.
  data=json.loads(CASE['valid']);data['customer']['email']='not-an-email';raw=json.dumps(data);page.locator('#json-input').fill(raw);assert check(page,'valid')['valid']
  page.locator('#jschema-formats').check();expect(page.locator('#jschema-download')).to_be_disabled();r=check(page,'invalid');assert r['issues'][0]['keyword']=='format';expect(page.locator('#json-input')).to_have_value(raw)
  page.locator('#jschema-input').fill('{"$schema":"http://json-schema.org/draft-07/schema#","type":"integer"}');page.locator('#json-input').fill('3');assert check(page,'valid')['dialect']=='draft7'
  page.locator('#jschema-dialect').select_option('2020-12');r=check(page,'unsupported');assert r['valid'] is None
  page.locator('#jschema-dialect').select_option('auto');page.locator('#jschema-input').fill('{"$ref":"https://example.test/never-fetch"}');assert check(page,'unsupported')['valid'] is None
  page.locator('#jschema-input').fill('{"type":"bad"}');assert check(page,'schema-error')['valid'] is None
  page.locator('#json-input').fill('{"bad":}');page.locator('#jschema-input').fill('{}');assert check(page,'instance-error')['valid'] is None
  # Alternatives produce a bounded, paginated report without claiming exhaustive data failures.
  page.locator('#json-input').fill('123');page.locator('#jschema-input').fill(json.dumps({'anyOf':[{'anyOf':[{'type':'string'},{'type':'null'},{'type':'boolean'}]} for _ in range(32)]}));r=check(page,'invalid');assert r['issuesLimited'] and len(r['issues'])==100;expect(page.locator('#jschema-issues>li')).to_have_count(10);page.locator('#jschema-next').click();expect(page.locator('#jschema-page')).to_contain_text('11–20')
  # A hostile regex runs in a cancellable worker, while the page keeps responding.
  page.locator('#json-input').fill(json.dumps('a'*80+'!'));page.locator('#jschema-input').fill('{"type":"string","pattern":"^(a+)+$"}');page.evaluate('window.schemaHeartbeats=0;window.schemaHeartbeat=setInterval(()=>schemaHeartbeats++,30)');page.locator('#jschema-run').click();expect(page.locator('#jschema-status')).to_contain_text('Checking JSON against',timeout=10000);expect(page.locator('#jschema-error')).to_contain_text('exceeded 3 seconds',timeout=7000);assert page.evaluate('window.schemaHeartbeats')>20;page.evaluate('clearInterval(window.schemaHeartbeat)');expect(page.locator('#jschema-download')).to_be_disabled()
  page.locator('#jschema-run').click();expect(page.locator('#jschema-cancel')).to_be_enabled();page.locator('#jschema-cancel').click();expect(page.locator('#jschema-status')).to_contain_text('cancelled');expect(page.locator('#jschema-download')).to_be_disabled()
  page.locator('#jschema-example-valid').click();expect(page.locator('#jschema-cancel')).to_be_disabled();assert json.loads(page.locator('#jschema-report').text_content())['valid']
  # Complete source/rule edits invalidate results and pending schema-file reads cannot overwrite them.
  page.evaluate("""()=>{const native=File.prototype.arrayBuffer;File.prototype.arrayBuffer=async function(){if(this.name==='slow-schema.json')await new Promise(resolve=>window.releaseSchemaRead=resolve);if(this.name==='slow-data.json')await new Promise(resolve=>window.releaseDataRead=resolve);const value=await native.call(this);window.schemaReadDone=true;return value}}""")
  page.locator('#json-file').set_input_files({'name':'slow-data.json','mimeType':'application/json','buffer':b'{"stale":true}'});expect(page.locator('#jschema-run')).to_be_disabled();page.locator('#jschema-input').fill('{"type":"object"}');expect(page.locator('#jschema-run')).to_be_disabled();page.locator('#json-input').fill('{"fresh":true}');page.evaluate('window.releaseDataRead()');page.wait_for_function('window.schemaReadDone');expect(page.locator('#json-input')).to_have_value('{"fresh":true}')
  page.locator('#jschema-file').set_input_files({'name':'slow-schema.json','mimeType':'application/json','buffer':b'{"type":"array"}'});expect(page.locator('#jschema-run')).to_be_disabled();page.locator('#jschema-input').fill('{"type":"object"}');page.evaluate('window.releaseSchemaRead()');page.wait_for_function('window.schemaReadDone');expect(page.locator('#jschema-input')).to_have_value('{"type":"object"}');expect(page.locator('#jschema-download')).to_be_disabled();check(page,'valid')
  # A delayed completed result cannot become current after an input edit.
  delayed=ctx.new_page();delayed.add_init_script("""(()=>{const Native=Worker;window.Worker=class extends Native{set onmessage(handler){super.onmessage=event=>{if(event.data.type==='result')window.releaseSchemaResult=()=>handler(event);else handler(event);};}};})();""");delayed.goto(base+'/json-minify/');expect(delayed.locator('#jschema-run')).to_be_enabled();delayed.locator('#jschema-example-valid').click();delayed.wait_for_function('typeof window.releaseSchemaResult==="function"');delayed.locator('#json-input').fill('{"fresh":true}');delayed.evaluate('window.releaseSchemaResult()');expect(delayed.locator('#jschema-download')).to_be_disabled();expect(delayed.locator('#jschema-report')).to_have_text('');delayed.close()
  unavailable=ctx.new_page();unavailable.add_init_script('window.Worker=undefined');unavailable.goto(base+'/json-minify/');expect(unavailable.locator('#jschema-run')).to_be_enabled();unavailable.locator('#jschema-example-valid').click();expect(unavailable.locator('#jschema-error')).to_contain_text('unavailable');expect(unavailable.locator('#json-output')).not_to_have_value('');unavailable.close()
  assert page.url==url and set(page.evaluate('Object.keys(localStorage)'))<={'parsecove.theme.v1'}
  for width in [320,390,768,1440]:
   for theme in ['light','dark']:
    for example in ['valid','invalid']:
     page.set_viewport_size({'width':width,'height':1000});page.goto(base+'/json-minify/#json-schema');expect(page.locator('#jschema-run')).to_be_enabled();page.locator(f'[data-site-theme="{theme}"]').click();page.locator('#jschema-example-'+example).click();expect(page.locator('#jschema-cancel')).to_be_disabled();assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,theme,example)
     contrast=page.evaluate(SCAN);assert not contrast['failures'],(width,theme,example,contrast['failures']);contrasts.append(contrast['checks']);layouts.append([width,theme,example])
     if width in [390,1440] and example=='invalid':page.locator('#json-schema').screenshot(path=str(OUT/f'schema-{theme}-{width}.png'))
  ctx.close();nojs=browser.new_context(java_script_enabled=False,reduced_motion='reduce');nojs.route('**/*',guard);static=nojs.new_page();static.goto(base+'/json-minify/#json-schema');expect(static.locator('#jschema-run')).to_be_disabled();expect(static.locator('#json-schema')).to_contain_text('/items/0/quantity');nojs.close();browser.close()
finally:server.shutdown();server.server_close()
assert not errors and not external and not mutations,(errors,external,mutations)
r={'exact_failure_locations_and_reports':True,'numeric_precision_no_false_verdict':True,'explicit_formats_dialects_and_no_remote_fetch':True,'worker_timeout_cancel_and_page_responsiveness':True,'file_and_worker_stale_result_guards':True,'sources_urls_storage_unchanged':True,'responsive_theme_layouts':len(layouts),'contrast_checks':sum(contrasts),'page_errors':errors,'external_requests':external,'input_uploads':mutations};(OUT/'schema-browser.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
