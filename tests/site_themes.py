"""Site appearance, persistence, isolation and rendered text contrast with ads mocked."""
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
import base64,json,xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright,expect
from serve_embed import ROOT,Site,ADS

OUT=Path('/workspace/work/parsecove-theme-buttons-qa-2026-12-08');OUT.mkdir(exist_ok=True)
KEY='parsecove.theme.v1';DARK='rgb(16, 26, 43)';LIGHT='rgb(245, 247, 250)'
SCAN=(ROOT/'tests/theme_contrast.js').read_text()
urls=[n.text for n in ET.parse(ROOT/'dist/sitemap.xml').findall('.//{*}loc')]
for file in (ROOT/'dist').rglob('*.html'):
    source=file.read_text()
    if 'embed' in file.relative_to(ROOT/'dist').parts:assert 'site-theme.' not in source
    else:
        assert source.count('id="site-theme"')==1
        assert source.count('data-site-theme=')==2
        assert '<select id="site-theme"' not in source
        assert source.index('/site-theme.js')<source.index('rel="stylesheet"')
        assert 'type="module" src="/assets/runtime/' not in source.split('/site-theme.js')[0]
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors=[];unexpected=[];uploads=[];requests=[];contrasts=[];layouts=[];mocked=[]
def guard(route):
    url=route.request.url
    if url==ADS:
        mocked.append(url);route.fulfill(status=200,content_type='application/javascript',body='/* Mock advertising during theme QA. */')
    elif url.startswith((base+'/','blob:','data:','about:')):route.continue_()
    else:unexpected.append(url);route.abort()
def configure(context):
    context.route('**/*',guard)
    context.on('page',lambda page:page.on('pageerror',lambda e:errors.append(str(e))))
    context.on('request',lambda r:requests.append(r.url) if r.url.startswith(base+'/') else None)
    context.on('request',lambda r:uploads.append(r.url) if r.method not in ['GET','HEAD'] else None)
    return context
def ready(page):
    expect(page.locator('[data-site-theme="light"]')).to_be_enabled()
    expect(page.locator('[data-site-theme="dark"]')).to_be_enabled()
def choose(page,theme):
    page.locator(f'[data-site-theme="{theme}"]').click()
    expect(page.locator(f'[data-site-theme="{theme}"]')).to_have_attribute('aria-pressed','true')
    expect(page.locator('#site-theme [aria-pressed="true"]')).to_have_count(1)
def contrast(page,label):
    result=page.evaluate(SCAN);contrasts.append({'page':label,**result})
    assert not result['failures'],(label,result['failures'])
