"""Task discovery and CSV workspace actions, with all advertising requests mocked."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
from playwright.sync_api import sync_playwright, expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-workflow-navigation-2026-12-01');OUT.mkdir(exist_ok=True)
CASES={key:json.loads((ROOT/name).read_text()) for key,name in [('columns','csv-column-case.json'),('selection','json-csv-case.json'),('expansion','json-csv-expand-case.json')]}
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors,external,mutations=[],[],[]
def guard(route):
    url=route.request.url
    if url==ADS:route.fulfill(content_type='application/javascript',body='/* mocked */',headers={'Access-Control-Allow-Origin':'*'})
    elif url.startswith((base+'/', 'data:', 'blob:')):route.continue_()
    else:external.append(url);route.abort()
def copy_output(page):
    page.locator('[data-copy="data-copy"]').click()
    return page.evaluate('navigator.clipboard.readText()')
def snapshot(page):
    return page.evaluate('''()=>JSON.stringify({fields:[...document.querySelectorAll('.data-workbench textarea,.data-workbench select,.data-workbench input')].map(el=>[el.id,el.value,el.checked]),raw:document.querySelector('#data-copy').textContent,mode:document.querySelector('#data-modes [aria-pressed=true]').dataset.mode,hash:location.hash})''')
def loader(page,id):return page.locator('[data-load-csv-example="'+id+'"]')
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'])
        ctx.route('**/*',guard);page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('request',lambda r:mutations.append(r.url) if r.method not in ['GET','HEAD'] else None)
        page.goto(base+'/');expect(page.locator('.tools-grid .tool-card:visible')).to_have_count(24)
        search_results={}
        queries={'order items':'csv-to-json','flatten JSON':'csv-to-json','JSON tree':'json-minify','json-to-csv':'csv-to-json','items order':'csv-to-json','JSON→CSV':'csv-to-json'}
        for query,slug in queries.items():
            page.locator('#tool-filter').fill(query)
            expect(page.locator('.tools-grid .tool-card[href="/'+slug+'/"]')).to_be_visible()
            page.locator('.search-trigger').click();page.locator('#global-search').fill(query)
            expect(page.locator('#search-list a[href="/'+slug+'/"]')).to_be_visible()
            search_results[query]=page.locator('#search-list a:visible').evaluate_all('(links)=>links.map(a=>a.getAttribute("href"))')
            page.keyboard.press('Escape');expect(page.locator('#search-dialog')).to_be_hidden()
        page.locator('#tool-filter').fill('csv.*');expect(page.locator('#filter-empty')).to_be_visible()
        page.locator('#tool-filter-clear').click();expect(page.locator('#tool-filter')).to_be_focused()
        page.locator('[data-category="2"]').click();page.locator('#tool-filter').fill('order items')
        expect(page.locator('#filter-empty')).to_be_visible()
        page.locator('[data-category="all"]').click();expect(page.locator('.tools-grid .tool-card:visible')).to_have_count(1)
        page.keyboard.press('Control+k');page.locator('#global-search').fill('zz-no-matches')
        expect(page.locator('#search-empty')).to_be_visible();page.keyboard.press('Enter');assert page.url==base+'/'
        page.locator('#global-search').fill('order items');page.keyboard.press('Enter')
        page.wait_for_url(base+'/csv-to-json/');expect(page.locator('[data-csv-apply="expansion"]')).to_be_enabled()
        expect(page.locator('.csv-workflow-links a')).to_have_count(3)
        for href in page.locator('.csv-workflow-links a').evaluate_all('(links)=>links.map(a=>a.getAttribute("href"))'):
            expect(page.locator(href)).to_have_count(1)
        for kind,id in [('columns','csv-column-example'),('selection','json-csv-example'),('expansion','json-csv-expand-example')]:
            loader(page,id).click();expect(page.locator('#data-output-label')).to_be_focused()
            expect(page.locator('#data-input')).to_have_value(CASES[kind]['input'])
            # Static expected text is authoritative for each public case's exact representation.
            source_id={'columns':'csv-column-case-expected','selection':'json-csv-case-expected','expansion':'json-csv-expand-expected'}[kind]
            expected=page.locator('#'+source_id).text_content()
            assert copy_output(page)==expected,(kind,copy_output(page),expected)
            before=snapshot(page)
            for target,focus in [('input','data-input'),('settings','csv-columns-load' if kind=='columns' else 'json-csv-mode'),('result','data-output-label')]:
                page.locator('.csv-workspace-jumps [data-csv-jump="'+target+'"]').click()
                expect(page.locator('#'+focus)).to_be_focused();assert snapshot(page)==before,(kind,target)
            page.locator('[data-csv-apply="'+kind+'"]').click();expect(page.locator('#data-output-label')).to_be_focused()
            assert copy_output(page)==expected
            with page.expect_download() as download:page.locator('#data-download').click()
            download.value.save_as(OUT/(kind+'-result.txt'));assert (OUT/(kind+'-result.txt')).read_bytes()==expected.encode()
        # Current settings are applied, errors focus the alert and invalidate old output.
        page.locator('#json-csv-empty-array').select_option('skip')
        page.locator('[data-csv-apply="expansion"]').click();expect(page.locator('#json-csv-expansion-result')).to_contain_text('1 parents skipped')
        expect(page.locator('#data-output-label')).to_be_focused()
        page.locator('#json-csv-array-path').fill('/missing')
        page.locator('#json-csv-absent-array').select_option('error')
        page.locator('[data-csv-apply="expansion"]').click();expect(page.locator('#data-error')).to_be_focused()
        expect(page.locator('#data-output')).to_have_value('');expect(page.locator('#data-download')).to_be_disabled()
        loader(page,'json-csv-expand-example').click()
        # The new action must cancel a pending file read just like a newer input edit.
        page.evaluate('''()=>{File.prototype.arrayBuffer=function(){return new Promise(resolve=>window.releaseNavFile=()=>resolve(new TextEncoder().encode('[{"stale":1}]').buffer))}}''')
        page.locator('#data-file').set_input_files({'name':'late.json','mimeType':'application/json','buffer':b'[{"stale":1}]'})
        expect(page.locator('#data-file-note')).to_have_text('Reading file locally…')
        page.locator('[data-csv-apply="expansion"]').click();page.evaluate('window.releaseNavFile()')
        expect(page.locator('#data-file-note')).to_contain_text('cancelled');expect(page.locator('#data-input')).to_have_value(CASES['expansion']['input'])
        expect(page.locator('#data-output')).to_have_value(CASES['expansion']['expected'])
        # Native explanatory disclosures never mutate data.
        before=snapshot(page)
        for details in page.locator('.csv-settings-help:visible').all():
            details.locator('summary').click();details.locator('summary').click()
        assert snapshot(page)==before
        page.locator('.share-trigger').click();expect(page.locator('#share-url')).to_have_value('https://parsecove.com/csv-to-json/');page.keyboard.press('Escape')
        assert page.evaluate('localStorage.length+sessionStorage.length')==0
        widths=[]
        for width in [320,390,768,1440]:
            page.set_viewport_size({'width':width,'height':844 if width<800 else 1000});page.goto(base+'/csv-to-json/')
            loader(page,'json-csv-expand-example').click()
            gap=page.evaluate('''()=>{const field=document.querySelector('#json-csv-item-headers').getBoundingClientRect(),action=document.querySelector('[data-csv-apply="expansion"]').getBoundingClientRect();return action.top-field.bottom}''')
            assert 0<=gap<=60,(width,gap)
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
            page.locator('#json-csv-item-headers').scroll_into_view_if_needed()
            page.screenshot(path=str(OUT/('settings-'+str(width)+'.png')))
            widths.append({'width':width,'fieldToActionGap':round(gap,2),'overflow':False})
        # Existing mobile navigation still traps and restores focus after the search changes.
        page.set_viewport_size({'width':390,'height':844});page.locator('.mobile-menu').click()
        expect(page.locator('.sidebar-close')).to_be_focused();expect(page.locator('.app-shell')).to_have_js_property('inert',True)
        page.keyboard.press('Shift+Tab');expect(page.locator('.privacy-link')).to_be_focused()
        page.keyboard.press('Tab');expect(page.locator('.sidebar-close')).to_be_focused()
        page.keyboard.press('Escape');expect(page.locator('.mobile-menu')).to_be_focused()
        static=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':844});static.route('**/*',guard)
        nojs=static.new_page();nojs.goto(base+'/csv-to-json/')
        expect(nojs.locator('[data-load-csv-example]')).to_have_count(3)
        for button in nojs.locator('[data-load-csv-example]').all():expect(button).to_be_disabled()
        for href in nojs.locator('.csv-workflow-links a').evaluate_all('(links)=>links.map(a=>a.getAttribute("href"))'):expect(nojs.locator(href)).to_be_visible()
        nojs.goto(base+'/');expect(nojs.locator('.tools-grid .tool-card:visible')).to_have_count(24)
        static.close();ctx.close();browser.close()
    assert not errors,errors
    assert not external,external
    assert not mutations,mutations
    report={'status':'passed','search':search_results,'responsive':widths,'checks':['all-word search and Enter navigation','category filtering and literal queries','three explicit case loaders with exact copy/download','navigation preserves inputs, settings, result and URL','settings actions and error focus','late file cancellation','native details','private sharing and empty storage','mobile keyboard focus','readable no-JS cases'],'pageErrors':errors,'externalRequests':external,'mutationRequests':mutations}
    (OUT/'browser-report.json').write_text(json.dumps(report,indent=2));print(json.dumps({'status':'passed','report':str(OUT/'browser-report.json')}))
finally:server.shutdown();server.server_close()
