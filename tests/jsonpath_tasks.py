"""Task discovery and exact tree-to-JSONPath handoffs with advertising mocked."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
from playwright.sync_api import sync_playwright,expect
from serve_embed import ROOT,Site,ADS

OUT=Path('/workspace/work/parsecove-jsonpath-task-qa-2026-12-10');OUT.mkdir(exist_ok=True)
CASE=json.loads((ROOT/'json-explorer-case.json').read_text());QUERIES=json.loads((ROOT/'jsonpath-case.json').read_text())
SCAN=(ROOT/'tests/theme_contrast.js').read_text();PRIVATE='PRIVATE_JSONPATH_7291'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors,external,uploads,requests,layouts,contrasts=[],[],[],[],[],[]
def guard(route):
    url=route.request.url
    if url==ADS:route.fulfill(content_type='application/javascript',body='/* Ads mocked for JSONPath tasks QA. */')
    elif url.startswith((base+'/', 'data:','blob:','about:')):route.continue_()
    else:external.append(url);route.abort()
def setup(context):
    context.route('**/*',guard);context.on('page',lambda p:p.on('pageerror',lambda e:errors.append(str(e))))
    context.on('request',lambda r:requests.append(r.url));context.on('request',lambda r:uploads.append(r.url) if r.method not in ['GET','HEAD'] else None);return context
def field(widget,key):return widget.locator(f'[data-je="{key}"]')
def select(widget,path):field(widget,'pointer').fill(json.dumps(path));field(widget,'go').click()
def copied(page,widget,key):field(widget,'copy-'+key).click();return page.evaluate('navigator.clipboard.readText()')
try:
 with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    context=setup(browser.new_context(viewport={'width':1440,'height':1100},permissions=['clipboard-read','clipboard-write'],reduced_motion='reduce'))
    page=context.new_page();page.goto(base+'/');page.locator('.search-trigger').click();page.locator('#global-search').fill('jsonpath')
    expect(page.locator('#search-list a:not([hidden])').first).to_have_attribute('href','/json-minify/#jsonpath');page.locator('#global-search').press('Enter')
    expect(page).to_have_url(base+'/json-minify/#jsonpath');expect(page.locator('#jp-query')).to_be_focused();expect(page.locator('#jp-output')).to_have_value('')
    widget=page.locator('[data-json-explorer="jm"]')
    initial=page.locator('#json-input').input_value();result=page.locator('#json-output').input_value()
    page.locator('[data-workspace-jump="jsonpath"]').click();expect(page.locator('#jp-query')).to_be_focused();expect(page.locator('#json-input')).to_have_value(initial);expect(page.locator('#json-output')).to_have_value(result)
    page.locator('#json-explorer-example').click();select(widget,CASE['pointer']);raw=page.locator('#json-input').input_value();formatted=page.locator('#json-output').input_value();url=page.url
    assert copied(page,widget,'path')==CASE['pointer'];assert copied(page,widget,'jsonpath')=='$["a/b"]["~key"][0]["amount"]'
    # Staging clears old matches only; neither source nor formatted output changes.
    page.locator('#jp-query').fill('$.id');page.locator('#jp-run').click();expect(page.locator('#jp-download')).to_be_enabled();select(widget,CASE['pointer']);field(widget,'use-jsonpath').click()
    expect(page.locator('#jp-query')).to_be_focused();expect(page.locator('#jp-query')).to_have_value('$["a/b"]["~key"][0]["amount"]');expect(page.locator('#jp-download')).to_be_disabled();expect(page.locator('#jp-output')).to_have_value('')
    expect(page.locator('#json-input')).to_have_value(raw);expect(page.locator('#json-output')).to_have_value(formatted);assert page.url==url
    page.locator('#jp-run').click();expect(page.locator('#jp-selected')).to_have_value('1e+500');expect(field(widget,'source-code')).to_have_text('1e+500')
    page.locator('#jp-locate').click();assert page.locator('#json-input').evaluate('e=>e.value.slice(e.selectionStart,e.selectionEnd)')=='1e+500'
    select(widget,'');assert copied(page,widget,'path')=='';assert copied(page,widget,'jsonpath')=='$'
    select(widget,'/');assert copied(page,widget,'jsonpath')=='$[""]'
    # Key spellings are JSON strings; numeric object names are never converted to array indexes.
    special=json.dumps({'0':[{'line\n"quote':PRIVATE}],'/~':['safe']},ensure_ascii=False)
    page.locator('#json-input').fill(special);expect(field(widget,'copy-jsonpath')).to_be_disabled();expect(field(widget,'use-jsonpath')).to_be_disabled()
    page.locator('#jp-query').fill('$["0"][0]["line\\n\\\"quote"]');page.locator('#jp-run').click();expect(page.locator('#jp-selected')).to_have_value(json.dumps(PRIVATE))
    expression=copied(page,widget,'jsonpath');assert expression=='$["0"][0]["line\\n\\\"quote"]'
    assert page.locator('#json-output').input_value()=='' # Querying alone does not manufacture a formatting result.
    with page.expect_download() as pending:page.locator('#jp-download').click()
    pending.value.save_as(OUT/'private-local-matches.json');assert json.loads((OUT/'private-local-matches.json').read_text())==[PRIVATE]
    page.locator('.share-trigger').click();expect(page.locator('#share-url')).to_have_value('https://parsecove.com/json-minify/');assert PRIVATE not in page.locator('#share-dialog').inner_text();page.keyboard.press('Escape');assert PRIVATE not in page.url
    page.evaluate('()=>{window.writeClipboard=navigator.clipboard.writeText;navigator.clipboard.writeText=async()=>{throw Error("denied")}}');field(widget,'copy-jsonpath').click();expect(field(widget,'status')).to_contain_text('Select the JSONPath field');expect(field(widget,'jsonpath')).to_have_value(expression)
    page.evaluate('()=>{navigator.clipboard.writeText=window.writeClipboard}')
    # All public task examples load explicitly and retain exact expected values and locations.
    page.locator('#jp-example').click();expect(page.locator('#jp-complete')).to_have_text(QUERIES['expected']['output']);page.locator('#jp-rows button').nth(1).click();expect(field(widget,'source-code')).to_have_text('1e+500');assert copied(page,widget,'jsonpath')=='$["orders"][2]["id"]'
    for example in QUERIES['examples']:
        page.locator(f'[data-jsonpath-example="{example["id"]}"]').first.click();expect(page.locator('#json-input')).to_have_value(example['input']);expect(page.locator('#jp-query')).to_have_value(example['query']);expect(page.locator('#jp-complete')).to_have_text(example['expected']['output'])
        with page.expect_download() as pending:page.locator('#jp-manifest').click()
        pending.value.save_as(OUT/(example['id']+'-locations.json'));assert [m['pointer'] for m in json.loads((OUT/(example['id']+'-locations.json')).read_text())['matches']]==example['expected']['pointers']
    # No partial or clipped path is copied when a source/query address exceeds its budget.
    page.locator('#json-input').fill(json.dumps({'\\'*2048:1}));page.locator('#json-run').click();select(widget,'/'+'\\'*2048)
    expect(field(widget,'copy-path')).to_be_enabled();expect(field(widget,'copy-jsonpath')).to_be_disabled();expect(field(widget,'use-jsonpath')).to_be_disabled();assert copied(page,widget,'source')=='1';expect(field(widget,'jsonpath-note')).to_contain_text('limit')
    # A late file read cannot bring back either a tree location or query result.
    page.evaluate('()=>{window.originalArrayBuffer=File.prototype.arrayBuffer;File.prototype.arrayBuffer=function(){return new Promise(resolve=>window.releaseFile=()=>resolve(new TextEncoder().encode("{\\"late\\":1}").buffer))}}')
    page.locator('#json-file').set_input_files({'name':'slow.json','mimeType':'application/json','buffer':b'{}'})
    expect(page.locator('#jp-run')).to_be_disabled();expect(page.locator('[data-jsonpath-example="nested"]').first).to_be_disabled();expect(field(widget,'copy-jsonpath')).to_be_disabled()
    page.locator('#json-input').fill('{"fresh":1}');page.evaluate('()=>{window.releaseFile();File.prototype.arrayBuffer=window.originalArrayBuffer;}');page.locator('#jp-query').fill('$.fresh');page.locator('#jp-run').click();expect(page.locator('#jp-selected')).to_have_value('1');expect(page.locator('#json-input')).to_have_value('{"fresh":1}')
    # Literal JSONPath copying is also available for the original left/right comparison sources.
    page.goto(base+'/json-compare/');expect(page.locator('#compare-run')).to_be_enabled()
    for side in ['left','right']:
        tree=page.locator(f'[data-json-explorer="jc-{side}"]');select(tree,'/id');assert copied(page,tree,'jsonpath')=='$["id"]';assert field(tree,'use-jsonpath').count()==0
    # Keyboard staging and responsive Day/Night presentation on the query workspace.
    page.goto(base+'/json-minify/#jsonpath');expect(page.locator('#jp-query')).to_be_focused();widget=page.locator('[data-json-explorer="jm"]')
    page.locator('#json-explorer-example').click();select(widget,CASE['pointer']);field(widget,'use-jsonpath').focus();page.keyboard.press('Enter');expect(page.locator('#jp-query')).to_be_focused();page.locator('#jp-query').press('Enter');expect(page.locator('#jp-selected')).to_have_value('1e+500')
    for width in [320,390,768,1440]:
        page.set_viewport_size({'width':width,'height':1000})
        for theme in ['light','dark']:
            page.locator(f'[data-site-theme="{theme}"]').click();expect(page.locator('html')).to_have_attribute('data-theme',theme)
            assert not page.evaluate('document.documentElement.scrollWidth>innerWidth+1'),(width,theme)
            c=page.evaluate(SCAN);assert not c['failures'],c['failures'];contrasts.append({'width':width,'theme':theme,**c});layouts.append([width,theme])
            if width in [390,1440]:
                widget.screenshot(path=str(OUT/f'tree-{width}-{theme}.png'),animations='disabled');page.locator('#jsonpath').screenshot(path=str(OUT/f'query-{width}-{theme}.png'),animations='disabled')
    assert page.evaluate('Object.keys(localStorage)')==['parsecove.theme.v1'];assert page.evaluate('Object.keys(sessionStorage)')==[];assert all(PRIVATE not in url for url in requests)
    # Static task links and complete examples remain readable without JavaScript.
    static=setup(browser.new_context(java_script_enabled=False)).new_page();static.goto(base+'/data-format-tools/');expect(static.locator('a[href="/json-minify/#jsonpath"]').first).to_be_attached();static.goto(base+'/json-minify/#jsonpath');expect(static.locator('#jp-run')).to_be_disabled();assert static.locator('#jp-case-nested').count()==1;assert static.locator('#jp-case-recursive').count()==1
    browser.close()
 assert not errors and not external and not uploads,(errors,external,uploads)
 result={'search_and_hub_task_entry':'passed','pointer_and_jsonpath_copy':'passed','exact_source_to_query_handoff':'passed','all_public_query_examples':'passed','input_output_preservation_and_source_locations':'passed','clipboard_fallback_and_address_limits':'passed','file_and_stale_result_guards':'passed','comparison_source_paths':'passed','private_input_isolation':'passed','responsive_theme_layouts':layouts,'contrast_checks':sum(c['checks'] for c in contrasts),'page_errors':errors,'unexpected_requests':external,'uploads':uploads}
 (OUT/'browser-results.json').write_text(json.dumps(result,indent=2)+'\n');(OUT/'contrast-results.json').write_text(json.dumps(contrasts,indent=2)+'\n');print(json.dumps(result,indent=2))
finally:server.shutdown()
