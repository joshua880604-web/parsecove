"""Exercise selected comparison contracts and nested record mapping without live ads."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json
from playwright.sync_api import sync_playwright, expect
from serve_embed import Site

ROOT = Path(__file__).resolve().parents[1]
OUT = Path('/workspace/work/parsecove-comparison-mapping-2026-12-01')
OUT.mkdir(exist_ok=True)
CASES = json.loads((ROOT / 'comparison-mapping-cases.json').read_text())
ADS = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Site, directory=str(ROOT / 'dist')))
Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}'
errors, external, mutations = [], [], []

def guard(route):
    if route.request.url == ADS:
        route.fulfill(content_type='application/javascript', body='/* mocked; no real ad traffic */', headers={'Access-Control-Allow-Origin': '*'})
    elif route.request.url.startswith((base + '/', 'data:', 'blob:')):
        route.continue_()
    else:
        external.append(route.request.url)
        route.abort()

def compare_report(page):
    return json.loads(page.locator('#compare-report').text_content())

def compare_inputs(page, left, right):
    page.locator('#compare-left').fill(left)
    page.locator('#compare-right').fill(right)
    page.locator('#compare-run').click()

def hold_file(page, text):
    page.evaluate('''text => {
        window.originalFileBuffer = File.prototype.arrayBuffer;
        File.prototype.arrayBuffer = function() {
            return new Promise(resolve => { window.releaseTestFile = () => {
                File.prototype.arrayBuffer = window.originalFileBuffer;
                resolve(new TextEncoder().encode(text).buffer);
            }; });
        };
    }''', text)

try:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/chromium', headless=True, args=['--no-sandbox'])
        ctx = browser.new_context(viewport={'width': 1440, 'height': 1000}, permissions=['clipboard-read', 'clipboard-write'])
        ctx.route('**/*', guard)
        page = ctx.new_page()
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('request', lambda r: mutations.append(r.url) if r.method not in ['GET', 'HEAD'] else None)
        page.goto(base + '/json-compare/')
        expect(page.locator('#compare-summary')).to_contain_text('4 differences')
        expect(page.locator('#compare-key-options')).to_be_hidden()
        page.locator('#compare-keyed-example').click()
        r = compare_report(page)
        d = r['differences'][0]
        assert len(r['differences']) == 1 and d['beforePath'] == '/items/1/price' and d['afterPath'] == '/items/0/price'
        expect(page.locator('.compare-source-paths')).to_contain_text('Right: /items/0/price')
        assert r['rules']['ignoredPaths'] == ['/updatedAt']
        page.locator('[data-copy="compare-report"]').click()
        exact = page.evaluate('navigator.clipboard.readText()')
        assert json.loads(exact) == r
        with page.expect_download() as download:
            page.locator('#compare-download').click()
        target = OUT / 'keyed-review.json'
        download.value.save_as(target)
        assert target.read_bytes() == exact.encode()
        for id in ['compare-keyed-left', 'compare-keyed-right', 'compare-keyed-expected']:
            page.locator(f'[data-copy="{id}"]').click()
            assert page.evaluate('navigator.clipboard.readText()') == page.locator('#' + id).text_content()
        page.locator('#compare-ignore-paths').fill('/updatedAt\n/missing')
        expect(page.locator('#compare-report')).to_have_text('')
        expect(page.locator('#compare-download')).to_be_disabled()
        page.locator('#compare-run').click()
        expect(page.locator('#compare-rule-status')).to_contain_text('1 not found')
        assert compare_report(page)['rules']['ignoreMatches'][-1] == {'path': '/missing', 'left': False, 'right': False}
        page.locator('#compare-unordered-example').click()
        r = compare_report(page)
        assert len(r['differences']) == 1 and r['differences'][0]['change'] == 'removed'
        compare_inputs(page, '[1,2,1]', '[1,1,2]')
        expect(page.locator('#compare-summary')).to_contain_text('Equal under the selected')
        for invalid, message in [('/0', 'Per-index'), ('#/id', 'JSON Pointer'), ('/x~2', 'JSON Pointer')]:
            page.locator('#compare-ignore-paths').fill(invalid)
            page.locator('#compare-run').click()
            expect(page.locator('#compare-error')).to_contain_text(message)
            expect(page.locator('#compare-download')).to_be_disabled()
            expect(page.locator('#compare-report')).to_have_text('')
        page.locator('#compare-keyed-example').click()
        compare_inputs(page, '{"items":[{"id":1},{"id":1.0}]}', '{"items":[]}')
        expect(page.locator('#compare-error')).to_contain_text('duplicate item key')
        compare_inputs(page, '{"items":[{}]}', '{"items":[]}')
        expect(page.locator('#compare-error')).to_contain_text('needs an object')
        page.locator('#compare-keyed-example').click()
        page.locator('#compare-left-file').set_input_files({'name': 'left.json', 'mimeType': 'application/json', 'buffer': CASES['compare']['left'].encode()})
        expect(page.locator('#compare-summary')).to_contain_text('1 difference')
        hold_file(page, '{"items":[{"id":"old"}]}')
        page.locator('#compare-left-file').set_input_files({'name': 'delayed.json', 'mimeType': 'application/json', 'buffer': b'{}'})
        expect(page.locator('#compare-run')).to_be_disabled()
        page.locator('#compare-left').fill(CASES['compare']['left'])
        page.locator('#compare-run').click()
        page.evaluate('window.releaseTestFile()')
        expect(page.locator('#compare-left')).to_have_value(CASES['compare']['left'])
        assert len(compare_report(page)['differences']) == 1
        page.locator('.share-trigger').click()
        expect(page.locator('#share-url')).to_have_value('https://parsecove.com/json-compare/')
        page.locator('#share-close').click()

        page.goto(base + '/csv-to-json/')
        expect(page.locator('#data-error')).to_be_hidden()
        page.locator('#csv-mapping-example').click()
        expected = CASES['csv']['expected']
        expect(page.locator('#data-output')).to_have_value(expected)
        assert page.locator('#data-mapping-rows tr').count() == 4
        expect(page.locator('#data-mapping-rows')).to_contain_text('/orders/0/sku')
        for id in ['csv-nested-input', 'csv-nested-expected']:
            page.locator(f'[data-copy="{id}"]').click()
            assert page.evaluate('navigator.clipboard.readText()') == page.locator('#' + id).text_content()
        page.locator('[data-copy="data-copy"]').click()
        assert page.evaluate('navigator.clipboard.readText()') == expected
        with page.expect_download() as download:
            page.locator('#data-download').click()
        target = OUT / 'nested-record.json'
        download.value.save_as(target)
        assert target.read_bytes() == expected.encode()
        page.locator('#data-infer').check()
        expect(page.locator('#data-output')).to_have_value('')
        expect(page.locator('#data-mapping-preview')).to_be_hidden()
        page.locator('#data-convert').click()
        typed = json.loads(page.locator('#data-output').input_value())
        assert typed[0]['customer']['id'] == '001' and typed[0]['orders'][0]['qty'] == 2
        page.locator('#data-infer').uncheck()
        page.locator('#data-csv-format').select_option('jsonl')
        page.locator('#data-convert').click()
        exact = json.dumps(json.loads(expected)[0], ensure_ascii=False, separators=(',', ':')) + '\n'
        expect(page.locator('#data-output')).to_have_value(exact)
        with page.expect_download() as download:
            page.locator('#data-download').click()
        target = OUT / 'nested-record.jsonl'
        download.value.save_as(target)
        assert target.read_bytes() == exact.encode() and download.value.suggested_filename.endswith('.jsonl')
        page.locator('#data-header-mode').select_option('pointer')
        page.locator('#data-input').fill('"/id","/user/name"\n"001","Ada"\n')
        page.locator('#data-convert').click()
        assert json.loads(page.locator('#data-output').input_value()) == {'id': '001', 'user': {'name': 'Ada'}}
        page.locator('#data-headers').uncheck()
        expect(page.locator('#data-header-mode')).to_be_disabled()
        page.locator('#data-convert').click()
        assert page.locator('#data-output').input_value().splitlines() == ['["/id","/user/name"]', '["001","Ada"]']
        expect(page.locator('#data-mapping-preview')).to_be_hidden()
        page.locator('#csv-mapping-example').click()
        for source, message in [('a,a/b\nx,y', 'conflict'), ('items/1/id\nx', 'dense'), ('items/0/id,items/name\nx,y', 'mix')]:
            page.locator('#data-input').fill(source)
            page.locator('#data-convert').click()
            expect(page.locator('#data-error')).to_contain_text(message)
            expect(page.locator('#data-download')).to_be_disabled()
            expect(page.locator('#data-output')).to_have_value('')
            expect(page.locator('#data-mapping-preview')).to_be_hidden()
        page.locator('#data-input').fill('x/<img src=x onerror=window.__badMapping=true>\nsafe')
        page.locator('#data-convert').click()
        expect(page.locator('#data-error')).to_be_hidden()
        assert page.locator('#data-mapping-rows img').count() == 0 and not page.evaluate('window.__badMapping===true')
        page.locator('#csv-mapping-example').click()
        page.locator('#data-file').set_input_files({'name': 'nested.csv', 'mimeType': 'text/csv', 'buffer': CASES['csv']['input'].encode()})
        expect(page.locator('#data-output')).to_have_value(expected)
        hold_file(page, 'old/value\nstale')
        page.locator('#data-file').set_input_files({'name': 'old.csv', 'mimeType': 'text/csv', 'buffer': b'old/value\nstale'})
        page.locator('#data-header-mode').select_option('flat')
        page.evaluate('window.releaseTestFile()')
        expect(page.locator('#data-output')).to_have_value('')
        expect(page.locator('#data-input')).to_have_value(CASES['csv']['input'])
        page.locator('#data-convert').click()
        assert 'customer/id' in json.loads(page.locator('#data-output').input_value())[0]
        page.locator('.share-trigger').click()
        expect(page.locator('#share-url')).to_have_value('https://parsecove.com/csv-to-json/')
        page.locator('#share-close').click()
        page.goto(base + '/yaml-to-json/')
        expect(page.locator('#data-output')).not_to_be_empty()
        expect(page.locator('#data-error')).to_be_hidden()
        assert json.loads(page.locator('#data-output').input_value())['app'] == 'ParseCove'

        for slug, action, settings in [('json-compare', '#compare-keyed-example', '.compare-rule-options'), ('csv-to-json', '#csv-mapping-example', '.data-options')]:
            for width in [320, 390, 768, 1440]:
                page.set_viewport_size({'width': width, 'height': 1000})
                page.goto(base + '/' + slug + '/')
                page.locator(action).click()
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'), (slug, width)
                if width in [390, 1440]:
                    page.locator(settings).scroll_into_view_if_needed()
                    page.screenshot(path=str(OUT / f'{slug}-{width}.png'))
            assert page.evaluate('localStorage.length===0 && sessionStorage.length===0')
        static = browser.new_context(java_script_enabled=False)
        static.route('**/*', guard)
        for slug, id, value in [('json-compare', 'compare-keyed-left', CASES['compare']['left']), ('csv-to-json', 'csv-nested-expected', expected)]:
            nojs = static.new_page()
            nojs.goto(base + '/' + slug + '/')
            expect(nojs.locator('#' + id)).to_have_text(value, use_inner_text=False)
            expect(nojs.locator('noscript p.hint').last).to_contain_text('JavaScript enables')
            expect(nojs.locator('#compare-keyed-example' if slug == 'json-compare' else '#csv-mapping-example')).to_be_disabled()
            nojs.close()
        static.close()
        ctx.close()
        browser.close()
finally:
    server.shutdown()
    server.server_close()

assert not errors and not external and not mutations, (errors, external, mutations)
report = {'keyed_review_original_pointers_and_rules': 'passed', 'unordered_duplicate_counts': 'passed', 'invalid_rules_and_keys': 'passed', 'nested_json_jsonl_exact_downloads': 'passed', 'mapping_preview_types_and_errors': 'passed', 'literal_rendering': 'passed', 'file_read_revision_guards': 'passed', 'yaml_shared_controller': 'passed', 'responsive_widths': [320, 390, 768, 1440], 'no_javascript_cases': 'passed', 'clean_share_urls_and_no_input_storage': 'passed', 'real_ad_requests': 0, 'page_errors': errors, 'unexpected_external_requests': external, 'mutation_requests': mutations}
(OUT / 'browser-report.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
