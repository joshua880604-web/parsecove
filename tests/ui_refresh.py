"""Discovery, keyboard navigation and responsive workspace regression checks."""
import json
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from serve_embed import Site
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start()
BASE=f'http://127.0.0.1:{server.server_port}'
external=[];mocked=[]
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
def guard(route):
    if route.request.url==ADS:
        mocked.append(route.request.url)
        route.fulfill(status=200,content_type='application/javascript',body='/* mocked; no live advertising */')
    elif route.request.url.startswith((BASE+'/', 'data:', 'blob:', 'about:')):route.continue_()
    else:external.append(route.request.url);route.abort()
OUT = Path('/workspace/work/parsecove-design-qa')
OUT.mkdir(parents=True, exist_ok=True)

try:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/chromium', headless=True, args=['--no-sandbox'])
        context = browser.new_context(viewport={'width': 1440, 'height': 1000},permissions=['clipboard-read','clipboard-write'])
        context.route('**/*',guard)
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.goto(BASE)
        expect(page.locator('#quick-run')).to_be_enabled()
        expect(page.locator('#quick-output')).to_have_text('SGVsbG8sIGRldmVsb3Blci4=')
        page.locator('#quick-copy').click()
        assert page.evaluate('navigator.clipboard.readText()')=='SGVsbG8sIGRldmVsb3Blci4='
        page.locator('[data-quick-mode="json"]').click()
        expect(page.locator('#quick-output')).to_contain_text('9007199254740993')
        page.locator('#quick-input').fill('{"value":1e+500,"id":9007199254740993}')
        expect(page.locator('#quick-output')).to_be_empty()
        expect(page.locator('#quick-copy')).to_be_disabled()
        page.locator('#quick-run').click()
        expect(page.locator('#quick-output')).to_have_text('{\n  "value": 1e+500,\n  "id": 9007199254740993\n}')
        page.locator('#quick-input').fill('{"broken":}')
        page.locator('#quick-run').click()
        expect(page.locator('#quick-error')).to_contain_text('Invalid JSON')
        expect(page.locator('#quick-output')).to_be_empty()
        page.locator('[data-quick-mode="timestamp"]').click()
        page.locator('#quick-input').fill('-1');page.locator('#quick-run').click()
        expect(page.locator('#quick-output')).to_have_text('1969-12-31T23:59:59.000Z')
        expect(page.locator('#quick-full-tool')).to_have_attribute('href','/unix-timestamp-converter/')
        page.locator('[data-quick-mode="json"]').click()
        expect(page.locator('#quick-input')).to_have_value('{"broken":}')
        page.locator('#quick-example').click()
        expect(page.locator('#quick-output')).to_contain_text('9007199254740993')
        assert page.evaluate('location.search')==''
        assert page.evaluate('Object.keys(localStorage).length')==0
        page.evaluate('document.fonts.ready')
        assert page.evaluate('Array.from(document.fonts).some(f=>f.family==="Plex Sans"&&f.status==="loaded")')
        expect(page.locator('.nav-group')).to_have_count(4)
        expect(page.locator('nav[aria-label="Tools"] a.nav-item')).to_have_count(24)
        expect(page.locator('.tools-grid .tool-card:visible')).to_have_count(24)
        page.locator('[data-category="2"]').click()
        expect(page.locator('.tools-grid .tool-card:visible')).to_have_count(5)
        expect(page.locator('#filter-status')).to_have_text('5 tools found')
        page.locator('#tool-filter').fill('rem')
        expect(page.locator('.tools-grid .tool-card:visible')).to_have_count(3)
        page.locator('#tool-filter').fill('clamp')
        expect(page.locator('.tools-grid .tool-card:visible')).to_have_count(1)
        page.locator('[data-category="0"]').click()
        expect(page.locator('#filter-empty')).to_be_visible()
        page.locator('#tool-filter-clear').click()
        expect(page.locator('.tools-grid .tool-card:visible')).to_have_count(9)
        expect(page.locator('#tool-filter')).to_be_focused()
        page.locator('[data-category="all"]').click()
        expect(page.locator('.tool-group-heading:visible')).to_have_count(4)
        page.keyboard.press('Control+k')
        expect(page.locator('#search-dialog')).to_be_visible()
        expect(page.locator('#global-search')).to_be_focused()
        page.locator('#global-search').fill('timestamp')
        expect(page.locator('#search-list a[href="/unix-timestamp-converter/"]')).to_be_visible()
        page.keyboard.press('Escape')
        expect(page.locator('#search-dialog')).not_to_be_visible()

        # Drawer removes the obscured page from keyboard navigation and restores focus.
        page.set_viewport_size({'width': 390, 'height': 844})
        expect(page.locator('#sidebar')).to_have_js_property('inert', True)
        page.locator('.mobile-menu').click()
        expect(page.locator('.mobile-menu')).to_have_attribute('aria-expanded', 'true')
        expect(page.locator('.sidebar-close')).to_be_focused()
        expect(page.locator('.app-shell')).to_have_js_property('inert', True)
        page.keyboard.press('Shift+Tab')
        expect(page.locator('.privacy-link')).to_be_focused()
        page.keyboard.press('Tab')
        expect(page.locator('.sidebar-close')).to_be_focused()
        page.screenshot(path=str(OUT/'after-mobile-navigation.png'))
        page.keyboard.press('Escape')
        expect(page.locator('.mobile-menu')).to_be_focused()
        expect(page.locator('.app-shell')).to_have_js_property('inert', False)
        page.locator('.mobile-menu').click()
        page.locator('.sidebar-overlay').click(position={'x': 365, 'y': 100})
        expect(page.locator('.mobile-menu')).to_have_attribute('aria-expanded', 'false')
        page.locator('.mobile-menu').click()
        page.set_viewport_size({'width': 1440, 'height': 1000})
        expect(page.locator('#sidebar')).to_have_js_property('inert', False)
        expect(page.locator('.app-shell')).to_have_js_property('inert', False)

        # Static links remain available when scripting is disabled.
        nojs = browser.new_context(java_script_enabled=False, viewport={'width': 1440, 'height': 1000})
        nojs.route('**/*',guard)
        static = nojs.new_page()
        static.goto(BASE)
        expect(static.locator('#quick-input')).to_be_disabled()
        expect(static.locator('#quick-output')).not_to_be_empty()
        expect(static.locator('#quick-full-tool')).to_have_attribute('href','/base64/')
        expect(static.locator('.tools-grid a.tool-card:visible')).to_have_count(24)
        expect(static.locator('.group-overview:visible')).to_have_count(3)
        nojs.close()

        # A delayed JSON parser must not restore a result for an older input.
        delayed=browser.new_context(viewport={'width':390,'height':844})
        delayed.route('**/*',guard);held=[]
        delayed.route('**/json-document.js',lambda route:held.append(route))
        race=delayed.new_page();race.goto(BASE)
        expect(race.locator('#quick-run')).to_be_enabled()
        with race.expect_request('**/json-document.js'):
            race.locator('[data-quick-mode="json"]').click()
        expect(race.locator('#quick-run')).to_be_disabled()
        race.locator('#quick-input').fill('{"new":9007199254740993}')
        assert len(held)==1
        held[0].continue_()
        race.evaluate('async()=>{const entry=[...document.scripts].find(s=>s.src.endsWith("/app.js"));await import(entry.src.replace("/app.js","/json-document.js"));}')
        expect(race.locator('#quick-output')).to_be_empty()
        expect(race.locator('#quick-copy')).to_be_disabled()
        race.locator('#quick-run').click()
        expect(race.locator('#quick-output')).to_contain_text('9007199254740993')
        delayed.close()

        samples = [('', 'home'), ('csv-to-json/', 'csv'), ('hex-to-rgba/', 'rgba'),
                   ('unix-timestamp-converter/', 'timestamp'), ('guides/yaml-vs-json/', 'guide')]
        layouts = []
        for width in [320, 390, 768, 1024, 1440, 1920]:
            page.set_viewport_size({'width': width, 'height': 1000 if width > 800 else 844})
            for route, name in samples:
                page.goto(BASE+'/'+route)
                if name == 'csv':
                    expect(page.locator('#data-output')).not_to_have_value('')
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (route, width)
                header = page.locator('.topbar').bounding_box()
                page.evaluate('window.scrollTo(0,400)')
                assert abs(page.locator('.topbar').bounding_box()['y']) < 1, (route, width, 'sticky header')
                page.evaluate('window.scrollTo(0,0)')
                if width in [390, 1440]:
                    suffix = '-mobile' if width == 390 else ''
                    page.evaluate('document.fonts.ready')
                    page.screenshot(path=str(OUT/f'after-{name}{suffix}.png'))
                layouts.append({'route': '/'+route, 'width': width, 'overflow': False, 'sticky_header': True})
        assert not errors and not external, (errors,external)
        (OUT/'ui-checks.json').write_text(json.dumps({'errors': errors, 'layouts': layouts,
            'discovery': 'category and query combination, clear, no matches',
            'navigation': 'grouped links, modal search, drawer focus trap, Escape, backdrop, resize',
            'no_javascript': 'all 24 tool cards and complete static conversion example remain available', 'quick_conversion': 'exact numbers, UTF-8, explicit seconds, stale outputs, errors and independent mode inputs', 'mocked_ad_requests':len(mocked), 'unexpected_external_requests':external}, indent=2))
        browser.close()
    print('UI checks passed: discovery, keyboard navigation, 30 responsive layouts, no JavaScript links.')

finally:
    server.shutdown();server.server_close()
