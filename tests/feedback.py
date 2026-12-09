"""Reviewed email drafts, recipient accuracy, input isolation and accessible fallbacks."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urlsplit
import json, xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright, expect
from serve_embed import ROOT, Site, ADS

OUT = Path('/workspace/work/parsecove-feedback-types-qa-2026-12-09')
OUT.mkdir(exist_ok=True)
EMAIL = 'joshua880604@gmail.com'
PRIVATE = 'PRIVATE_FEEDBACK_7291'
SCAN = (ROOT/'tests/theme_contrast.js').read_text()
server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Site, directory=str(ROOT/'dist')))
Thread(target=server.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{server.server_port}'
errors, external, uploads, layouts, contrasts = [], [], [], [], []
pages = [urlsplit(n.text).path for n in ET.parse(ROOT/'dist/sitemap.xml').findall('.//{*}loc')] + ['/404.html']
drafts = 0


def guard(route):
    url = route.request.url
    if url == ADS:
        route.fulfill(content_type='application/javascript', body='/* Ads mocked for feedback QA. */')
    elif url.startswith((base+'/', 'blob:', 'data:', 'about:')):
        route.continue_()
    else:
        external.append(url)
        route.abort()


def setup(context):
    context.route('**/*', guard)
    context.on('page', lambda pg: pg.on('pageerror', lambda e: errors.append(str(e))))
    context.on('request', lambda r: uploads.append(r.url) if r.method not in ['GET', 'HEAD'] else None)
    return context


def state(page):
    return page.locator('textarea,input,select').evaluate_all('els=>els.filter(el=>!el.closest("#feedback-dialog")).map(el=>({id:el.id,value:el.value,checked:el.checked,files:el.files?[...el.files].map(f=>[f.name,f.size]):null}))')


def open_feedback(page, selector='.feedback-header'):
    link = page.locator(selector)
    expect(link).to_have_attribute('aria-controls', 'feedback-dialog')
    link.click()
    expect(page.locator('#feedback-dialog')).to_be_visible()
    expect(page.locator('[data-feedback-kind="bug"]')).to_be_focused()
    expect(page.locator('[data-feedback-kind="bug"]')).to_have_attribute('aria-pressed','true')


def choose_type(page, kind):
    page.locator('[data-feedback-kind="'+kind+'"]').click()
    expect(page.locator('[data-feedback-kind="'+kind+'"]').first).to_have_attribute('aria-pressed','true')
    expect(page.locator('[data-feedback-kind="'+('feature' if kind=='bug' else 'bug')+'"]').first).to_have_attribute('aria-pressed','false')


try:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path='/usr/bin/chromium', headless=True, args=['--no-sandbox'])
        ctx = setup(browser.new_context(viewport={'width':1440,'height':1000}, reduced_motion='reduce', permissions=['clipboard-read','clipboard-write']))
        page = ctx.new_page()
        for path in pages:
            page.goto(base+path+'?input='+PRIVATE+'#'+PRIVATE)
            open_feedback(page)
            public = page.locator('link[rel="canonical"]').get_attribute('href') if path != '/404.html' else 'https://parsecove.com/'
            assert PRIVATE not in page.locator('#feedback-dialog').text_content()
            expect(page.locator('#feedback-notice')).to_contain_text('email draft')
            expect(page.locator('.feedback-recipient')).to_contain_text(EMAIL)
            assert 'GitHub' not in page.locator('#feedback-dialog').text_content()
            assert page.locator('#feedback-dialog input,#feedback-dialog textarea:not([readonly]),#feedback-dialog form').count() == 0
            template = page.locator('#feedback-template').input_value()
            assert 'To: '+EMAIL in template and public in template and PRIVATE not in template
            expect(page.locator('#feedback-copy-email')).to_be_enabled()
            for kind in ['bug', 'feature']:
                choose_type(page,kind)
                link = page.locator('#feedback-email-draft')
                url = urlsplit(link.get_attribute('href'));query = parse_qs(url.query)
                assert url.scheme == 'mailto' and url.path == EMAIL
                assert set(query) == {'subject','body'}
                assert query['subject'][0].startswith('[ParseCove problem]' if kind == 'bug' else '[ParseCove suggestion]')
                assert public in query['body'][0] and PRIVATE not in str(query)
                assert '\r\n' in query['body'][0] and '%20' in url.query and '+' not in url.query
                assert link.get_attribute('target') is None
                drafts += 1
                mail = query
                gmail = page.locator('.feedback-gmail');url = urlsplit(gmail.get_attribute('href'));query = parse_qs(url.query)
                assert url.scheme == 'https' and url.netloc == 'mail.google.com' and url.path == '/mail/'
                assert query['view'] == ['cm'] and query['fs'] == ['1'] and query['to'] == [EMAIL]
                assert query['su'] == mail['subject'] and query['body'] == mail['body']
                assert public in query['body'][0] and PRIVATE not in str(query)
                assert gmail.get_attribute('target') == '_blank' and gmail.get_attribute('rel') == 'noopener noreferrer'
                assert gmail.get_attribute('referrerpolicy') == 'no-referrer'
                copied = page.locator('#feedback-template').input_value()
                assert copied == 'To: '+EMAIL+'\nSubject: '+mail['subject'][0]+'\n\n'+mail['body'][0].replace('\r\n','\n')
                assert ('Steps to reproduce:' in copied) == (kind=='bug')
                assert ('What would help?' in copied) == (kind=='feature')
                drafts += 1
            page.keyboard.press('Escape')
            expect(page.locator('#feedback-dialog')).not_to_be_visible()
            expect(page.locator('.feedback-header')).to_be_focused()
            assert not page.locator('body').evaluate('el=>el.classList.contains("feedback-open")')

        # A real conversion and a selected local file survive opening and closing feedback.
        page.goto(base+'/base64/?secret='+PRIVATE+'#'+PRIVATE)
        page.locator('#b64-modes [data-mode="encode"]').click()
        page.locator('#b64-input').fill(PRIVATE)
        page.locator('#b64-convert').click()
        expect(page.locator('#b64-output')).not_to_be_empty()
        before, original_url = state(page), page.url
        open_feedback(page)
        assert PRIVATE not in page.locator('#feedback-dialog').inner_html()
        page.locator('#feedback-copy-email').click()
        expect(page.locator('#feedback-copy-status')).to_have_text('Email address copied.')
        assert page.evaluate('navigator.clipboard.readText()') == EMAIL
        page.locator('[data-feedback-kind="feature"]').focus();page.keyboard.press('Space')
        expect(page.locator('[data-feedback-kind="feature"]')).to_have_attribute('aria-pressed','true')
        expect(page.locator('#feedback-copy-status')).to_have_text('')
        page.locator('#feedback-copy-details summary').click()
        page.locator('#feedback-copy-template').click()
        expect(page.locator('#feedback-copy-status')).to_contain_text('Feedback template copied.')
        copied = page.evaluate('navigator.clipboard.readText()')
        assert copied == page.locator('#feedback-template').input_value()
        assert EMAIL in copied and 'https://parsecove.com/base64/' in copied and PRIVATE not in copied
        assert '[ParseCove suggestion]' in copied and 'What would help?' in copied
        page.locator('#feedback-copy-details summary').click()
        # Exercise draft links without opening a mail client or sending a message.
        page.evaluate('''window.feedbackDrafts=[];document.querySelectorAll('#feedback-email-draft,.feedback-gmail').forEach(a=>a.addEventListener('click',e=>{e.preventDefault();window.feedbackDrafts.push(a.href)}));''')
        for kind in ['bug','feature']:
            choose_type(page,kind)
            for selector in ['#feedback-email-draft','.feedback-gmail']:page.locator(selector).click()
        assert len(page.evaluate('window.feedbackDrafts')) == 4 and page.url == original_url
        for _ in range(12):
            page.keyboard.press('Tab')
            assert page.evaluate('!!document.activeElement.closest("#feedback-dialog")')
        page.locator('#feedback-close').focus();page.keyboard.press('Shift+Tab')
        expect(page.locator('#feedback-copy-details summary')).to_be_focused()
        page.locator('#feedback-close').click()
        assert state(page) == before and page.url == original_url
        page.locator('.feedback-footer').scroll_into_view_if_needed()
        scroll = page.evaluate('scrollY')
        open_feedback(page, '.feedback-footer')
        page.locator('#feedback-close').click()
        expect(page.locator('.feedback-footer')).to_be_focused()
        assert abs(page.evaluate('scrollY')-scroll) <= 1 and state(page) == before
        open_feedback(page)
        page.mouse.click(4, 4)
        expect(page.locator('#feedback-dialog')).not_to_be_visible()
        page.locator('.feedback-header').focus();page.keyboard.press('Enter')
        expect(page.locator('#feedback-dialog')).to_be_visible()
        page.keyboard.press('Escape')

        page.goto(base+'/guides/utf8-bom/')
        expect(page.locator('#bom-file')).to_be_enabled()
        page.locator('#bom-file').set_input_files({'name':PRIVATE+'.csv','mimeType':'text/csv','buffer':b'\xef\xbb\xbfid\n001\n'})
        expect(page.locator('#bom-file-download')).to_be_enabled()
        before = state(page)
        open_feedback(page)
        assert PRIVATE not in page.locator('#feedback-dialog').inner_html()
        page.keyboard.press('Escape')
        assert state(page) == before
        expect(page.locator('#bom-file-download')).to_be_enabled()

        for width in [320,390,768,1440]:
            for theme in ['light','dark']:
                for path in ['/','/json-compare/','/guides/utf8-bom/','/encoding-tools/']:
                    page.set_viewport_size({'width':width,'height':900})
                    page.goto(base+path)
                    page.locator('[data-site-theme="'+theme+'"]').click()
                    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), (width,theme,path,'page')
                    assert page.locator('.feedback-header').bounding_box()['width'] >= 40
                    open_feedback(page)
                    for kind in ['bug','feature']:
                        choose_type(page,kind)
                        if page.locator('#feedback-copy-details').get_attribute('open') is not None:page.locator('#feedback-copy-details summary').click()
                        for expanded in [False,True]:
                            if expanded:page.locator('#feedback-copy-details summary').click()
                            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'), (width,theme,path,'modal')
                            assert page.locator('#feedback-dialog').evaluate('el=>el.scrollWidth<=el.clientWidth+1'), (width,theme,path)
                            contrast = page.evaluate(SCAN)
                            assert not contrast['failures'], (width,theme,path,kind,expanded,contrast['failures'])
                            layouts.append([width,theme,path,kind,expanded]);contrasts.append(contrast['checks'])
                            if width in [390,1440] and path == '/json-compare/':
                                page.screenshot(path=str(OUT/f'feedback-{theme}-{width}-{kind}-{expanded}.png'))
                    page.keyboard.press('Escape')
        page.set_viewport_size({'width':568,'height':320})
        open_feedback(page)
        page.locator('.feedback-gmail').scroll_into_view_if_needed()
        expect(page.locator('.feedback-gmail')).to_be_in_viewport()
        page.keyboard.press('Escape')
        assert set(page.evaluate('Object.keys(localStorage)')) <= {'parsecove.theme.v1'}
        assert page.evaluate('Object.keys(sessionStorage)') == []
        ctx.close()

        # Clipboard failures offer manual copying and never claim success.
        for unavailable in ['denied','missing']:
            failed = setup(browser.new_context())
            stub = '{writeText:async()=>{throw new DOMException("Denied","NotAllowedError")}}' if unavailable=='denied' else 'undefined'
            failed.add_init_script('Object.defineProperty(navigator,"clipboard",{value:'+stub+'});')
            test = failed.new_page();test.goto(base+'/base64/')
            open_feedback(test)
            test.locator('#feedback-copy-email').click()
            expect(test.locator('#feedback-copy-status')).to_contain_text('Clipboard unavailable.')
            expect(test.locator('#feedback-copy-email')).to_be_enabled()
            test.locator('#feedback-copy-details summary').click()
            test.locator('#feedback-copy-template').click()
            expect(test.locator('#feedback-copy-status')).to_contain_text('copy it manually.')
            expect(test.locator('#feedback-template')).to_be_focused()
            assert test.locator('#feedback-template').evaluate('el=>el.selectionStart===0&&el.selectionEnd===el.value.length')
            assert 'copied.' not in test.locator('#feedback-copy-status').text_content()
            failed.close()

        # A pending write from a closed dialog cannot report success in a new session.
        delayed = setup(browser.new_context())
        delayed.add_init_script('Object.defineProperty(navigator,"clipboard",{value:{writeText:text=>new Promise(resolve=>{window.resolveFeedbackCopy=resolve;window.pendingFeedbackText=text})}});')
        test = delayed.new_page();test.goto(base+'/base64/')
        open_feedback(test);test.locator('#feedback-copy-email').click()
        expect(test.locator('#feedback-copy-email')).to_be_disabled()
        choose_type(test,'feature')
        expect(test.locator('#feedback-copy-email')).to_be_enabled()
        test.evaluate('window.resolveFeedbackCopy()')
        expect(test.locator('#feedback-copy-status')).to_have_text('')
        assert '[ParseCove suggestion]' in test.locator('#feedback-template').input_value()
        test.locator('#feedback-copy-email').click()
        expect(test.locator('#feedback-copy-email')).to_be_disabled()
        test.keyboard.press('Escape');open_feedback(test)
        expect(test.locator('#feedback-copy-email')).to_be_enabled()
        assert test.evaluate('window.pendingFeedbackText') == EMAIL
        test.evaluate('window.resolveFeedbackCopy()')
        expect(test.locator('#feedback-copy-status')).to_have_text('')
        delayed.close()

        # The static link remains usable without JavaScript or if the enhancement fails to load.
        for mode in ['no-js','missing-module']:
            fallback = setup(browser.new_context(java_script_enabled=mode!='no-js'))
            if mode == 'missing-module':
                fallback.route('**/feedback.js', lambda route: route.abort())
            static = fallback.new_page();static.goto(base+'/json-compare/')
            for selector in ['.feedback-header','.feedback-footer']:
                expect(static.locator(selector)).to_have_attribute('href', 'mailto:'+EMAIL+'?subject=ParseCove%20feedback')
                expect(static.locator(selector)).to_be_visible()
            fallback.close()

        # A converter module failure cannot disable the feedback control.
        isolated = browser.new_context();isolated.route('**/*',guard)
        isolated.route('**/app.js',lambda route: route.fulfill(content_type='application/javascript',body='throw Error("Expected converter isolation check");'))
        isolated_page = isolated.new_page();isolated_errors=[]
        isolated_page.on('pageerror',lambda e:isolated_errors.append(str(e)))
        isolated_page.goto(base+'/base64/')
        open_feedback(isolated_page);isolated_page.keyboard.press('Escape')
        assert isolated_errors == ['Expected converter isolation check']
        isolated.close();browser.close()
finally:
    server.shutdown();server.server_close()

assert not errors and not external and not uploads, (errors,external,uploads)
result = {'pages_with_feedback':len(pages),'email_drafts_checked':drafts,'recipient':EMAIL,'responsive_theme_layouts':len(layouts),'contrast_checks':sum(contrasts),'selected_type_matches_mail_gmail_and_clipboard':True,'actual_clipboard_payloads_verified':True,'missing_and_denied_clipboard_fallback':True,'stale_copy_completion_ignored_after_type_change_or_close':True,'input_and_file_state_preserved':True,'keyboard_and_focus_restoration':True,'no_js_and_failed_module_fallback':True,'independent_of_converter_module':True,'no_email_sent':True,'page_errors':errors,'external_requests':external,'uploads':uploads}
(OUT/'browser-report.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
