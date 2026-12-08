"""Actual value reviews, original source selection and explicit preview reports; ads mocked."""
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import json,re
from playwright.sync_api import sync_playwright,expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-patch-review-qa-2026-12-07');OUT.mkdir(exist_ok=True)
PATCH=json.loads((ROOT/'json-patch-case.json').read_text());MERGE=json.loads((ROOT/'json-merge-patch-case.json').read_text())
SCAN=(ROOT/'tests/theme_contrast.js').read_text();ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors=[];external=[];mutations=[];layouts=[];contrasts=[]
def activate(page,task):
    if page.locator('#compare-tasks').count():page.locator('[data-compare-task="'+task+'"]').click()
def open_rules(page):
    if not page.locator('.compare-rule-options').is_visible():page.locator('#compare-shared-rules > summary').click()
def guard(route):
    url=route.request.url
    if url==ADS:route.fulfill(content_type='application/javascript',body='/* Ad loader mocked in patch value review QA. */')
    elif url.startswith((base+'/', 'data:', 'blob:')):route.continue_()
    else:external.append(url);route.abort()
def inputs(page,left,right='{}'):
    page.locator('#compare-left').fill(left);page.locator('#compare-right').fill(right)
def apply(page,prefix,patch):
    activate(page,'patch' if prefix=='jpatch' else 'merge')
    page.locator('#'+prefix+'-input').fill(patch);page.locator('#'+prefix+'-apply').click()
def section(page,prefix):return page.locator('#'+prefix+'-review')
def row(page,prefix,path):
    display='(root — empty JSON Pointer)' if path=='' else json.dumps(path,ensure_ascii=False)
    return section(page,prefix).locator('tbody tr').filter(has=page.locator('td:nth-child(2)>code',has_text=re.compile('^'+re.escape(display)+'$')))
def selection(page):return page.locator('#compare-left').evaluate('el=>el.value.slice(el.selectionStart,el.selectionEnd)')
def download(page,button,name):
    with page.expect_download() as pending:button.click()
    path=OUT/name;pending.value.save_as(path);return path
