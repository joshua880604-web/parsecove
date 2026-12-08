"""Preview canvas choices never modify pixels, source text, image bytes or downloads."""
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import base64,hashlib,json,struct,zlib
from playwright.sync_api import sync_playwright,expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-theme-details-qa-2026-12-08');OUT.mkdir(parents=True,exist_ok=True)
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
# A technical RGBA fixture: transparent canvas with one white and one black bar.
def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
pixels=bytes(value for y in range(32) for x in range(32) for value in ((255,255,255,255) if 4<=x<12 and 4<=y<28 else (0,0,0,255) if 20<=x<28 and 4<=y<28 else (0,0,0,0)))
raw=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',32,32,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+pixels[y*128:(y+1)*128] for y in range(32))))+chunk(b'IEND',b'')
uri='data:image/png;base64,'+base64.b64encode(raw).decode();pixel_hash=hashlib.sha256(pixels).hexdigest()
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors=[];external=[];mutations=[];requests=[];layouts=[];contrasts=[];downloads=0

def guard(route):
    if route.request.url==ADS:route.fulfill(content_type='application/javascript',body='/* Preview QA: no live ads. */')
    elif route.request.url.startswith((base+'/', 'blob:', 'data:')):route.continue_()
    else:external.append(route.request.url);route.abort()

def hash_image(page):
    return page.locator('#image-output').evaluate('''async img=>{await img.decode();const canvas=document.createElement('canvas');canvas.width=img.naturalWidth;canvas.height=img.naturalHeight;const ctx=canvas.getContext('2d');ctx.drawImage(img,0,0);return [...new Uint8Array(await crypto.subtle.digest('SHA-256',ctx.getImageData(0,0,32,32).data))].map(n=>n.toString(16).padStart(2,'0')).join('');}''')

def load(page,slug):
    if slug=='image-to-base64':page.locator('#image-file').set_input_files({'name':'transparent-bars.png','mimeType':'image/png','buffer':raw})
    else:page.locator('#image-input').fill(uri);page.locator('#image-convert').click()
    expect(page.locator('#image-output')).to_be_visible();expect(page.locator('#image-preview-options')).to_be_visible();assert hash_image(page)==pixel_hash

