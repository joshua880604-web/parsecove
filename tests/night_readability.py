"""Exercise real hover/focus states; every advertising request is mocked."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import json, os

from playwright.sync_api import sync_playwright, expect
from serve_embed import ROOT, Site, ADS

OUT = Path(os.environ.get('PARSECOVE_NIGHT_QA', '/workspace/work/parsecove-night-readability-qa-2026-12-10'))
OUT.mkdir(parents=True, exist_ok=True)
SCAN = (ROOT / 'tests/theme_contrast.js').read_text()
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Site, directory=str(ROOT / 'dist')))
Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}'
errors, unexpected, uploads, results, mocked = [], [], [], [], []

def guard(route):
    url = route.request.url
    if url == ADS:
        mocked.append(url)
        route.fulfill(status=200, content_type='application/javascript', body='/* Mock advertising during night readability QA. */')
    elif url.startswith((base + '/', 'data:', 'blob:', 'about:')):
        route.continue_()
    else:
        unexpected.append(url)
        route.abort()

def colors(locator):
    return locator.evaluate('''el => {
        const style = getComputedStyle(el);
        const rgb = style.backgroundColor.match(/[\\d.]+/g).map(Number);
        const luminance = rgb.slice(0, 3).map(v => {
            v /= 255; return v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4;
        }).reduce((sum, v, i) => sum + v * [.2126, .7152, .0722][i], 0);
        return {background: style.backgroundColor, luminance,
            heading: getComputedStyle(el.querySelector('h3')).color,
            description: getComputedStyle(el.querySelector('p')).color,
            focusVisible: el.matches(':focus-visible'), outline: style.outlineStyle,
            outlineWidth: parseFloat(style.outlineWidth)};
    }''')

def check(page, target, label, dark, focus=False):
    state = colors(target)
    if dark:
        assert state['luminance'] < .08, (label, 'Night interaction must retain a dark surface', state)
    else:
        assert state['background'] == 'rgb(237, 242, 250)', (label, 'Retain the existing Day hover surface', state)
    if focus:
        assert state['focusVisible'] and state['outline'] != 'none' and state['outlineWidth'] >= 2, (label, state)
    contrast = page.evaluate(SCAN)
    assert not contrast['failures'], (label, contrast['failures'])
    results.append({'state': label, **state, 'contrast_checks': contrast['checks']})

try:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/chromium', headless=True, args=['--no-sandbox'])
        for mode, system, js in [('manual-night', 'light', True), ('system-night', 'dark', True), ('no-js-night', 'dark', False), ('day', 'light', True)]:
            context = browser.new_context(color_scheme=system, java_script_enabled=js, reduced_motion='reduce', viewport={'width': 1920, 'height': 953})
            context.route('**/*', guard)
            context.on('request', lambda r: uploads.append(r.url) if r.method not in ('GET', 'HEAD') else None)
            page = context.new_page()
            page.on('pageerror', lambda e: errors.append(str(e)))
            page.goto(base + '/')
            if js:
                expect(page.locator('[data-site-theme="dark"]')).to_be_enabled()
                if mode == 'manual-night':
                    page.locator('[data-site-theme="dark"]').click()
            dark = mode != 'day'
            for width in [1920, 390]:
                page.set_viewport_size({'width': width, 'height': 953})
                cards = page.locator('#tools .tool-card')
                assert cards.count() == 25
                for index in range(cards.count()):
                    target = cards.nth(index)
                    name = target.locator('h3').inner_text()
                    target.hover()
                    check(page, target, f'{mode}/{width}/{name}/hover', dark)
                    page.mouse.move(0, 0)
                    target.focus()
                    page.keyboard.press('Tab')
                    page.keyboard.press('Shift+Tab')
                    expect(target).to_be_focused()
                    check(page, target, f'{mode}/{width}/{name}/keyboard', dark, focus=True)
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), (mode, width)
                if mode in ('manual-night', 'day'):
                    target = page.locator('#tools .tool-card[href="/json-unescape/"]')
                    target.hover()
                    page.evaluate('el => scrollTo(0, el.getBoundingClientRect().top + scrollY - 310)', target.element_handle())
                    target.hover()
                    page.screenshot(path=str(OUT / f'{mode}-hover-{width}.png'))
            if js:
                assert set(page.evaluate('Object.keys(localStorage)')) <= {'parsecove.theme.v1'}
            assert page.url == base + '/'
            context.close()
        browser.close()
finally:
    server.shutdown()
    server.server_close()

assert not errors and not unexpected and not uploads, (errors, unexpected, uploads)
report = {'interaction_states': len(results), 'text_contrast_checks': sum(r['contrast_checks'] for r in results),
          'page_errors': errors, 'unexpected_requests': unexpected, 'uploads': uploads,
          'mocked_advertising_requests': len(mocked), 'results': results}
(OUT / 'night-readability-results.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps({key: value for key, value in report.items() if key != 'results'}, indent=2))
