"""Issue filtering never changes a verdict, a source, or the unfiltered report."""
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import json
from playwright.sync_api import sync_playwright,expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-schema-issues-qa-2026-12-08');OUT.mkdir(parents=True,exist_ok=True)
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors=[];external=[];mutations=[];layouts=[];contrasts=[]

def guard(route):
    if route.request.url==ADS:route.fulfill(content_type='application/javascript',body='/* Issue QA: no live advertising. */')
    elif route.request.url.startswith((base+'/', 'blob:', 'data:')):route.continue_()
    else:external.append(route.request.url);route.abort()

def check(page):
    page.locator('#jschema-run').click();expect(page.locator('#jschema-cancel')).to_be_disabled(timeout=15000)
    raw=page.locator('#jschema-report').text_content();assert raw,page.locator('#jschema-status').inner_text();return json.loads(raw)

def download(page,button,name):
    with page.expect_download() as pending:page.locator(button).click()
    target=OUT/name;pending.value.save_as(target);return json.loads(target.read_text())

schema=json.dumps({'anyOf':[{'anyOf':[{'type':'string'},{'type':'null'},{'type':'boolean'}]} for _ in range(32)]})
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1440,'height':1000},reduced_motion='reduce',permissions=['clipboard-read','clipboard-write'])
        ctx.route('**/*',guard);ctx.on('page',lambda pg:pg.on('pageerror',lambda e:errors.append(str(e))));ctx.on('request',lambda r:mutations.append(r.url) if r.method not in ['GET','HEAD'] else None)
        page=ctx.new_page();page.set_default_timeout(15000)
        page.goto(base+'/json-minify/#json-schema');expect(page.locator('#jschema-run')).to_be_enabled();url=page.url
        expect(page.locator('#jschema-search')).to_be_disabled();expect(page.locator('#jschema-filter-download')).to_be_disabled()
        page.locator('#json-input').fill('123');page.locator('#jschema-input').fill(schema);result=check(page)
        assert result['valid'] is False and result['issuesLimited'] and len(result['issues'])==100
        raw=page.locator('#jschema-report').text_content();inputs=[page.locator(s).input_value() for s in ['#json-input','#jschema-input']]
        expect(page.locator('#jschema-issue-summary')).to_contain_text('100 listed issues');expect(page.locator('#jschema-issue-summary')).to_contain_text('truncated')
        expect(page.locator('#jschema-issues>li')).to_have_count(10)
        page.locator('#jschema-next').click();expect(page.locator('#jschema-page')).to_contain_text('11–20')
        # Filtering resets paging and retains original issue numbers and exact source location actions.
        page.locator('#jschema-keyword').select_option('type')
        matches=[(i,x) for i,x in enumerate(result['issues']) if x['keyword']=='type']
        expect(page.locator('#jschema-page')).to_contain_text('1–10');expect(page.locator('#jschema-filter-status')).to_contain_text(f'{len(matches)} of 100')
        assert [int(x) for x in page.locator('#jschema-issues>li').evaluate_all('els=>els.map(el=>el.value)')]==[i+1 for i,x in matches[:10]]
        page.locator('#jschema-search').fill(' STRING ')
        text_matches=[(i,x) for i,x in matches if 'string' in x['message'].lower()]
        expect(page.locator('#jschema-filter-status')).to_contain_text(f'{len(text_matches)} of 100')
        filtered=download(page,'#jschema-filter-download','filtered-issues.json')
        assert filtered['validation']['valid'] is False and filtered['validation']['issuesLimited'] is True
        assert filtered['matchingListedIssues']==len(text_matches)>10 and len(filtered['issues'])==len(text_matches)
        assert [x['listedIssue'] for x in filtered['issues']]==[i+1 for i,x in text_matches]
        assert filtered['filters']=={'keyword':'type','query':'string'} and filtered['listedIssues']==100
        assert 'instance' not in filtered and 'schema' not in filtered
        page.locator('#jschema-next').click();expect(page.locator('#jschema-page')).to_contain_text('11–20')
        assert page.locator('#jschema-report').text_content()==raw
        original=download(page,'#jschema-download','original-issues.json');assert original==result
        page.locator('[data-copy=jschema-report]').click();assert json.loads(page.evaluate('navigator.clipboard.readText()'))==result
        # Literal input cannot execute code or act as a regular expression, and zero matches is not success.
        for query in ['.*','<img src=x onerror=alert(1)>','no-matching-member']:
            page.locator('#jschema-search').fill(query);expect(page.locator('#jschema-issues>li')).to_have_count(0)
            expect(page.locator('#jschema-issues-empty')).to_be_visible();expect(page.locator('#jschema-filter-status')).to_contain_text('Zero matches does not mean')
            expect(page.locator('#jschema-filter-download')).to_be_disabled();expect(page.locator('#jschema-status')).to_contain_text('does not satisfy')
            assert page.locator('#jschema-report').text_content()==raw
        page.locator('#jschema-filter-clear').click();expect(page.locator('#jschema-issues>li')).to_have_count(10);expect(page.locator('#jschema-filter-clear')).to_be_disabled()
        page.locator('#jschema-search').fill('#/ANYOF/1/ANYOF/0/TYPE');expect(page.locator('#jschema-issues>li')).to_have_count(1)
        page.locator('[data-schema-locate=schema]').click();assert page.locator('#jschema-input').evaluate('el=>el.value.slice(el.selectionStart,el.selectionEnd)')=='"string"'
        page.locator('[data-schema-locate=instance]').click();assert page.locator('#json-input').evaluate('el=>el.value.slice(el.selectionStart,el.selectionEnd)')=='123'
        assert inputs==[page.locator(s).input_value() for s in ['#json-input','#jschema-input']]
        assert page.url==url and set(page.evaluate('Object.keys(localStorage)'))<={'parsecove.theme.v1'}
        # Source/settings changes clear filters and terminate old-result actions.
        page.locator('#json-input').fill('true');expect(page.locator('#jschema-search')).to_have_value('');expect(page.locator('#jschema-keyword option')).to_have_count(1);expect(page.locator('#jschema-filter-download')).to_be_disabled();expect(page.locator('#jschema-issue-summary')).to_contain_text('No current issue report')
        page.locator('#jschema-input').fill('{"type":"boolean"}');assert check(page)['valid'] is True
        expect(page.locator('#jschema-issue-summary')).to_contain_text('satisfies');expect(page.locator('#jschema-search')).to_be_disabled();expect(page.locator('#jschema-issues-empty')).to_be_hidden()
        page.locator('#json-input').fill('9007199254740993');r=check(page);assert r['valid'] is None
        expect(page.locator('#jschema-keyword')).to_contain_text('preflight (1)');page.locator('#jschema-search').fill('no match')
        expect(page.locator('#jschema-status')).to_contain_text('No validity verdict');expect(page.locator('#jschema-issues-empty')).to_be_visible()
        page.locator('#jschema-filter-clear').click();page.locator('#jschema-formats').check();expect(page.locator('#jschema-search')).to_be_disabled();expect(page.locator('#jschema-filter-download')).to_be_disabled()
        # The same controls work with staged patch data and clear when that patch is edited.
        page.goto(base+'/json-compare/#json-patch');expect(page.locator('#jpatch-apply')).to_be_enabled();page.locator('#jpatch-apply').click();page.locator('#jpatch-schema').click();page.locator('#jschema-input').fill(schema);r=check(page);assert r['valid'] is False
        page.locator('#jschema-keyword').select_option('type');page.locator('#jschema-search').fill('string');expect(page.locator('#jschema-filter-download')).to_be_enabled()
        page.locator('[data-compare-task=merge]').click();expect(page.locator('#jschema-search')).to_have_value('string');expect(page.locator('#jschema-keyword')).to_have_value('type')
        page.locator('[data-compare-task=patch]').click();page.locator('#jpatch-input').fill('[{"op":"remove","path":"/id"}]');expect(page.locator('#jschema-search')).to_be_disabled();expect(page.locator('#jschema-search')).to_have_value('');expect(page.locator('#jschema-report')).to_have_text('')
        # A held worker result cannot restore stale filter counts after the source changes.
        delayed=ctx.new_page();delayed.add_init_script('''(()=>{const Native=Worker;window.Worker=class extends Native{set onmessage(handler){super.onmessage=event=>{if(event.data.type==='result')window.releaseIssueResult=()=>handler(event);else handler(event);};}};})();''')
        delayed.goto(base+'/json-minify/');expect(delayed.locator('#jschema-run')).to_be_enabled();delayed.locator('#json-input').fill('123');delayed.locator('#jschema-input').fill(schema);delayed.locator('#jschema-run').click();delayed.wait_for_function('typeof window.releaseIssueResult==="function"');delayed.locator('#json-input').fill('{}');delayed.evaluate('window.releaseIssueResult()')
        expect(delayed.locator('#jschema-search')).to_be_disabled();expect(delayed.locator('#jschema-keyword option')).to_have_count(1);expect(delayed.locator('#jschema-report')).to_have_text('');delayed.close()
        scan=(ROOT/'tests/theme_contrast.js').read_text()
        for width in [320,390,768,1440]:
            for theme in ['light','dark']:
                for empty in [False,True]:
                    page.set_viewport_size({'width':width,'height':1000});page.goto(base+'/json-minify/#json-schema');expect(page.locator('#jschema-run')).to_be_enabled();page.locator(f'[data-site-theme="{theme}"]').click();page.locator('#json-input').fill('123');page.locator('#jschema-input').fill(schema);check(page)
                    page.locator('#jschema-keyword').select_option('type');page.locator('#jschema-search').fill('no match' if empty else 'string')
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,theme,empty)
                    contrast=page.evaluate(scan);assert not contrast['failures'],(width,theme,empty,contrast['failures']);contrasts.append(contrast['checks']);layouts.append([width,theme,empty])
                    if width in [390,1440] and not empty:page.locator('#json-schema>.result-panel').screenshot(path=str(OUT/f'issues-{theme}-{width}.png'))
        ctx.close();nojs=browser.new_context(java_script_enabled=False,reduced_motion='reduce');nojs.route('**/*',guard);static=nojs.new_page();static.goto(base+'/json-minify/');expect(static.locator('#jschema-search')).to_be_disabled();expect(static.locator('#jschema-filter-download')).to_be_disabled();nojs.close();browser.close()
finally:server.shutdown();server.server_close()
assert not errors and not external and not mutations,(errors,external,mutations)
r={'keyword_counts_literal_search_paging':True,'filtered_export_preserves_original_verdict_and_ordinals':True,'full_report_unchanged':True,'zero_matches_never_valid':True,'source_locations_and_inputs_retained':True,'patch_handoff_and_worker_invalidation':True,'local_only':True,'responsive_theme_layouts':len(layouts),'contrast_checks':sum(contrasts),'page_errors':errors,'external_requests':external,'input_uploads':mutations}
(OUT/'issues-browser.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
