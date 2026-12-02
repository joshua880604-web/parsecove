"""Browser checks for general UUID decoding and direct, exact JSONL-to-CSV export."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json,re
from playwright.sync_api import sync_playwright,expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1];OUT=Path('/workspace/work/parsecove-research-wave2-2026-12-01');OUT.mkdir(exist_ok=True)
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors=[];external=[];requests=[]
def guard(route):
    if route.request.url==ADS:route.fulfill(content_type='application/javascript',body='/* mocked */',headers={'Access-Control-Allow-Origin':'*'})
    elif route.request.url.startswith((base+'/', 'data:','blob:')):route.continue_()
    else:external.append(route.request.url);route.abort()
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(permissions=['clipboard-read','clipboard-write'],viewport={'width':1440,'height':1000});ctx.route('**/*',guard)
        page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:requests.append(r.url))
        page.goto(base+'/uuid-generator/');expect(page.locator('#uuid-status')).to_contain_text('10 UUIDs');page.locator('.tool-task-links a[href="#uuid-inspector"]').click();assert page.evaluate('location.hash')=='#uuid-inspector'
        for value,version in [('c232ab00-9414-11ec-b3c8-9f6bdeced846',1),('1ec9414c-232a-6b00-b3c8-9f6bdeced846',6)]:
            page.locator('#uuid-inspect-input').fill(value);page.locator('#uuid-inspect-run').click();report=json.loads(page.locator('#uuid-inspect-output').text_content());assert report['version']==version and report['unixNanoseconds']=='1645557742000000000'
        value='{017F22E2-79B0-7CC3-98C4-DC0C0C07398F}';page.locator('#uuid-inspect-input').fill(value);page.locator('#uuid-inspect-run').click();expect(page.locator('#uuid-inspect-error')).to_be_visible()
        page.locator('#uuid-flexible').check();expect(page.locator('#uuid-inspect-output')).to_have_text('');page.locator('#uuid-inspect-run').click();report=json.loads(page.locator('#uuid-inspect-output').text_content());assert report['inputFormat']=='GUID braces'
        raw='00000000-0000-0000-0000-000000000000\n<img src=x onerror="window.__badUuid=true">\n017f22e2-79b0-7cc3-98c4-dc0c0c07398f\n'
        page.locator('#uuid-inspect-input').fill(raw);page.locator('#uuid-inspect-run').click();report=json.loads(page.locator('#uuid-inspect-output').text_content());assert report['total']==3 and report['invalid']==1 and report['records'][1]['line']==2
        assert not page.evaluate('window.__badUuid===true');page.locator('[data-copy="uuid-inspect-output"]').click();exact=page.evaluate('navigator.clipboard.readText()');assert json.loads(exact)==report
        with page.expect_download() as d:page.locator('#uuid-inspect-download').click()
        target=OUT/'uuid-batch-report.json';d.value.save_as(target);assert target.read_bytes()==exact.encode()
        page.locator('.share-trigger').click();expect(page.locator('#share-url')).to_have_value('https://parsecove.com/uuid-generator/');page.locator('#share-close').click()
        # CSV is lazy: inspecting and paging alone does not load its parser.
        page.goto(base+'/jsonl-viewer/');expect(page.locator('#jsonl-total')).to_have_text('3');assert not any('jsonl-csv-core.js' in url for url in requests);page.locator('#jsonl-show-csv').click();expect(page.locator('#jsonl-output-format')).to_have_value('csv');expect(page.locator('#jsonl-csv-options')).to_be_visible()
        page.locator('[data-jsonl-example="csv"]').click();page.locator('#jsonl-export').click();expected='"/id","/user/name","/amount","/active"\n"001","Ada","9007199254740993",""\n"002","Lin, Mei","","true"\n'
        expect(page.locator('#jsonl-output')).to_have_value(expected);page.locator('[data-copy="jsonl-output-copy"]').click();assert page.evaluate('navigator.clipboard.readText()')==expected
        for id in ['input','result']:
            page.locator('[data-copy="jsonl-csv-case-'+id+'"]').click();assert page.evaluate('navigator.clipboard.readText()')==page.locator('#jsonl-csv-case-'+id).text_content()
        page.locator('#jsonl-search').fill('London');expect(page.locator('#jsonl-no-matches')).to_be_visible();page.locator('#jsonl-export').click();expect(page.locator('#jsonl-output')).to_have_value(expected)
        page.locator('#jsonl-csv-ending').select_option('crlf');expect(page.locator('#jsonl-output')).to_have_value('');page.locator('#jsonl-export').click();exact=expected.replace('\n','\r\n');expect(page.locator('#jsonl-output-copy')).to_have_text(exact,use_inner_text=False)
        with page.expect_download() as d:page.locator('#jsonl-download').click()
        target=OUT/'records.csv';d.value.save_as(target);assert target.read_bytes()==exact.encode();assert d.value.suggested_filename.endswith('.csv')
        for raw,valid,message in [('{"a":1}\nnull\n',True,'requires object records'),('{"a":1}\n\n',False,'')]:
            page.locator('#jsonl-input').fill(raw);page.locator('#jsonl-inspect').click()
            if valid:page.locator('#jsonl-export').click();expect(page.locator('#jsonl-export-error')).to_contain_text(message)
            else:expect(page.locator('#jsonl-export')).to_be_disabled()
            expect(page.locator('#jsonl-download')).to_be_disabled()
        for width in [320,390,768,1440]:
            page.set_viewport_size({'width':width,'height':1000});page.goto(base+'/jsonl-viewer/');page.locator('[data-jsonl-example="csv"]').click();page.locator('#jsonl-export').click();expect(page.locator('#jsonl-output')).not_to_be_empty();assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
            if width in [390,1440]:page.locator('#jsonl-csv-options').scroll_into_view_if_needed();page.screenshot(path=str(OUT/f'csv-settings-{width}.png'))
        # A delayed module import must not revive an export after its settings change.
        race=ctx.new_page();race.on('pageerror',lambda e:errors.append(str(e)));held=[]
        race.route(re.compile(r'/jsonl-csv-core\.js$'),lambda route:held.append(route));race.goto(base+'/jsonl-viewer/');race.locator('[data-jsonl-example="csv"]').click();race.locator('#jsonl-export').click();assert held
        race.locator('#jsonl-output-format').select_option('array');held[0].continue_();race.wait_for_load_state('networkidle');expect(race.locator('#jsonl-output')).to_have_value('');expect(race.locator('#jsonl-download')).to_be_disabled();race.locator('#jsonl-export').click();expect(race.locator('#jsonl-output')).not_to_be_empty();race.close()
        failed=ctx.new_page();failed.route(re.compile(r'/jsonl-csv-core\.js$'),lambda route:route.abort());failed.goto(base+'/jsonl-viewer/');failed.locator('[data-jsonl-example="csv"]').click();failed.locator('#jsonl-export').click();expect(failed.locator('#jsonl-export-error')).to_be_visible();failed.locator('#jsonl-output-format').select_option('array');failed.locator('#jsonl-export').click();expect(failed.locator('#jsonl-output')).not_to_be_empty();failed.close()
        assert page.evaluate('localStorage.length===0 && sessionStorage.length===0');ctx.close();browser.close()
finally:server.shutdown();server.server_close()
assert not errors and not external,(errors,external)
report={'uuid_general_versions_and_exact_time':'passed','uuid_opt_in_forms_and_mixed_batch':'passed','uuid_literal_output_and_exact_file':'passed','csv_published_case_and_exact_download':'passed','csv_full_dataset_export':'passed','csv_invalid_rows_and_types':'passed','csv_lazy_loading_import_race_and_failure':'passed','responsive_widths':[320,390,768,1440],'share_excludes_inputs':'passed','real_ad_requests':0,'page_errors':errors,'unexpected_external_requests':external}
(OUT/'browser-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
