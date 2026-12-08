"""Complete-source JSON Patch and explicit repair browser checks, with ads mocked."""
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import json,re
from playwright.sync_api import sync_playwright,expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-patch-repair-qa-2026-12-07');OUT.mkdir(exist_ok=True)
PATCH=json.loads((ROOT/'json-patch-case.json').read_text());REPAIR=json.loads((ROOT/'json-repair-case.json').read_text())
SCAN=(ROOT/'tests/theme_contrast.js').read_text()
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors=[];external=[];mutations=[];layouts=[];contrasts=[]
def activate(page,task):
    if page.locator('#compare-tasks').count():page.locator('[data-compare-task="'+task+'"]').click()
def open_rules(page):
    if not page.locator('.compare-rule-options').is_visible():page.locator('#compare-shared-rules > summary').click()
def guard(route):
    url=route.request.url
    if url==ADS:route.fulfill(content_type='application/javascript',body='/* Advertising mocked for patch/repair QA. */')
    elif url.startswith((base+'/', 'data:', 'blob:')):route.continue_()
    else:external.append(url);route.abort()
def download(page,button,name):
    with page.expect_download() as pending:page.locator(button).click()
    path=OUT/name;pending.value.save_as(path);return path

def patch_inputs(page,left,right='{}'):
    page.locator('#compare-left').fill(left);page.locator('#compare-right').fill(right)
def apply(page,operations):
    activate(page,'patch');page.locator('#jpatch-input').fill(json.dumps(operations));activate(page,'patch');page.locator('#jpatch-apply').click()
def copy(page,identifier):
    page.locator('[data-copy="'+identifier+'"]').click();return page.evaluate('navigator.clipboard.readText()')
