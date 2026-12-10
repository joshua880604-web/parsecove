"""Real browser extraction and indexed selection exports; advertising is mocked."""
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import csv,io,json,re
from playwright.sync_api import sync_playwright,expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-json-workflows-2026-12-07');OUT.mkdir(exist_ok=True)
CASE=json.loads((ROOT/'jsonpath-case.json').read_text());SEARCH=json.loads((ROOT/'jsonl-search-case.json').read_text())
SCAN=(ROOT/'tests/theme_contrast.js').read_text()
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors=[];external=[];mutations=[];layouts=[];contrasts=[]
def guard(route):
    url=route.request.url
    if url==ADS:route.fulfill(content_type='application/javascript',body='/* Mock advertising during workflow QA. */')
    elif url.startswith((base+'/', 'data:', 'blob:')):route.continue_()
    else:external.append(url);route.abort()
def download(page,button,name):
    with page.expect_download() as pending:page.locator(button).click()
    path=OUT/name;pending.value.save_as(path);return path
def inspect_file(page,raw,total):
    expect(page.locator('#jf-file')).to_be_enabled()
    page.locator('#jf-file').set_input_files({'name':'records.jsonl','mimeType':'application/x-ndjson','buffer':raw})
    expect(page.locator('#jf-total')).to_have_text(f'{total:,}',timeout=60000);expect(page.locator('#jf-cancel')).to_be_disabled()
def search(page,query,count):
    page.locator('#jf-search').fill(query);page.locator('#jf-search-run').click()
    expect(page.locator('#jf-search-status')).to_have_text(re.compile('^'+str(count)+' of '),timeout=60000)
    expect(page.locator('#jf-cancel')).to_be_disabled()