try:
 with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    ctx=configure(browser.new_context(viewport={'width':1440,'height':1100},reduced_motion='reduce',color_scheme='light',permissions=['clipboard-read','clipboard-write']))
    ctx.add_init_script("window.themePaints=[];new PerformanceObserver(list=>{for(const e of list.getEntries())if(e.name==='first-contentful-paint')themePaints.push(document.documentElement.dataset.theme)}).observe({type:'paint',buffered:true})")
    page=ctx.new_page();page.goto(base+'/');ready(page)
    expect(page.locator('html')).to_have_attribute('data-theme','light');expect(page.locator('html')).to_have_attribute('data-theme-preference','system')
    expect(page.get_by_role('group',name='Color theme')).to_be_visible()
    assert page.locator('#site-theme button').all_text_contents()==['Day','Night']
    expect(page.locator('[data-site-theme="light"]')).to_have_attribute('aria-pressed','true')
    expect(page.locator('[data-site-theme="dark"]')).to_have_attribute('aria-pressed','false')
    assert page.evaluate('localStorage.length===0')
    page.evaluate("localStorage.setItem('unrelated-setting','keep')")
    choose(page,'dark');expect(page.locator('body')).to_have_css('background-color',DARK)
    assert page.evaluate('(key)=>localStorage.getItem(key)',KEY)=='dark'
    page.goto(base+'/base64/');expect(page.locator('html')).to_have_attribute('data-theme','dark')
    page.wait_for_function('themePaints.length>0');assert page.evaluate('themePaints[0]')=='dark'
    page.locator('#b64-modes [data-mode="encode"]').click();source='Hello, 世界 👋'
    page.locator('#b64-input').fill(source);page.locator('#b64-convert').click()
    encoded=base64.b64encode(source.encode()).decode();expect(page.locator('#b64-output')).to_have_value(encoded)
    metadata=page.locator('script[type="application/ld+json"]').text_content();canonical=page.locator('link[rel="canonical"]').get_attribute('href');url=page.url
    page.wait_for_load_state('networkidle');before=len(requests)
    for theme in ['light','dark','light','dark']:
        choose(page,theme)
        expect(page.locator('#b64-input')).to_have_value(source);expect(page.locator('#b64-output')).to_have_value(encoded)
        assert page.url==url and page.locator('link[rel="canonical"]').get_attribute('href')==canonical
        assert page.locator('script[type="application/ld+json"]').text_content()==metadata
    page.locator('[data-site-theme="light"]').focus();page.keyboard.press('Enter');expect(page.locator('html')).to_have_attribute('data-theme','light')
    page.locator('[data-site-theme="dark"]').focus();page.keyboard.press('Space');expect(page.locator('html')).to_have_attribute('data-theme','dark')
    expect(page.locator('#b64-input')).to_have_value(source);expect(page.locator('#b64-output')).to_have_value(encoded)
    assert len(requests)==before,'Changing site appearance must not fetch data or converter resources'
    assert set(page.evaluate('Object.keys(localStorage)'))=={KEY,'unrelated-setting'}
    page.locator('#b64-modes [data-mode="decode"]').click();page.locator('#b64-input').fill('Zh==');page.locator('#b64-convert').click()
    expect(page.locator('#b64-error')).to_be_visible();contrast(page,'validation-error-night')
    page.locator('#b64-modes [data-mode="encode"]').click();page.locator('#b64-input').fill(source);page.locator('#b64-convert').click()
    expect(page.locator('#b64-output')).to_have_value(encoded)
    other=ctx.new_page();other.goto(base+'/guides/utf8-bom/');expect(other.locator('html')).to_have_attribute('data-theme','dark')
    choose(other,'light');expect(page.locator('html')).to_have_attribute('data-theme','light')
    other.evaluate('(key)=>localStorage.removeItem(key)',KEY);expect(page.locator('html')).to_have_attribute('data-theme-preference','system')
    assert page.evaluate('(key)=>localStorage.getItem(key)',KEY) is None
    assert page.evaluate("localStorage.getItem('unrelated-setting')")=='keep'
    page.emulate_media(color_scheme='dark');expect(page.locator('html')).to_have_attribute('data-theme','dark')
    expect(page.locator('[data-site-theme="dark"]')).to_have_attribute('aria-pressed','true')
    choose(page,'light');page.emulate_media(color_scheme='light');page.emulate_media(color_scheme='dark')
    expect(page.locator('html')).to_have_attribute('data-theme','light')
    other.evaluate('(key)=>localStorage.removeItem(key)',KEY);expect(page.locator('html')).to_have_attribute('data-theme','dark')
    other.evaluate('(key)=>localStorage.setItem(key,"invalid-theme")',KEY)
    expect(page.locator('html')).to_have_attribute('data-theme-preference','system');expect(page.locator('html')).to_have_attribute('data-theme','dark')
    choose(page,'dark');other.close()
    # Actual color values, transparency and the image backing remain independent.
    page.goto(base+'/hex-to-rgb/');expect(page.locator('#color-input')).to_be_visible()
    page.locator('#color-input').fill('#33669980');expect(page.locator('#color-rgb-output')).to_have_value('rgba(51, 102, 153, 0.501961)')
    color=page.locator('#color-fill').evaluate('e=>getComputedStyle(e).backgroundColor')
    for theme in ['light','dark']:
        choose(page,theme)
        expect(page.locator('#color-rgb-output')).to_have_value('rgba(51, 102, 153, 0.501961)')
        assert page.locator('#color-fill').evaluate('e=>getComputedStyle(e).backgroundColor')==color
    # The public embed appearance is selected independently of the main site's mode.
    page.goto(base+'/px-to-rem/');expect(page.locator('[data-open-embed]')).to_be_enabled();page.locator('[data-open-embed]').click()
    page.locator('#embed-preview').click();frame=page.frame_locator('#embed-preview-slot iframe')
    expect(frame.locator('#embed-input')).to_be_enabled();expect(frame.locator('html')).to_have_attribute('data-embed-theme','light')
    expect(frame.locator('body')).to_have_css('background-color','rgb(247, 249, 252)')
    page.locator('#embed-theme').select_option('dark');expect(frame.locator('html')).to_have_attribute('data-embed-theme','dark')
    contrast(page,'sharing-dialog-night');page.locator('#share-close').click()
    ctx.close()
    # Check all indexable pages in Night, then responsive controls in both modes.
    dark=configure(browser.new_context(color_scheme='dark',reduced_motion='reduce',viewport={'width':1440,'height':1100}));page=dark.new_page()
    for url in urls:
        page.goto(base+urlsplit(url).path);ready(page)
        page.wait_for_load_state('networkidle')
        expect(page.locator('html')).to_have_attribute('data-theme','dark');contrast(page,url)
    for width in [320,390,768,1440]:
        page.set_viewport_size({'width':width,'height':1000})
        for route in ['/','/base64/','/json-minify/','/guides/utf8-bom/']:
            page.goto(base+route);ready(page)
            for theme in ['light','dark']:
                choose(page,theme);expect(page.locator(f'[data-site-theme="{theme}"]')).to_have_attribute('aria-pressed','true')
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,route,theme)
                boxes=page.locator('#site-theme button').evaluate_all('els=>els.map(el=>{const r=el.getBoundingClientRect();return {x:r.x,y:r.y,width:r.width,height:r.height}})')
                assert all(box['width']>=60 and box['height']>=36 for box in boxes) and abs(boxes[0]['y']-boxes[1]['y'])<1,(width,route,boxes)
                contrast(page,f'{route} {width} {theme}');layouts.append((route,width,theme))
                if width in [320,1440] and route=='/':page.locator('#site-theme').screenshot(path=str(OUT/f'theme-buttons-{theme}-{width}.png'))
                if width in [320,1440] and route in ['/','/base64/']:
                    page.screenshot(path=str(OUT/f'{"home" if route=="/" else "base64"}-{theme}-{width}.png'))
        page.goto(base+'/base64/');choose(page,'dark')
        page.locator('.search-trigger').click();expect(page.locator('#search-dialog')).to_be_visible();contrast(page,f'search {width}')
        assert page.locator('#search-dialog').evaluate('e=>e.scrollWidth<=e.clientWidth');page.locator('#search-close').click()
        page.locator('.share-trigger').click();contrast(page,f'share {width}')
        assert page.locator('#share-dialog').evaluate('e=>e.scrollWidth<=e.clientWidth');page.locator('#share-close').click()
    page.emulate_media(forced_colors='active');choose(page,'light');expect(page.locator('[data-site-theme="light"]')).to_be_focused();choose(page,'dark');page.emulate_media(forced_colors='none')
    dark.close()
    blocked=configure(browser.new_context(color_scheme='light'))
    blocked.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new DOMException('Blocked','SecurityError')}})")
    page=blocked.new_page();page.goto(base+'/');ready(page)
    choose(page,'dark');expect(page.locator('body')).to_have_css('background-color',DARK);blocked.close()
    nojs=configure(browser.new_context(java_script_enabled=False,color_scheme='dark',viewport={'width':390,'height':900}))
    page=nojs.new_page();page.goto(base+'/base64/');expect(page.locator('[data-site-theme="light"]')).to_be_disabled();expect(page.locator('[data-site-theme="dark"]')).to_be_disabled();expect(page.locator('body')).to_have_css('background-color',DARK)
    assert page.locator('#b64-input').input_value()=='SGVsbG8sIHdvcmxkIQ=='
    nojs.close();browser.close()
finally:
    server.shutdown();server.server_close()
assert not errors and not unexpected and not uploads,(errors,unexpected,uploads)
report={'indexable_night_pages':len(urls),'text_contrast_checks':sum(r['checks'] for r in contrasts),'responsive_page_theme_layouts':len(layouts),'direct_day_night_buttons_and_keyboard':True,'saved_choice_before_first_paint':True,'default_system_manual_choice_and_cross_tab_sync':True,'blocked_storage_and_no_js_fallback':True,'theme_only_storage_and_no_conversion_changes':True,'actual_colors_and_independent_embeds':True,'page_errors':errors,'unexpected_requests':unexpected,'uploads':uploads}
(OUT/'browser-results.json').write_text(json.dumps(report,indent=2)+'\n');(OUT/'contrast-results.json').write_text(json.dumps(contrasts,indent=2)+'\n');print(json.dumps(report,indent=2))
