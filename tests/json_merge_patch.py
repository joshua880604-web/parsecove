"""Explicit Merge Patch format, complete exports and state isolation in real browsers."""
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import json
from playwright.sync_api import sync_playwright,expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-merge-patch-qa-2026-12-07');OUT.mkdir(exist_ok=True)
CASE=json.loads((ROOT/'json-merge-patch-case.json').read_text());SCAN=(ROOT/'tests/theme_contrast.js').read_text()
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
    if url==ADS:route.fulfill(content_type='application/javascript',body='/* Advertising mocked for Merge Patch QA. */')
    elif url.startswith((base+'/', 'data:', 'blob:')):route.continue_()
    else:external.append(url);route.abort()
def download(page,button,name):
    with page.expect_download() as pending:page.locator(button).click()
    path=OUT/name;pending.value.save_as(path);return path
def inputs(page,left,right='{}'):
    page.locator('#compare-left').fill(left);page.locator('#compare-right').fill(right)
def apply(page,raw):
    activate(page,'merge');page.locator('#jmp-input').fill(raw);activate(page,'merge');page.locator('#jmp-apply').click()
def copy(page,identifier):
    page.locator('[data-copy="'+identifier+'"]').click();return page.evaluate('navigator.clipboard.readText()')
try:
 with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':1440,'height':1100},reduced_motion='reduce',color_scheme='light',permissions=['clipboard-read','clipboard-write'])
    ctx.route('**/*',guard);ctx.on('page',lambda page:page.on('pageerror',lambda e:errors.append(str(e))))
    ctx.on('request',lambda r:mutations.append(r.url) if r.method not in ['GET','HEAD'] else None)
    page=ctx.new_page();page.set_default_timeout(15000)
    page.add_init_script("""(()=>{const create=URL.createObjectURL;window.qaBlobTypes=[];URL.createObjectURL=function(blob){window.qaBlobTypes.push(blob.type);return create.call(this,blob)}})()""")
    page.goto(base+'/json-compare/#merge-patch');expect(page.locator('#jmp-example')).to_be_enabled()
    canonical=page.locator('link[rel=canonical]').get_attribute('href');activate(page,'merge');page.locator('#jmp-example').click()
    expect(page.locator('#jmp-status')).to_contain_text('verified against the complete right JSON value')
    expect(page.locator('#compare-left')).to_have_value(CASE['left']);expect(page.locator('#compare-right')).to_have_value(CASE['right'])
    assert copy(page,'jmp-result')==CASE['expected'] and copy(page,'jmp-validated')==CASE['patch']
    assert download(page,'#jmp-download','merge-patch.json').read_text()==CASE['patch']+'\n'
    assert page.evaluate('window.qaBlobTypes.at(-1)')=='application/merge-patch+json;charset=utf-8'
    assert download(page,'#jmp-download-result','merge-result.json').read_text()==CASE['expected']+'\n'
    report=json.loads(download(page,'#jmp-report','merge-report.json').read_text());assert report['verified'] and report['summary']['deletedMembers']==1 and report['summary']['arrayReplacements']==1
    assert 'patch' not in report and 'output' not in report
    expect(page.locator('#jmp-impact')).to_contain_text('1 existing member removed')
    # Applying reads only the left source. Null deletes a member, but root null is a real JSON result.
    inputs(page,'{"keep":null,"remove":1,"array":[1,2]}','invalid right input')
    apply(page,'{"remove":null,"missing":null,"array":[9]}');assert copy(page,'jmp-result')=='{"keep":null,"array":[9]}'
    expect(page.locator('#jmp-impact')).to_contain_text('1 deletion request for absent members')
    apply(page,'null');assert copy(page,'jmp-result')=='null';expect(page.locator('#jmp-download-result')).to_be_enabled()
    apply(page,'{}');assert copy(page,'jmp-result')=='{"keep":null,"remove":1,"array":[1,2]}'
    inputs(page,'null');apply(page,'{}');assert copy(page,'jmp-result')=='{}'
    # The same operations-looking array intentionally means different things in the two explicit formats.
    inputs(page,'{"a":1}');operations='[{"op":"remove","path":"/a"}]';apply(page,operations)
    assert copy(page,'jmp-result')==operations
    activate(page,'patch');page.locator('#jpatch-input').fill(operations);activate(page,'patch');page.locator('#jpatch-apply').click();assert copy(page,'jpatch-result')=='{}'
    expect(page.locator('#jmp-output')).to_have_value(operations)
    # Invalid merge text clears only its own artifacts. Editing a source invalidates both formats.
    apply(page,'{"a":null,"a":1}');expect(page.locator('#jmp-error')).to_contain_text('Duplicate JSON key')
    for selector in ['#jmp-download','#jmp-download-result','#jmp-report','[data-copy="jmp-result"]']:expect(page.locator(selector)).to_be_disabled()
    expect(page.locator('#jpatch-download')).to_be_enabled();page.locator('#compare-left').fill('{}');expect(page.locator('#jpatch-download')).to_be_disabled()
    # A nonrepresentable object null update points to the existing exact-operation workflow.
    activate(page,'merge');page.locator('#jmp-null-example').click();expect(page.locator('#jmp-error')).to_contain_text('/status');expect(page.locator('#jmp-error')).to_contain_text('Use JSON Patch instead')
    expect(page.locator('#jmp-download')).to_be_disabled();expect(page.locator('#compare-left')).to_have_value(CASE['nullLeft']);expect(page.locator('#compare-right')).to_have_value(CASE['nullRight'])
    page.locator('#merge-patch a[href="#json-patch"]').click();activate(page,'patch');page.locator('#jpatch-generate').click();assert copy(page,'jpatch-result')==CASE['nullRight']
    expect(page.locator('#jmp-download')).to_be_disabled()
    # No silent ignoring of selected comparison rules.
    activate(page,'merge');page.locator('#jmp-example').click();open_rules(page);page.locator('#compare-array-mode').select_option('unordered');expect(page.locator('#jmp-generate')).to_be_disabled();expect(page.locator('#jmp-download')).to_be_disabled();expect(page.locator('#jmp-apply')).to_be_enabled()
    activate(page,'merge');page.locator('#jmp-strict').click();expect(page.locator('#compare-array-mode')).to_have_value('ordered');expect(page.locator('#jmp-generate')).to_be_enabled()
    open_rules(page);page.locator('#compare-ignore-paths').fill('/profile');expect(page.locator('#jmp-generate')).to_be_disabled();activate(page,'merge');page.locator('#jmp-strict').click();expect(page.locator('#compare-ignore-paths')).to_have_value('')
    activate(page,'merge');page.locator('#jmp-generate').click();activate(page,'merge');page.locator('#jmp-input').fill('{}');expect(page.locator('#jmp-download')).to_be_disabled()
    # Long display previews never truncate the complete patch or result artifact.
    token='PRIVATE_MERGE_RESULT_'+'x'*25000;right='{"id":9007199254740993,"value":"'+token+'"}'
    inputs(page,'{}',right);activate(page,'merge');page.locator('#jmp-generate').click();expect(page.locator('#jmp-note')).to_contain_text('Display is truncated')
    assert len(page.locator('#jmp-output').input_value())<20200
    assert download(page,'#jmp-download-result','complete-result.json').read_text()==right+'\n'
    assert download(page,'#jmp-download','complete-patch.json').read_text()==right+'\n'
    url=page.url;page.locator('.share-trigger').click();expect(page.locator('#share-url')).to_have_value('https://parsecove.com/json-compare/');page.locator('#share-close').click()
    assert token not in page.url and page.url==url and page.locator('link[rel=canonical]').get_attribute('href')==canonical
    # A file read cannot apply stale inputs or overwrite newer typed text.
    page.evaluate("""()=>{const native=File.prototype.arrayBuffer;File.prototype.arrayBuffer=async function(){if(this.name==='slow.json')await new Promise(r=>window.releaseFileRead=r);const value=await native.call(this);window.fileReadReleased=true;return value}}""")
    page.locator('#compare-left-file').set_input_files({'name':'slow.json','mimeType':'application/json','buffer':b'{"stale":true}'})
    expect(page.locator('#jmp-apply')).to_be_disabled();expect(page.locator('#jmp-input')).to_be_disabled();expect(page.locator('#jmp-download')).to_be_disabled()
    page.locator('#compare-right').fill('{"fresh":true}');expect(page.locator('#jmp-generate')).to_be_disabled()
    page.locator('#compare-left').fill('{"fresh":false}');expect(page.locator('#jmp-generate')).to_be_enabled();page.evaluate('window.releaseFileRead()');page.wait_for_function('window.fileReadReleased')
    expect(page.locator('#compare-left')).to_have_value('{"fresh":false}');activate(page,'merge');page.locator('#jmp-generate').click();assert copy(page,'jmp-result')=='{"fresh":true}'
    assert set(page.evaluate('Object.keys(localStorage)')) <= {'parsecove.theme.v1'}
    for theme in ['light','dark']:
     for width in [320,390,768,1440]:
      for boundary in [False,True]:
       page.set_viewport_size({'width':width,'height':1000});page.goto(base+'/json-compare/#merge-patch');page.locator(f'[data-site-theme="{theme}"]').click();activate(page,'merge');page.locator('#jmp-null-example' if boundary else '#jmp-example').click()
       page.locator('#merge-patch details').evaluate_all('elements=>elements.forEach(el=>el.open=true)');page.locator('#merge-patch').scroll_into_view_if_needed();page.evaluate('document.fonts.ready')
       assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(theme,width,boundary)
       contrast=page.evaluate(SCAN);assert not contrast['failures'],(theme,width,boundary,contrast['failures']);contrasts.append(contrast['checks']);layouts.append([theme,width,boundary])
       if width in [390,1440] and not boundary:page.locator('#merge-patch').screenshot(path=str(OUT/f'merge-patch-{theme}-{width}.png'))
    ctx.close()
    nojs=browser.new_context(java_script_enabled=False,reduced_motion='reduce',viewport={'width':390,'height':900});nojs.route('**/*',guard);static=nojs.new_page();static.goto(base+'/json-compare/#merge-patch')
    expect(static.locator('#jmp-generate')).to_be_disabled();expect(static.locator('#jmp-apply')).to_be_disabled();expect(static.locator('#jmp-input')).to_be_disabled()
    static.locator('#merge-patch>.worked-operation-case summary').first.click(force=True);expect(static.locator('#merge-patch')).to_contain_text(CASE['expected'])
    nojs.close();browser.close()
finally:
    server.shutdown();server.server_close()
assert not errors and not external and not mutations,(errors,external,mutations)
report={'generated_verified_exact_tokens_copy_download':True,'complete_exports_truncated_preview':True,'explicit_formats_and_mime':True,'object_null_deletion_root_null_value':True,'unrepresentable_null_rejected_with_json_patch_alternative':True,'strict_rule_gate':True,'source_panel_and_file_invalidation':True,'no_uploads_input_storage_or_shared_input':True,'static_complete_examples':True,'responsive_theme_layouts':len(layouts),'rendered_contrast_checks':sum(contrasts),'page_errors':errors,'unexpected_requests':external,'input_uploads':mutations}
(OUT/'browser-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