try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1440,'height':1000},reduced_motion='reduce',permissions=['clipboard-read','clipboard-write'])
        ctx.route('**/*',guard);ctx.on('page',lambda pg:pg.on('pageerror',lambda e:errors.append(str(e))));ctx.on('request',lambda r:(requests.append(r.url),mutations.append(r.url) if r.method not in ['GET','HEAD'] else None))
        page=ctx.new_page();page.set_default_timeout(15000)
        for slug in ['base64-to-image','image-to-base64']:
            page.goto(base+'/'+slug+'/');expect(page.locator('[data-site-theme="dark"]')).to_be_enabled();page.locator('[data-site-theme="dark"]').click()
            expect(page.locator('#image-preview-options')).to_be_hidden();expect(page.locator('#image-preview')).to_have_css('background-color','rgb(21, 34, 56)')
            if slug=='base64-to-image':page.locator('.workbench').screenshot(path=str(OUT/'empty-preview-night.png'))
            load(page,slug);url=page.url;blob=page.locator('#image-download').get_attribute('href');meta=page.locator('#image-meta').inner_text();output=page.locator('#image-text').input_value();source=page.locator('#image-input').input_value()
            page.wait_for_load_state('networkidle');before=len(requests)
            for choice,background in [('white','rgb(255, 255, 255)'),('dark','rgb(28, 28, 28)'),('checker','rgb(255, 255, 255)')]:
                button=page.locator(f'[data-image-background-choice="{choice}"]');button.click();expect(button).to_have_attribute('aria-pressed','true');expect(page.locator('.image-preview-controls [aria-pressed=true]')).to_have_count(1)
                expect(page.locator('#image-preview')).to_have_attribute('data-image-background',choice);expect(page.locator('#image-preview')).to_have_css('background-color',background)
                assert (page.locator('#image-preview').evaluate('el=>getComputedStyle(el).backgroundImage')!='none')==(choice=='checker')
                assert hash_image(page)==pixel_hash and page.locator('#image-download').get_attribute('href')==blob and page.locator('#image-meta').inner_text()==meta
                expect(page.locator('#image-text')).to_have_value(output);expect(page.locator('#image-input')).to_have_value(source)
            assert len(requests)==before and page.url==url
            page.locator('[data-image-background-choice="white"]').focus();page.keyboard.press('Enter');expect(page.locator('#image-preview')).to_have_attribute('data-image-background','white')
            page.locator('[data-site-theme="light"]').click();expect(page.locator('#image-preview')).to_have_css('background-color','rgb(255, 255, 255)')
            page.locator('[data-site-theme="dark"]').click();expect(page.locator('#image-preview')).to_have_attribute('data-image-background','white')
            page.locator('[data-image-background-choice="dark"]').focus();page.keyboard.press('Space');expect(page.locator('#image-preview')).to_have_css('background-color','rgb(28, 28, 28)')
            with page.expect_download() as pending:page.locator('#image-download').click()
            assert Path(pending.value.path()).read_bytes()==raw;downloads+=1
            if slug=='image-to-base64':
                for fmt,value in [('uri',uri),('raw',base64.b64encode(raw).decode()),('html',f'<img src="{uri}" alt="">'),('css',f'background-image: url("{uri}");')]:
                    page.locator('#image-format').select_option(fmt);expect(page.locator('#image-text')).to_have_value(value);page.locator('[data-image-background-choice="white"]').click();expect(page.locator('#image-text')).to_have_value(value)
                    with page.expect_download() as pending:page.locator('#image-text-download').click()
                    assert Path(pending.value.path()).read_text()==value;downloads+=1
                # A replacement image retains the local preview preference until Clear all.
                load(page,slug);expect(page.locator('#image-preview')).to_have_attribute('data-image-background','white')
            page.locator('.share-trigger').click();expect(page.locator('#share-url')).to_have_value('https://parsecove.com/'+slug+'/');page.locator('#share-close').click();assert hash_image(page)==pixel_hash
            page.locator('#image-clear').click();expect(page.locator('#image-preview-options')).to_be_hidden();expect(page.locator('#image-preview')).to_have_attribute('data-image-background','checker');expect(page.locator('#image-download')).to_be_hidden()
            load(page,slug);expect(page.locator('#image-preview')).to_have_attribute('data-image-background','checker')
            page.reload();expect(page.locator('#image-preview-options')).to_be_hidden();expect(page.locator('#image-preview')).to_have_attribute('data-image-background','checker')
        # Declared-type warnings and failed/stale decoding keep their original behavior.
        page.goto(base+'/base64-to-image/');page.locator('#image-input').fill(uri.replace('image/png','image/jpeg'));page.locator('#image-convert').click();expect(page.locator('#image-warning')).to_be_visible();expect(page.locator('#image-preview-options')).to_be_visible()
        page.locator('[data-image-background-choice="dark"]').click();expect(page.locator('#image-warning')).to_contain_text('detected image/png')
        page.locator('#image-input').fill('not an image');expect(page.locator('#image-preview-options')).to_be_hidden();page.locator('#image-convert').click();expect(page.locator('#image-error')).to_be_visible();expect(page.locator('#image-download')).to_be_hidden()
        page.evaluate('''()=>{const native=HTMLImageElement.prototype.decode;HTMLImageElement.prototype.decode=async function(){await new Promise(resolve=>window.releasePreviewDecode=resolve);await native.call(this);window.previewDecodeDone=true;};}''')
        page.locator('#image-input').fill(uri);page.locator('#image-convert').click();page.wait_for_function('typeof window.releasePreviewDecode==="function"');page.locator('#image-input').fill('new invalid source');page.evaluate('window.releasePreviewDecode()');page.wait_for_function('window.previewDecodeDone');page.evaluate('()=>new Promise(requestAnimationFrame)');expect(page.locator('#image-preview-options')).to_be_hidden();expect(page.locator('#image-output')).to_be_hidden()
        assert set(page.evaluate('Object.keys(localStorage)'))<={'parsecove.theme.v1'}
        scan=(ROOT/'tests/theme_contrast.js').read_text()
        for width in [320,390,768,1440]:
            for theme in ['light','dark']:
                for slug in ['base64-to-image','image-to-base64']:
                    page.set_viewport_size({'width':width,'height':1000});page.goto(base+'/'+slug+'/');page.locator(f'[data-site-theme="{theme}"]').click();load(page,slug)
                    for choice in ['checker','white','dark']:
                        page.locator(f'[data-image-background-choice="{choice}"]').click();assert hash_image(page)==pixel_hash
                        assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,theme,slug,choice)
                        assert page.locator('.image-preview-controls').evaluate('el=>el.scrollWidth<=el.clientWidth')
                        contrast=page.evaluate(scan);assert not contrast['failures'],(width,theme,slug,choice,contrast['failures']);contrasts.append(contrast['checks']);layouts.append([width,theme,slug,choice])
                        if width in [390,1440] and slug=='base64-to-image' and choice=='dark':page.locator('.workbench').screenshot(path=str(OUT/f'preview-{theme}-{width}.png'))
        ctx.close();nojs=browser.new_context(java_script_enabled=False,color_scheme='dark');nojs.route('**/*',guard);static=nojs.new_page();static.goto(base+'/base64-to-image/');expect(static.locator('#image-preview-options')).to_be_hidden();expect(static.locator('#image-preview')).to_have_css('background-color','rgb(21, 34, 56)');nojs.close();browser.close()
finally:server.shutdown();server.server_close()
assert not errors and not external and not mutations,(errors,external,mutations)
r={'independent_preview_backgrounds_on_both_routes':True,'exact_pixels_bytes_and_exports_retained':True,'exact_downloads':downloads,'no_reload_or_input_in_url':True,'theme_independence_keyboard_and_clear':True,'warning_error_and_stale_decode_guards':True,'no_new_input_storage':True,'responsive_theme_canvas_layouts':len(layouts),'contrast_checks':sum(contrasts),'page_errors':errors,'external_requests':external,'input_uploads':mutations}
(OUT/'preview-browser.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