try:
 with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    context=browser.new_context(viewport={'width':1440,'height':1100},reduced_motion='reduce',color_scheme='light',permissions=['clipboard-read','clipboard-write'])
    context.route('**/*',guard);context.on('page',lambda page:page.on('pageerror',lambda e:errors.append(str(e))))
    context.on('request',lambda r:mutations.append(r.url) if r.method not in ['GET','HEAD'] else None)
    page=context.new_page();page.set_default_timeout(15000);page.goto(base+'/json-minify/')
    expect(page.locator('#jp-run')).to_be_enabled();url=page.url;canonical=page.locator('link[rel=canonical]').get_attribute('href')
    page.locator('#jp-example').click();expect(page.locator('#jp-status')).to_contain_text('2 matches.')
    expect(page.locator('#json-input')).to_have_value(CASE['input']);expect(page.locator('#jp-output')).to_have_value(CASE['expected']['output'])
    original_result=page.locator('#json-output').input_value();page.locator('#jp-run').click()
    expect(page.locator('#json-output')).to_have_value(original_result);expect(page.locator('#json-input')).to_have_value(CASE['input'])
    assert page.url==url and page.locator('link[rel=canonical]').get_attribute('href')==canonical
    page.locator('[data-copy="jp-complete"]').click();assert page.evaluate('navigator.clipboard.readText()')==CASE['expected']['output']
    assert download(page,'#jp-download','matches.json').read_text()==CASE['expected']['output']+'\n'
    manifest=json.loads(download(page,'#jp-manifest','locations.json').read_text());assert [m['pointer'] for m in manifest['matches']]==CASE['expected']['pointers']
    page.locator('#jp-rows button').nth(1).click();expect(page.locator('#jp-selected')).to_have_value('1e+500')
    page.locator('[data-copy="jp-selected-complete"]').click();assert page.evaluate('navigator.clipboard.readText()')=='1e+500'
    page.locator('#jp-locate').click();assert page.locator('#json-input').evaluate('e=>e.value.slice(e.selectionStart,e.selectionEnd)')=='1e+500'
    page.locator('#jp-query').fill('$.absent');expect(page.locator('#jp-download')).to_be_disabled();expect(page.locator('#json-output')).to_have_value(original_result)
    page.locator('#jp-query').press('Enter');expect(page.locator('#jp-output')).to_have_value('[]');expect(page.locator('#jp-status')).to_contain_text('0 matches')
    assert download(page,'#jp-download','no-matches.json').read_text()=='[]\n'
    page.locator('#jp-query').fill('$[?((window.badQuery=true))]');page.locator('#jp-run').click();expect(page.locator('#jp-error')).to_be_visible()
    expect(page.locator('#jp-download')).to_be_disabled();assert page.evaluate('window.badQuery!==true')
    hostile='<img src=x onerror=window.badQuery=true>'
    page.locator('#json-input').fill(json.dumps({'note':hostile}));page.locator('#jp-query').fill('$.note');page.locator('#jp-run').click()
    expect(page.locator('#jp-output')).to_have_value(re.compile(re.escape(hostile)));assert page.locator('#jp-rows img').count()==0
    # More matches than the table window still copy and download completely.
    page.locator('#json-input').fill('['+','.join(str(i) for i in range(150))+']');page.locator('#jp-query').fill('$[*]');page.locator('#jp-run').click()
    expect(page.locator('#jp-rows tr')).to_have_count(100);assert len(json.loads(download(page,'#jp-download','all-150.json').read_text()))==150
    # A pending file read disables querying; editing cancels the old file's revision.
    page.evaluate("""()=>{const read=File.prototype.arrayBuffer;File.prototype.arrayBuffer=async function(){if(this.name==='slow.json')await new Promise(r=>setTimeout(r,500));return read.call(this)}}""")
    page.locator('#json-file').set_input_files({'name':'slow.json','mimeType':'application/json','buffer':b'{"old":true}'})
    expect(page.locator('#jp-run')).to_be_disabled();page.locator('#json-input').fill('{"new":true}');expect(page.locator('#jp-run')).to_be_enabled()
    page.wait_for_timeout(650);expect(page.locator('#json-input')).to_have_value('{"new":true}')
    page.locator('#jp-query').fill('$.new');page.locator('#jp-run').click();expect(page.locator('#jp-output')).to_have_value('[\ntrue\n]')
    page.locator('.share-trigger').click();expect(page.locator('#share-dialog')).to_be_visible();assert '{"new":true}' not in page.locator('#share-dialog').inner_text();page.locator('#share-close').click()
    page.goto(base+'/jsonl-viewer/#jsonl-file-workflow');expect(page.locator('#jf-file')).to_be_enabled()
    inspect_file(page,SEARCH['input'].encode(),5);expect(page.locator('#jf-scope')).to_have_value('all');expect(page.locator('#jf-export')).to_be_disabled()
    search(page,'Alpha',3);page.locator('#jf-filter').select_option('valid');expect(page.locator('#jf-rows button')).to_have_count(2)
    page.locator('#jf-scope').select_option('view');expect(page.locator('#jf-export')).to_be_enabled();expect(page.locator('#jf-scope-note')).to_contain_text('2 of 5 records')
    page.locator('#jf-format').select_option('jsonl');page.locator('#jf-export').click();expect(page.locator('#jf-download')).to_be_enabled()
    expected='\n'.join(SEARCH['input'].splitlines()[:2])+'\n'
    assert download(page,'#jf-download','selected.jsonl').read_text()==expected
    selected=json.loads(download(page,'#jf-manifest','selection.json').read_text());assert selected['sourceRecordRanges']==[[1,2]] and selected['sourceErrors']==1 and selected['selectedErrors']==0
    page.locator('#jf-format').select_option('csv');page.locator('#jf-export').click();expect(page.locator('#jf-download')).to_be_enabled()
    rows=list(csv.DictReader(io.StringIO(download(page,'#jf-download','selected.csv').read_text(),newline='')));assert [r['id'] for r in rows]==['001','002']
    page.locator('#jf-filter').select_option('all');expect(page.locator('#jf-download')).to_be_disabled();expect(page.locator('#jf-export')).to_be_disabled()
    page.locator('#jf-errors-download').click();expect(page.locator('#jf-download')).to_be_enabled()
    assert [json.loads(line)['record'] for line in download(page,'#jf-download','diagnostics.jsonl').read_text().splitlines()]==[3]
    search(page,'absent',0);expect(page.locator('#jf-errors')).to_have_text('1');expect(page.locator('#jf-export')).to_be_enabled()
    page.locator('#jf-format').select_option('array');page.locator('#jf-export').click();expect(page.locator('#jf-download')).to_be_enabled()
    assert download(page,'#jf-download','empty-selection.json').read_text()=='[]\n'
    page.locator('#jf-search').fill('Alpha');expect(page.locator('#jf-download')).to_be_disabled();expect(page.locator('#jf-export')).to_be_disabled()
    # Default all-record exports retain the previous behavior even after a zero-match search.
    raw=b'{"id":9007199254740993,"tag":"yes"}\n{"id":1e+500,"other":true}\n{"id":3,"tag":"yes"}\n'
    inspect_file(page,raw,3);expect(page.locator('#jf-scope')).to_have_value('all');search(page,'absent',0)
    page.locator('#jf-format').select_option('jsonl');page.locator('#jf-export').click();expect(page.locator('#jf-download')).to_be_enabled()
    assert download(page,'#jf-download','all-after-zero.jsonl').read_bytes()==raw
    page.locator('#jf-search').fill('yes');expect(page.locator('#jf-download')).to_be_enabled()
    page.locator('#jf-search-run').click();expect(page.locator('#jf-search-status')).to_contain_text('2 of 3')
    page.locator('#jf-scope').select_option('view');page.locator('#jf-export').click();expect(page.locator('#jf-download')).to_be_enabled()
    assert download(page,'#jf-download','exact-selected.jsonl').read_bytes()==raw.splitlines(keepends=True)[0]+raw.splitlines(keepends=True)[2]
    # Cancellation after an explicit create action cannot leave an old selected artifact.
    page.evaluate("()=>{document.querySelector('#jf-export').click();document.querySelector('#jf-cancel').click()}")
    expect(page.locator('#jf-download')).to_be_disabled();expect(page.locator('#jf-export-note')).to_contain_text('cancelled')
    # Paging is not an export subset.
    raw=''.join('{"id":'+str(i)+',"tag":"yes"}\n' for i in range(60)).encode();inspect_file(page,raw,60);search(page,'yes',60)
    page.locator('#jf-next').click();expect(page.locator('#jf-page-label')).to_contain_text('Page 2')
    page.locator('#jf-scope').select_option('view');page.locator('#jf-export').click();expect(page.locator('#jf-download')).to_be_enabled()
    assert len(download(page,'#jf-download','all-matching-pages.jsonl').read_text().splitlines())==60
    assert json.loads(download(page,'#jf-manifest','all-matching-pages-manifest.json').read_text())['sourceRecordRanges']==[[1,60]]
    # Search counts can arrive before a slow page/detail reply; exporting waits for both.
    delayed=context.new_page();delayed.add_init_script("""(()=>{const Native=Worker;window.Worker=class extends Native{constructor(...args){super(...args);this.pageIds=new Set()}postMessage(message,...rest){if(message.type==='page')this.pageIds.add(message.id);super.postMessage(message,...rest)}set onmessage(handler){super.onmessage=event=>{if(this.pageIds.has(event.data.id)&&event.data.type==='result')setTimeout(()=>handler(event),700);else handler(event)}}}})()""")
    delayed.goto(base+'/jsonl-viewer/#jsonl-file-workflow');inspect_file(delayed,b'{"tag":"yes"}\n{"tag":"no"}\n',2)
    delayed.locator('#jf-scope').select_option('view');delayed.locator('#jf-search').fill('yes');delayed.locator('#jf-search-run').click()
    expect(delayed.locator('#jf-search-status')).to_contain_text('1 of 2');expect(delayed.locator('#jf-export')).to_be_disabled();expect(delayed.locator('#jf-cancel')).to_be_enabled()
    expect(delayed.locator('#jf-cancel')).to_be_disabled();expect(delayed.locator('#jf-scope-note')).to_contain_text('1 of 2 records');expect(delayed.locator('#jf-export')).to_be_enabled();delayed.close()
    # New controls share both appearance modes and stay inside the mobile viewport.
    for route in ['/json-minify/','/jsonl-viewer/#jsonl-file-workflow']:
     page.goto(base+route)
     for width in [320,390,768,1440]:
      page.set_viewport_size({'width':width,'height':1000})
      for theme in ['light','dark']:
       page.locator(f'[data-site-theme="{theme}"]').click()
       if route.startswith('/json-minify'):
        page.locator('#jp-example').click();expect(page.locator('#jp-status')).to_contain_text('2 matches')
       else:
        page.locator('#jf-search-example').click();expect(page.locator('#jf-search-status')).to_contain_text('3 of 5');page.locator('#jf-filter').select_option('valid');page.locator('#jf-scope').select_option('view');expect(page.locator('#jf-export')).to_be_enabled()
       assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(route,width,theme)
       result=page.evaluate(SCAN);assert not result['failures'],(route,width,theme,result['failures']);contrasts.append(result['checks']);layouts.append([route,width,theme])
       if width in [390,1440]:page.locator('#jsonpath' if route.startswith('/json-minify') else '.jsonl-file-export').screenshot(path=str(OUT/f'{"jsonpath" if route.startswith("/json-minify") else "scope"}-{width}-{theme}.png'))
    assert set(page.evaluate('Object.keys(localStorage)'))<= {'parsecove.theme.v1'}
    context.close()
    nojs=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':900});nojs.route('**/*',guard)
    static=nojs.new_page();static.goto(base+'/json-minify/');expect(static.locator('#jp-run')).to_be_disabled();expect(static.locator('.jsonpath-case')).to_have_count(3);expect(static.locator('.jsonpath-case').first).to_contain_text('9007199254740993')
    static.goto(base+'/jsonl-viewer/');expect(static.locator('#jf-scope')).to_be_disabled();expect(static.locator('#jf-scope')).to_have_value('all')
    nojs.close();browser.close()
finally:
    server.shutdown();server.server_close()
assert not errors and not external and not mutations,(errors,external,mutations)
report={'jsonpath_exact_values_locations_copy_download':True,'query_leaves_input_formatter_url_unchanged':True,'jsonpath_stale_state_and_file_race':True,'jsonl_explicit_scope_and_zero_matches':True,'selected_csv_and_source_manifests':True,'global_errors_retained_and_selected_errors_blocked':True,'all_matching_pages_exported':True,'cancellation_and_default_all_record_regression':True,'responsive_theme_layouts':len(layouts),'rendered_contrast_checks':sum(contrasts),'no_js_readable_examples':True,'page_errors':errors,'external_requests':external,'input_uploads':mutations}
(OUT/'browser-results.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
