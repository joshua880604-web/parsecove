"""Exact sample/rule selection, retained targets, pagination and stale-source guards."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
from playwright.sync_api import sync_playwright,expect
from serve_embed import ROOT,Site,ADS

OUT=Path('/workspace/work/parsecove-schema-locations-qa-2026-12-10');OUT.mkdir(exist_ok=True)
SCAN=(ROOT/'tests/theme_contrast.js').read_text();PRIVATE='PRIVATE_LOCATION_7291'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors,external,uploads,requests,layouts,contrasts=[],[],[],[],[],[]
def guard(route):
    url=route.request.url
    if url==ADS:route.fulfill(content_type='application/javascript',body='/* Ads mocked for schema location QA. */')
    elif url.startswith((base+'/', 'data:','blob:','about:')):route.continue_()
    else:external.append(url);route.abort()
def setup(context):
    context.route('**/*',guard);context.on('page',lambda p:p.on('pageerror',lambda e:errors.append(str(e))))
    context.on('request',lambda r:requests.append(r.url));context.on('request',lambda r:uploads.append(r.url) if r.method not in ['GET','HEAD'] else None);return context
def selection(page,field):return page.locator(field).evaluate('e=>({text:e.value.slice(e.selectionStart,e.selectionEnd),start:e.selectionStart,end:e.selectionEnd})')
def review(page,message=None):
    page.locator('#sg-review-run').click();expect(page.locator('#sg-review-cancel')).to_be_disabled(timeout=15000)
    if message:expect(page.locator('#sg-review-status')).to_contain_text(message)
def trial(page,raw):
    page.locator('#sg-trial-input').fill(raw);page.locator('#sg-check').click();expect(page.locator('#sg-cancel')).to_be_disabled(timeout=15000)
def locate(page,scope,kind,index=0):page.locator(f'{scope} [data-locate-source="{kind}"]').nth(index).click()
try:
 with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    context=setup(browser.new_context(viewport={'width':1440,'height':1100},permissions=['clipboard-read','clipboard-write'],reduced_motion='reduce'))
    page=context.new_page();page.goto(base+'/json-to-json-schema/');expect(page.locator('#sg-run')).to_be_enabled();url=page.url
    source=page.locator('#sg-review-example-input code').text_content();schema=page.locator('#sg-review-example-schema code').text_content()
    page.locator('#sg-input').fill(source);page.locator('#sg-mode').select_option('jsonl');page.locator('#sg-run').click();expect(page.locator('#sg-cancel')).to_be_disabled();original=page.locator('#sg-output').input_value();page.locator('#sg-edit-copy').click();page.locator('#sg-review-schema').fill(schema)
    review(page,'1 pass, 1 fail');locate(page,'#sg-review-issues','instance');expect(page.locator('#sg-input')).to_be_focused();assert selection(page,'#sg-input')['text']=='0';expect(page.locator('#sg-review-selection')).to_contain_text('line 2')
    locate(page,'#sg-review-issues','schema');expect(page.locator('#sg-review-schema')).to_be_focused();assert selection(page,'#sg-review-schema')['text']=='1'
    expect(page.locator('#sg-input')).to_have_value(source);expect(page.locator('#sg-review-schema')).to_have_value(schema);expect(page.locator('#sg-output')).to_have_value(original)
    with page.expect_download() as pending:page.locator('#sg-review-report-download').click()
    pending.value.save_as(OUT/'exact-location-report.json');report=json.loads((OUT/'exact-location-report.json').read_text());assert report['records'][1]['issues'][0]['instanceTarget']=='/quantity';assert report['records'][1]['issues'][0]['schemaTarget']=='/properties/quantity/minimum'
    # Keyboard location action, followed by a deliberate user edit, completes the fix loop.
    button=page.locator('#sg-review-issues [data-locate-source="instance"]');button.focus();page.keyboard.press('Enter');page.keyboard.insert_text('2');expect(page.locator('#sg-review-issues')).to_be_empty();expect(page.locator('#sg-review-report-download')).to_be_disabled();expect(page.locator('#sg-review-schema')).to_have_value(schema);review(page,'2 pass, 0 fail')
    # Both selectors preserve their distinct schemas; rule navigation opens a closed edited-copy panel.
    trial(page,'{"id":"003","quantity":0}');page.locator('#sg-review').evaluate('el=>el.open=false');locate(page,'#sg-trial-issues','schema');expect(page.locator('#sg-review-schema')).to_be_focused();assert selection(page,'#sg-review-schema')['text']=='1';assert page.locator('#sg-review').evaluate('el=>el.open')
    locate(page,'#sg-trial-issues','instance');assert selection(page,'#sg-trial-input')['text']=='0'
    # Recreate a generated baseline without changing the authored draft.
    page.locator('#sg-run').click();expect(page.locator('#sg-cancel')).to_be_disabled();page.locator('#sg-trial-schema').select_option('generated');trial(page,'{"id":3,"quantity":2}')
    locate(page,'#sg-trial-issues','schema');expect(page.locator('#sg-output')).to_be_focused();assert selection(page,'#sg-output')['text']=='"string"'
    # Missing members select the existing parent; no missing value is fabricated.
    page.locator('#sg-trial-schema').select_option('edited');trial(page,'{"id":"003"}');locate(page,'#sg-trial-issues','instance');assert selection(page,'#sg-trial-input')['text']=='{"id":"003"}'
    locate(page,'#sg-trial-issues','schema');assert selection(page,'#sg-review-schema')['text']=='["id", "quantity"]' or json.loads(selection(page,'#sg-review-schema')['text'])==['id','quantity']
    # Local refs identify their actual rule, including slash/tilde/quote/control-character keys.
    key='a/b~"\n';special_schema=json.dumps({'$defs':{'rule':{'minimum':1}},'properties':{key:{'$ref':'#/$defs/rule'}}},indent=2);page.locator('#sg-review-schema').fill(special_schema);page.locator('#sg-input').fill(json.dumps({key:0},ensure_ascii=False));review(page,'0 pass, 1 fail')
    locate(page,'#sg-review-issues','instance');assert selection(page,'#sg-input')['text']=='0';locate(page,'#sg-review-issues','schema');assert selection(page,'#sg-review-schema')['text']=='1'
    # A CRLF file is normalized by the textarea, while physical sample identity remains exact.
    payload='{"id":"😀","quantity":1}\r\n{"id":"002","quantity":0}\r\n'.encode();page.locator('#sg-file').set_input_files({'name':'orders.jsonl','mimeType':'application/json','buffer':payload});expect(page.locator('#sg-file-note')).to_contain_text('read locally');page.locator('#sg-review-schema').fill(schema);review(page,'1 pass, 1 fail');locate(page,'#sg-review-issues','instance');assert selection(page,'#sg-input')['text']=='0';expect(page.locator('#sg-review-selection')).to_contain_text('line 2')
    # Pagination retains real sample numbers and does not rerun or alter the verdict.
    many='\n'.join(json.dumps({'id':str(i),'quantity':0}) for i in range(21));page.locator('#sg-input').fill(many);review(page,'0 pass, 21 fail');expect(page.locator('#sg-review-issues .sg-location-issue')).to_have_count(10)
    page.locator('#sg-review-issues [data-location-page="next"]').click();expect(page.locator('#sg-review-issues')).to_contain_text('Sample 11, source line 11');locate(page,'#sg-review-issues','instance');assert selection(page,'#sg-input')['start']==many.index('0}',many.index(json.dumps('10')))
    page.locator('#sg-review-issues [data-location-page="next"]').click();expect(page.locator('#sg-review-issues .sg-location-issue')).to_have_count(1);expect(page.locator('#sg-review-issues [data-location-page="prev"]')).to_be_focused();expect(page.locator('#sg-review-status')).to_contain_text('21 fail')
    # A clipped display pointer may name a different, real key. The exact retained target must win.
    longkey='k'*1200;decoy=longkey[:499]+'…';data={longkey:0,decoy:42};page.locator('#sg-input').fill(json.dumps(data));page.locator('#sg-review-schema').fill(json.dumps({'properties':{longkey:{'minimum':1}}}));review(page,'0 pass, 1 fail');locate(page,'#sg-review-issues','instance');assert selection(page,'#sg-input')['text']=='0'
    oversized='x'*4096;page.locator('#sg-input').fill(json.dumps({oversized:0}));page.locator('#sg-review-schema').fill(json.dumps({'properties':{oversized:{'minimum':1}}}));review(page,'0 pass, 1 fail');expect(page.locator('#sg-review-issues [data-locate-source="instance"]')).to_be_disabled();expect(page.locator('#sg-review-issues [data-locate-source="schema"]')).to_be_disabled()
    page.locator('#sg-review-schema').fill('{"type":}');review(page,'No complete sample verdict');expect(page.locator('#sg-review-issues [data-locate-source="schema"]')).to_be_disabled()
    # Programmatic stale changes are caught even without input events; no new selection or report is issued.
    page.locator('#sg-input').fill(source);page.locator('#sg-review-schema').fill(schema);review(page,'1 pass, 1 fail');page.locator('#sg-review-schema').evaluate('e=>e.value="{}"');locate(page,'#sg-review-issues','schema');expect(page.locator('#sg-review-issues')).to_be_empty();expect(page.locator('#sg-review-report-download')).to_be_disabled()
    page.locator('#sg-review-schema').fill(schema);trial(page,'{"id":"003","quantity":0}');page.locator('#sg-trial-input').evaluate('e=>e.value="{}"');locate(page,'#sg-trial-issues','instance');expect(page.locator('#sg-trial-issues')).to_be_empty();expect(page.locator('#sg-trial-download')).to_be_disabled()
    # Safe rendering, local-only data and responsive themes for the interactive issue cards.
    dangerous='<img src=x onerror=window.schemaInjected=true>';page.locator('#sg-review-schema').fill(json.dumps({'required':[dangerous]}));page.locator('#sg-input').fill(json.dumps({'secret':PRIVATE}));review(page,'0 pass, 1 fail');assert page.locator('#sg-review-issues img, #sg-review-issues script').count()==0;assert page.evaluate('window.schemaInjected!==true');page.locator('.share-trigger').click();expect(page.locator('#share-url')).to_have_value('https://parsecove.com/json-to-json-schema/');assert PRIVATE not in page.locator('#share-dialog').inner_text();page.keyboard.press('Escape')
    for width in [320,390,768,1440]:
        page.set_viewport_size({'width':width,'height':1000})
        for theme in ['light','dark']:
            page.locator(f'[data-site-theme="{theme}"]').click();assert not page.evaluate('document.documentElement.scrollWidth>innerWidth+1'),(width,theme);c=page.evaluate(SCAN);assert not c['failures'],c['failures'];contrasts.append({'width':width,'theme':theme,**c});layouts.append([width,theme])
            if width in [390,1440]:page.locator('#sg-review-issues').screenshot(path=str(OUT/f'issues-{width}-{theme}.png'),animations='disabled')
    assert page.url==url;assert page.evaluate('Object.keys(localStorage)')==['parsecove.theme.v1'];assert page.evaluate('Object.keys(sessionStorage)')==[];assert all(PRIVATE not in request for request in requests)
    browser.close()
 assert not errors and not external and not uploads,(errors,external,uploads)
 result={'batch_and_trial_exact_source_locations':'passed','original_versus_edited_schema_rules':'passed','required_parent_local_refs_escaped_keys_and_crlf':'passed','pagination_and_keyboard':'passed','clipped_and_oversized_targets':'passed','stale_snapshot_and_safe_text_guards':'passed','source_values_and_privacy':'passed','responsive_theme_layouts':layouts,'contrast_checks':sum(c['checks'] for c in contrasts),'page_errors':errors,'external_requests':external,'uploads':uploads}
 (OUT/'browser-results.json').write_text(json.dumps(result,indent=2)+'\n');(OUT/'contrast-results.json').write_text(json.dumps(contrasts,indent=2)+'\n');print(json.dumps(result,indent=2))
finally:server.shutdown()