try:
 with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':1440,'height':1100},reduced_motion='reduce',color_scheme='light',permissions=['clipboard-read','clipboard-write'])
    ctx.route('**/*',guard);ctx.on('page',lambda page:page.on('pageerror',lambda e:errors.append(str(e))))
    ctx.on('request',lambda r:mutations.append(r.url) if r.method not in ['GET','HEAD'] else None)
    page=ctx.new_page();page.set_default_timeout(15000);page.goto(base+'/json-compare/#json-patch');expect(page.locator('#jpatch-example')).to_be_enabled()
    activate(page,'patch');page.locator('#jpatch-example').click();review=section(page,'jpatch');expect(review.locator('[data-pr=status]')).to_contain_text('3 changed paths; 3 listed')
    expect(review.locator('tbody tr')).to_have_count(3);expect(row(page,'jpatch','/items')).to_contain_text('Array value changed')
    expect(row(page,'jpatch','/note')).to_contain_text('Missing member');expect(row(page,'jpatch','/note')).to_contain_text('null')
    page.locator('#json-patch a[href="#jpatch-review"]').click();assert page.locator('#jpatch-review-title').bounding_box()['y']>=page.locator('.topbar').bounding_box()['height'];url=page.url;left=page.locator('#compare-left').input_value();right=page.locator('#compare-right').input_value();main_report=page.locator('#compare-report').inner_text()
    row(page,'jpatch','/active').locator('[data-pr-locate]').click();assert selection(page)=='true';expect(page.locator('#compare-left')).to_be_focused()
    expect(page.locator('#compare-left')).to_have_value(left);expect(page.locator('#compare-right')).to_have_value(right);assert page.locator('#compare-report').inner_text()==main_report and page.url==url
    row(page,'jpatch','/active').locator('td:nth-child(2) button').click();assert page.evaluate('navigator.clipboard.readText()')=='/active'
    row(page,'jpatch','/note').locator('[data-pr-locate]').click();assert selection(page)==left
    report=json.loads(download(page,review.locator('[data-pr=download]'),'patch-preview.json').read_text());assert report['comparisonComplete'] and report['changedPaths']==3
    assert [[r['path'],r['kind']] for r in report['rows']]==PATCH['expectedReview']['paths']
    # The original action report keeps metadata while row previews require an explicit separate download.
    action=download(page,page.locator('#jpatch-report'),'patch-action.json').read_text();assert 'rows' not in json.loads(action)['changeReview']
    activate(page,'merge');page.locator('#jmp-example').click();review=section(page,'jmp');expect(review.locator('[data-pr=status]')).to_contain_text('3 changed paths; 3 listed')
    row(page,'jmp','/profile/region').locator('[data-pr-locate]').click();assert selection(page)=='{"name": "Ada", "legacy": true}'
    row(page,'jmp','/profile/legacy').locator('[data-pr-locate]').click();assert selection(page)=='true'
    expect(page.locator('#compare-left')).to_have_value(MERGE['left'])
    # An escaped member pointer locates its exact original token, including a leading BOM.
    raw='\ufeff{\n  "a/b": {"~key": 9007199254740993},\n  "": true\n}'
    inputs(page,raw,'not used by Apply');apply(page,'jmp','{"a/b":{"~key":9007199254740994},"":false}')
    row(page,'jmp','/a~1b/~0key').locator('[data-pr-locate]').click();assert selection(page)=='9007199254740993'
    row(page,'jmp','/').locator('[data-pr-locate]').click();assert selection(page)=='true'
    row(page,'jmp','/').locator('td:nth-child(2) button').click();assert page.evaluate('navigator.clipboard.readText()')=='/'
    # Root removal is not confused with a valid root null.
    inputs(page,'{"x":1}');apply(page,'jpatch','[{"op":"remove","path":""}]');expect(row(page,'jpatch','')).to_contain_text('No JSON document')
    row(page,'jpatch','').locator('td:nth-child(2) button').click();assert page.evaluate('navigator.clipboard.readText()')==''
    apply(page,'jmp','null');expect(row(page,'jmp','')).to_contain_text('Type changed');expect(row(page,'jmp','')).not_to_contain_text('No JSON document')
    # Intermediate operations and semantically equivalent numeric/string tokens do not invent final changes.
    inputs(page,'{"n":1,"s":"A"}');apply(page,'jpatch','[{"op":"add","path":"/tmp","value":true},{"op":"remove","path":"/tmp"},{"op":"replace","path":"/n","value":1.0},{"op":"replace","path":"/s","value":"\\u0041"}]')
    expect(section(page,'jpatch').locator('[data-pr=status]')).to_contain_text('0 changed paths; 0 listed');expect(section(page,'jpatch').locator('[data-pr=table]')).to_be_hidden();expect(page.locator('#jpatch-download-result')).to_be_enabled()
    # Ten-row browsing retains the complete changed-path count and the 200-row report cap.
    inputs(page,'{}');patch=json.dumps({f'field{i}':i for i in range(205)},separators=(',',':'));apply(page,'jmp',patch);review=section(page,'jmp')
    expect(review.locator('[data-pr=status]')).to_contain_text('205 changed paths; 200 listed');expect(review.locator('[data-pr=status]')).to_contain_text('More changes exist')
    expect(review.locator('tbody tr')).to_have_count(10);expect(review.locator('[data-pr=prev]')).to_be_disabled();expect(review.locator('[data-pr=page]')).to_have_text('Rows 1–10 of 200 listed paths')
    review.locator('[data-pr=next]').click();expect(row(page,'jmp','/field10')).to_be_visible();expect(review.locator('[data-pr=page]')).to_have_text('Rows 11–20 of 200 listed paths')
    for _ in range(18):review.locator('[data-pr=next]').click()
    expect(review.locator('[data-pr=page]')).to_have_text('Rows 191–200 of 200 listed paths');expect(review.locator('[data-pr=next]')).to_be_disabled()
    report=json.loads(download(page,review.locator('[data-pr=download]'),'bounded-preview.json').read_text());assert report['changedPaths']==205 and len(report['rows'])==200 and report['rowsLimited']
    assert len(json.loads(download(page,page.locator('#jmp-download-result'),'complete-205.json').read_text()))==205
    # The review uses a private result larger than input limits and clearly marks a clipped value.
    value='x'*600000;inputs(page,'{"before":"'+value+'"}');apply(page,'jmp','{"after":"'+value+'"}')
    expect(section(page,'jmp').locator('[data-pr=status]')).to_contain_text('1 changed path; 1 listed');expect(row(page,'jmp','/after')).to_contain_text('preview clipped')
    complete=download(page,page.locator('#jmp-download-result'),'complete-large.json').read_text();assert len(complete)>1000000 and len(json.loads(complete)['after'])==600000
    # Long paths retain valid results but disable navigation beyond the explicit pointer limit.
    inputs(page,'{}');key='k'*5000;apply(page,'jmp',json.dumps({key:1}));expect(section(page,'jmp').locator('[data-pr-locate]')).to_be_disabled();expect(page.locator('#jmp-download-result')).to_be_enabled()
    # Values and paths containing HTML are rendered as text only; default reports omit review row values.
    marker='<img src=x onerror=alert(1)>';inputs(page,'{}');apply(page,'jmp',json.dumps({marker:marker}));expect(section(page,'jmp')).to_contain_text(marker);assert section(page,'jmp').locator('img,script,iframe').count()==0
    action=download(page,page.locator('#jmp-report'),'private-action.json').read_text();assert marker not in action and 'rows' not in json.loads(action)['changeReview']
    preview=download(page,section(page,'jmp').locator('[data-pr=download]'),'explicit-preview.json').read_text();assert marker in preview
    # Clipboard failures and late success messages cannot republish stale review state.
    page.evaluate("""()=>{navigator.clipboard.writeText=async()=>{throw Error('blocked')}}""")
    row(page,'jmp','/'+marker).locator('td:nth-child(2) button').click();expect(section(page,'jmp').locator('[data-pr=selection]')).to_contain_text('Clipboard unavailable')
    page.evaluate("""()=>{navigator.clipboard.writeText=()=>new Promise(resolve=>window.releaseClipboard=resolve)}""")
    row(page,'jmp','/'+marker).locator('td:nth-child(2) button').click();page.locator('#compare-left').fill('{"new":true}');page.evaluate('window.releaseClipboard()')
    expect(section(page,'jmp').locator('[data-pr=selection]')).to_have_text('');expect(section(page,'jmp').locator('[data-pr=download]')).to_be_disabled();page.evaluate('delete navigator.clipboard.writeText')
    # Rule/patch/file changes and failed operations invalidate both rows and their source actions.
    activate(page,'patch');page.locator('#jpatch-example').click();open_rules(page);page.locator('#compare-ignore-paths').fill('/id');expect(section(page,'jpatch').locator('[data-pr=download]')).to_be_disabled();expect(section(page,'jpatch').locator('[data-pr=table]')).to_be_hidden()
    activate(page,'merge');page.locator('#jmp-example').click();activate(page,'merge');page.locator('#jmp-input').fill('{}');expect(section(page,'jmp').locator('[data-pr=download]')).to_be_disabled()
    activate(page,'patch');page.locator('#jpatch-example').click();apply(page,'jpatch','[{"op":"replace","path":"/active","value":false},{"op":"test","path":"/active","value":true}]');expect(page.locator('#jpatch-error')).to_be_visible();expect(section(page,'jpatch').locator('[data-pr=table]')).to_be_hidden();expect(section(page,'jpatch').locator('[data-pr=download]')).to_be_disabled()
    activate(page,'merge');page.locator('#jmp-example').click();page.evaluate("""()=>{const native=File.prototype.arrayBuffer;File.prototype.arrayBuffer=async function(){if(this.name==='slow.json')await new Promise(resolve=>window.releaseRead=resolve);const result=await native.call(this);window.readDone=true;return result}}""")
    page.locator('#compare-left-file').set_input_files({'name':'slow.json','mimeType':'application/json','buffer':b'{"stale":true}'})
    expect(section(page,'jmp').locator('[data-pr=download]')).to_be_disabled();expect(section(page,'jmp').locator('[data-pr-locate]')).to_have_count(0)
    page.locator('#compare-left').fill('{"fresh":true}');page.evaluate('window.releaseRead()');page.wait_for_function('window.readDone');expect(page.locator('#compare-left')).to_have_value('{"fresh":true}')
    assert set(page.evaluate('Object.keys(localStorage)')) <= {'parsecove.theme.v1'}
    for prefix,loader in [('jpatch','#jpatch-example'),('jmp','#jmp-example')]:
     for theme in ['light','dark']:
      for width in [320,390,768,1440]:
       page.set_viewport_size({'width':width,'height':1000});page.goto(base+'/json-compare/');page.locator(f'[data-site-theme="{theme}"]').click();activate(page,'patch' if loader.startswith('#jpatch') else 'merge');page.locator(loader).click();review=section(page,prefix)
       review.scroll_into_view_if_needed();expect(review.get_by_role('table')).to_have_count(1);expect(review.get_by_role('columnheader',name='Before preview')).to_have_count(1);page.evaluate('document.fonts.ready');assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(prefix,theme,width)
       result=page.evaluate(SCAN);assert not result['failures'],(prefix,theme,width,result['failures']);contrasts.append(result['checks']);layouts.append([prefix,theme,width])
       if width in [390,1440]:review.screenshot(path=str(OUT/f'{prefix}-review-{theme}-{width}.png'))
    ctx.close()
    nojs=browser.new_context(java_script_enabled=False,reduced_motion='reduce',viewport={'width':390,'height':900});nojs.route('**/*',guard);static=nojs.new_page();static.goto(base+'/json-compare/')
    for prefix in ['jpatch','jmp']:expect(section(static,prefix).locator('[data-pr=download]')).to_be_disabled();expect(section(static,prefix)).to_contain_text('value preview is limited to 500 code units')
    nojs.close();browser.close()
finally:
    server.shutdown();server.server_close()
assert not errors and not external and not mutations,(errors,external,mutations)
report={'independent_public_review_cases':True,'original_value_and_parent_selection':True,'root_empty_key_escaped_pointer_and_bom':True,'missing_null_types_and_cancelled_operations':True,'complete_count_paginated_bounded_rows':True,'large_complete_output_and_clipped_review':True,'explicit_preview_report_default_metadata_privacy':True,'safe_text_and_path_rendering':True,'stale_source_rules_patch_file_and_clipboard':True,'responsive_theme_layouts':len(layouts),'rendered_contrast_checks':sum(contrasts),'no_js_readable_contract':True,'page_errors':errors,'unexpected_requests':external,'input_uploads':mutations}
(OUT/'browser-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