try:
 with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':1440,'height':1100},reduced_motion='reduce',color_scheme='light',permissions=['clipboard-read','clipboard-write'])
    ctx.route('**/*',guard);ctx.on('page',lambda page:page.on('pageerror',lambda e:errors.append(str(e))))
    ctx.on('request',lambda r:mutations.append(r.url) if r.method not in ['GET','HEAD'] else None)
    page=ctx.new_page();page.set_default_timeout(15000);page.goto(base+'/json-compare/#json-patch')
    expect(page.locator('#jpatch-example')).to_be_enabled();activate(page,'patch');page.locator('#jpatch-example').click()
    expect(page.locator('#jpatch-status')).to_contain_text('verified against the complete right JSON value')
    expect(page.locator('#compare-left')).to_have_value(PATCH['left']);expect(page.locator('#compare-right')).to_have_value(PATCH['right'])
    assert copy(page,'jpatch-result')==PATCH['expected']
    assert download(page,'#jpatch-download-result','case-result.json').read_text()==PATCH['expected']+'\n'
    operations=json.loads(download(page,'#jpatch-download','generated-patch.json').read_text());assert all(op['op'] in ['add','remove','replace'] for op in operations)
    report=json.loads(download(page,'#jpatch-report','patch-report.json').read_text());assert report['verified'] and 'patch' not in report and 'output' not in report
    assert copy(page,'jpatch-validated')==json.dumps(operations,separators=(',',':'))
    # Imported patches cover every RFC operation, escaped paths and independent copy containers.
    left='{"id":9007199254740993,"items":["a","c"],"box":{"n":1},"a/b":{"~key":true}}'
    patch_inputs(page,left,'not JSON: apply must not read the right side')
    operations=[{'op':'test','path':'/id','value':9007199254740993},{'op':'add','path':'/items/1','value':'b'},{'op':'copy','from':'/box','path':'/copy'},{'op':'replace','path':'/box/n','value':2},{'op':'move','from':'/items/0','path':'/items/2'},{'op':'remove','path':'/a~1b/~0key'}]
    apply(page,operations);expect(page.locator('#jpatch-error')).to_be_hidden()
    assert copy(page,'jpatch-result')=='{"id":9007199254740993,"items":["b","c","a"],"box":{"n":2},"a/b":{},"copy":{"n":1}}'
    expect(page.locator('#compare-left')).to_have_value(left)
    # A late failed test must clear all outputs and leave the original untouched.
    apply(page,operations+[{'op':'test','path':'/box/n','value':99}]);expect(page.locator('#jpatch-error')).to_contain_text('Operation 7')
    for selector in ['#jpatch-download','#jpatch-download-result','#jpatch-report','[data-copy="jpatch-result"]']:expect(page.locator(selector)).to_be_disabled()
    expect(page.locator('#jpatch-output')).to_have_value('');expect(page.locator('#compare-left')).to_have_value(left)
    # No output document is different from a JSON null result.
    patch_inputs(page,'null');apply(page,[{'op':'remove','path':''}]);expect(page.locator('#jpatch-status')).to_contain_text('no JSON document remains')
    expect(page.locator('#jpatch-download')).to_be_enabled();expect(page.locator('#jpatch-download-result')).to_be_disabled()
    apply(page,[{'op':'replace','path':'','value':None}]);assert copy(page,'jpatch-result')=='null'
    # Complete sources, rather than 500-character review previews, produce the patch.
    token='Q'*25000
    patch_inputs(page,'{"s":"old"}',json.dumps({'s':token},separators=(',',':')));activate(page,'patch');page.locator('#jpatch-generate').click()
    expect(page.locator('#jpatch-note')).to_contain_text('Display is truncated')
    assert len(page.locator('#jpatch-output').input_value())<20200
    full=download(page,'#jpatch-download-result','complete-result.json').read_text();assert json.loads(full)=={'s':token}
    assert json.loads(download(page,'#jpatch-download','complete-patch.json').read_text())[0]['value']==token
    open_rules(page);page.locator('#compare-array-mode').select_option('unordered');expect(page.locator('#jpatch-generate')).to_be_disabled();expect(page.locator('#jpatch-download')).to_be_disabled();expect(page.locator('#jpatch-apply')).to_be_enabled()
    activate(page,'patch');page.locator('#jpatch-strict').click();expect(page.locator('#compare-array-mode')).to_have_value('ordered');expect(page.locator('#compare-ignore-paths')).to_have_value('');expect(page.locator('#jpatch-generate')).to_be_enabled()
    open_rules(page);page.locator('#compare-ignore-paths').fill('/s');expect(page.locator('#jpatch-generate')).to_be_disabled();activate(page,'patch');page.locator('#jpatch-strict').click()
    activate(page,'patch');page.locator('#jpatch-generate').click();activate(page,'patch');page.locator('#jpatch-input').fill('[]');expect(page.locator('#jpatch-download')).to_be_disabled()
    activate(page,'patch');page.locator('#jpatch-apply').click();page.locator('#compare-right').fill('{}');expect(page.locator('#jpatch-download')).to_be_disabled()
    # A slow file read blocks actions. New text cancels it and cannot be overwritten later.
    page.evaluate("""()=>{const native=File.prototype.arrayBuffer;File.prototype.arrayBuffer=async function(){if(this.name==='slow.json')await new Promise(r=>window.releaseFileRead=r);const value=await native.call(this);window.fileReadReleased=true;return value}}""")
    page.locator('#compare-left-file').set_input_files({'name':'slow.json','mimeType':'application/json','buffer':b'{"stale":true}'})
    expect(page.locator('#jpatch-apply')).to_be_disabled();expect(page.locator('#jpatch-generate')).to_be_disabled();expect(page.locator('#jpatch-input')).to_be_disabled()
    page.locator('#compare-left').fill('{"fresh":true}');expect(page.locator('#jpatch-apply')).to_be_enabled();page.evaluate('window.releaseFileRead()');page.wait_for_function('window.fileReadReleased');expect(page.locator('#compare-left')).to_have_value('{"fresh":true}')
    apply(page,[{'op':'test','path':'/fresh','value':True}]);expect(page.locator('#jpatch-error')).to_be_hidden()
    # JSON Patch vs Merge Patch examples remain static, complete and explicit about their formats.
    page.locator('#json-patch-vs-merge-patch summary').click();expect(page.locator('#json-patch-vs-merge-patch')).to_contain_text('{"list":[9]}')
    expect(page.locator('#json-patch-vs-merge-patch')).to_contain_text('separate Merge Patch panel')
    page.goto(base+'/json-minify/#json-repair');expect(page.locator('#jr-example')).to_be_enabled();url=page.url;canonical=page.locator('link[rel=canonical]').get_attribute('href')
    page.locator('#jr-example').click();expect(page.locator('#json-input')).to_have_value(REPAIR['input']);expect(page.locator('#jr-output')).to_have_value(REPAIR['expected']);expect(page.locator('#jr-rows tr')).to_have_count(3)
    assert copy(page,'jr-complete')==REPAIR['expected']
    assert download(page,'#jr-download','repair-candidate.json').read_text()==REPAIR['expected']
    report=json.loads(download(page,'#jr-report','repair-report.json').read_text());assert report['valid'] and len(report['edits'])==3
    assert all('originalPreview' not in edit and 'replacement' not in edit for edit in report['edits'])
    page.locator('#jr-adopt').click();expect(page.locator('#json-input')).to_have_value(REPAIR['expected']);expect(page.locator('#json-output')).to_have_value(REPAIR['expected'])
    expect(page.locator('#jr-download')).to_be_disabled();expect(page.locator('#jr-output')).to_have_value('')
    page.locator('#jp-query').fill('$.id');page.locator('#jp-run').click();expect(page.locator('#jp-output')).to_have_value('[\n9007199254740993\n]')
    page.locator('#jr-example').click();page.locator('#jr-trailing').uncheck();expect(page.locator('#jr-output')).to_have_value('');page.locator('#jr-preview').click();expect(page.locator('#jr-error')).to_be_visible();expect(page.locator('#jr-adopt')).to_be_disabled()
    page.locator('#jr-trailing').check();page.locator('#jr-preview').click();expect(page.locator('#jr-download')).to_be_enabled()
    # Strict original validation is still strict and clears a prior repair candidate.
    page.locator('#json-modes [data-mode="validate"]').click();page.locator('#json-run').click();expect(page.locator('#json-error')).to_be_visible();expect(page.locator('#jr-download')).to_be_disabled();expect(page.locator('#json-input')).to_have_value(REPAIR['input'])
    for raw in ['[,]','{"a":,}','{"a":1,"a":2,}','{"a":1','{"a":"truncated',"{'a':1}",'{a:1}']:
        page.locator('#json-input').fill(raw);page.locator('#jr-preview').click();expect(page.locator('#jr-error')).to_be_visible();expect(page.locator('#jr-adopt')).to_be_disabled();expect(page.locator('#jr-download')).to_be_disabled();expect(page.locator('#json-input')).to_have_value(raw)
    raw='/*header*/{"html":"<img src=x onerror=alert(1)>","s":"https://a/*b*/","n":1e+500,}'
    page.locator('#json-input').fill(raw);page.locator('#jr-preview').click();expect(page.locator('#jr-error')).to_be_hidden();assert copy(page,'jr-complete')==' {"html":"<img src=x onerror=alert(1)>","s":"https://a/*b*/","n":1e+500}'
    assert page.locator('#jr-rows img').count()==0;expect(page.locator('#json-input')).to_have_value(raw)
    page.evaluate("""()=>{const native=File.prototype.arrayBuffer;File.prototype.arrayBuffer=async function(){if(this.name==='slow.json')await new Promise(r=>window.releaseFileRead=r);const value=await native.call(this);window.fileReadReleased=true;return value}}""")
    page.locator('#json-file').set_input_files({'name':'slow.json','mimeType':'application/json','buffer':b'{"stale":true}'})
    expect(page.locator('#jr-preview')).to_be_disabled();expect(page.locator('#jr-fence')).to_be_disabled();expect(page.locator('#jr-download')).to_be_disabled()
    page.locator('#json-input').fill('{"fresh":true,}');expect(page.locator('#jr-preview')).to_be_enabled();page.locator('#jr-preview').click();page.evaluate('window.releaseFileRead()');page.wait_for_function('window.fileReadReleased');expect(page.locator('#json-input')).to_have_value('{"fresh":true,}');expect(page.locator('#jr-output')).to_have_value('{"fresh":true}')
    assert page.url==url and page.locator('link[rel=canonical]').get_attribute('href')==canonical
    assert set(page.evaluate('Object.keys(localStorage)')) <= {'parsecove.theme.v1'}
    # Expanded cases, error messages and edit rows are audited in both site themes.
    for route,section,loader in [('/json-compare/','#json-patch','#jpatch-example'),('/json-minify/','#json-repair','#jr-example')]:
      for theme in ['light','dark']:
       for width in [320,390,768,1440]:
        page.set_viewport_size({'width':width,'height':1000});page.goto(base+route);page.locator(f'[data-site-theme="{theme}"]').click();activate(page,'patch' if loader.startswith('#jpatch') else 'merge');page.locator(loader).click()
        page.locator(section+' details').evaluate_all('elements=>elements.forEach(el=>el.open=true)')
        page.locator(section).scroll_into_view_if_needed();page.evaluate('document.fonts.ready')
        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(route,theme,width)
        result=page.evaluate(SCAN);assert not result['failures'],(route,theme,width,result['failures']);contrasts.append(result['checks']);layouts.append([route,theme,width])
        if width in [390,1440]:page.locator(section).screenshot(path=str(OUT/f'{section[1:]}-{theme}-{width}.png'))
    ctx.close()
    nojs=browser.new_context(java_script_enabled=False,reduced_motion='reduce',viewport={'width':390,'height':900});nojs.route('**/*',guard);static=nojs.new_page()
    static.goto(base+'/json-compare/#json-patch');expect(static.locator('#jpatch-apply')).to_be_disabled();static.locator('#json-patch>.worked-operation-case summary').first.click(force=True);expect(static.locator('#json-patch')).to_contain_text(PATCH['expected'])
    static.goto(base+'/json-minify/#json-repair');expect(static.locator('#jr-preview')).to_be_disabled();static.locator('#json-repair>.worked-operation-case summary').click(force=True);expect(static.locator('#json-repair')).to_contain_text(REPAIR['expected'])
    nojs.close();browser.close()
finally:
    server.shutdown();server.server_close()
assert not errors and not external and not mutations,(errors,external,mutations)
report={'complete_source_generation_verification_copy_download':True,'six_operations_atomic_failure_root_removal':True,'strict_rule_gate_explicit_reset':True,'original_inputs_retained':True,'preview_truncated_full_result_exported':True,'repair_valid_candidate_exact_tokens_explicit_adoption':True,'unsupported_repairs_blocked':True,'stale_outputs_file_races':True,'no_input_storage_uploads_or_share_url_changes':True,'patch_vs_merge_complete_cases':True,'no_js_readable_examples':True,'responsive_theme_layouts':len(layouts),'rendered_contrast_checks':sum(contrasts),'page_errors':errors,'external_requests':external,'input_uploads':mutations}
(OUT/'browser-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
