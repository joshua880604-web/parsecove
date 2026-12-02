"""Public appearance tokens in real cross-origin frames, with no input transfer."""
from pathlib import Path
from urllib.parse import urlsplit
import json,re
from playwright.sync_api import sync_playwright,expect
from serve_embed import SITE,PUBLISHER,SLUGS,ADS,guard_context

OUT=Path('/workspace/work/parsecove-embed-theme-qa');OUT.mkdir(exist_ok=True)
LIGHT='rgb(247, 249, 252)';DARK='rgb(16, 26, 43)'
errors=[];external=[];uploads=[];requests=[];csp=[];palettes=[];layouts=[];copies=0;cross_origin=0
def luminance(color):
    channels=[int(v)/255 for v in re.findall(r'\d+',color)[:3]]
    linear=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in channels]
    return sum(v*w for v,w in zip(linear,[.2126,.7152,.0722]))
def contrast(a,b):
    x,y=sorted([luminance(a),luminance(b)]);return (y+.05)/(x+.05)

with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    for system in ['light','dark']:
        ctx=browser.new_context(color_scheme=system,viewport={'width':1200,'height':1000},permissions=['clipboard-read','clipboard-write'])
        guard_context(ctx)
        page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda m:csp.append(m.text) if m.type=='error' and 'Content Security Policy' in m.text else None)
        def requested(r):
            requests.append((r.method,r.url))
            if r.url!=ADS and not r.url.startswith((SITE,PUBLISHER,'blob:','data:','about:')):external.append(r.url)
            if r.method not in ['GET','HEAD']:uploads.append(r.url)
        ctx.on('request',requested)
        for slug in SLUGS:
            page.goto(PUBLISHER+'/'+slug);frame=page.frame_locator('iframe');expect(frame.locator('#embed-input')).to_be_enabled()
            expect(frame.locator('body')).to_have_css('background-color',LIGHT) # old embeds without a token stay light
            frame.locator('#embed-input').fill('#abcdef' if slug=='hex-to-rgba' else '31.25' if slug=='css-clamp-generator' else '739123')
            original=frame.locator('#embed-output').input_value();frame.locator('body').evaluate("()=>window.themeInstance='keep-this-document'")
            page.wait_for_load_state('networkidle');before=len(requests)
            for host in ['light','dark']:
                page.evaluate('(s)=>document.documentElement.style.colorScheme=s',host)
                for theme in ['light','dark','auto']:
                    scheme='light dark' if theme=='auto' else theme
                    page.locator('iframe').evaluate('(e,s)=>e.style.colorScheme=s',scheme)
                    page.locator('iframe').evaluate('(e,src)=>e.src=src',SITE+'/embed/'+slug+'/#theme='+theme)
                    expect(frame.locator('html')).to_have_attribute('data-embed-theme',theme)
                    expected=DARK if theme=='dark' or theme=='auto' and system=='dark' else LIGHT
                    expect(frame.locator('body')).to_have_css('background-color',expected)
                    expect(frame.locator('#embed-output')).to_have_value(original)
                    assert frame.locator('body').evaluate('()=>window.themeInstance')=='keep-this-document'
                    assert page.evaluate('receivedMessages.length')==0;cross_origin+=1
            assert len(requests)==before,'Theme changes must not request documents, scripts or conversion APIs'

        # Builder code, live preview and clipboard describe the same public presentation setting.
        for slug in SLUGS:
            page.goto(SITE+'/'+slug+'/?input=PRIVATE_MARKER#PRIVATE_MARKER')
            expect(page.locator('.share-trigger')).to_be_enabled();page.locator('.share-trigger').click();page.locator('#share-tab-embed').click()
            expect(page.locator('#embed-theme')).to_have_value('light');page.locator('#embed-preview').click()
            frame=page.frame_locator('#embed-preview-slot iframe');expect(frame.locator('#embed-input')).to_be_enabled()
            frame.locator('#embed-input').fill('#abcdef' if slug=='hex-to-rgba' else '31.25' if slug=='css-clamp-generator' else '739123')
            original=frame.locator('#embed-output').input_value();frame.locator('body').evaluate("()=>window.themeInstance='builder-document'")
            for theme in ['dark','auto','light']:
                page.locator('#embed-theme').select_option(theme)
                expect(frame.locator('html')).to_have_attribute('data-embed-theme',theme)
                expect(frame.locator('#embed-output')).to_have_value(original)
                assert frame.locator('body').evaluate('()=>window.themeInstance')=='builder-document'
                src=page.locator('#embed-preview-slot iframe').get_attribute('src')
                assert src=='/embed/'+slug+'/#theme='+theme
                code=page.locator('#embed-code').input_value()
                assert 'src="https://parsecove.com'+src+'"' in code and not urlsplit(src).query
                assert all(marker not in code for marker in ['PRIVATE_MARKER','739123','#abcdef'])
                assert page.locator('#embed-theme-note').is_visible()==(theme=='auto')
                page.locator('#embed-copy').click();expect(page.locator('#share-status')).to_have_text('Embed code copied.')
                assert page.evaluate('navigator.clipboard.readText()')==code;copies+=1
                page.locator('#embed-width').select_option('360');page.locator('#embed-height').select_option('800')
                expect(frame.locator('#embed-output')).to_have_value(original)
            page.locator('#embed-theme').select_option('auto')
            for preference in ['dark','light',system]:
                page.emulate_media(color_scheme=preference)
                expect(frame.locator('body')).to_have_css('background-color',DARK if preference=='dark' else LIGHT)
                expect(frame.locator('#embed-output')).to_have_value(original)
            page.locator('#share-tab-cite').click();page.locator('#share-tab-embed').click();expect(page.locator('#embed-theme')).to_have_value('auto')
            page.locator('#share-tab-share').click();assert '#theme=' not in page.locator('#share-url').input_value()
            page.locator('#share-close').click();page.locator('.share-trigger').click();page.locator('#share-tab-embed').click()
            expect(page.locator('#embed-theme')).to_have_value('light');page.locator('#share-close').click()

        # Check real rendered text/button/error colors, including the dark-mode controls.
        for theme in ['light','dark']:
            page.goto(SITE+'/embed/hex-to-rgba/#theme='+theme);expect(page.locator('#embed-input')).to_be_enabled()
            for selector in ['body','.hint','label','.embed-brand','footer','input','textarea','.button','.button.secondary']:
                colors=page.locator(selector).first.evaluate("e=>{const s=getComputedStyle(e);return {text:s.color,background:s.backgroundColor}}")
                background=colors['background'] if colors['background']!='rgba(0, 0, 0, 0)' else page.locator('body').evaluate('e=>getComputedStyle(e).backgroundColor')
                ratio=contrast(colors['text'],background);assert ratio>=4.5,(theme,selector,ratio)
                palettes.append({'theme':theme,'element':selector,'contrast':round(ratio,2)})
            page.locator('#embed-input').fill('invalid');expect(page.locator('#embed-error')).to_be_visible()
            colors=page.locator('#embed-error').evaluate('e=>{const s=getComputedStyle(e);return [s.color,s.backgroundColor]}')
            assert contrast(*colors)>=4.5
        for fragment in ['', '#theme=unknown','#theme=dark&input=PRIVATE_MARKER','#theme=%64ark','#theme=auto&theme=dark']:
            page.goto(SITE+'/embed/px-to-rem/'+fragment);expect(page.locator('html')).to_have_attribute('data-embed-theme','light')
            assert 'PRIVATE_MARKER' not in page.locator('body').inner_text()
        for width in [280,320,390,600,720]:
            page.set_viewport_size({'width':width,'height':900})
            for theme in ['light','dark','auto']:
                page.goto(SITE+'/hex-to-rgba/');page.locator('.share-trigger').click();page.locator('#share-tab-embed').click()
                page.locator('#embed-theme').select_option(theme);page.locator('#embed-preview').click()
                frame=page.frame_locator('#embed-preview-slot iframe');expect(frame.locator('#embed-input')).to_be_enabled()
                assert page.locator('#share-dialog').evaluate('e=>e.scrollWidth<=e.clientWidth')
                assert frame.locator('html').evaluate('e=>e.scrollWidth<=innerWidth')
                if system=='dark' and width in [320,720]:
                    page.locator('.share-dialog-content').evaluate('e=>e.scrollTop=e.scrollHeight')
                    page.screenshot(path=str(OUT/f'builder-{theme}-{width}.png'))
                page.locator('#share-close').click();layouts.append({'system':system,'theme':theme,'width':width})
        ctx.close()
    browser.close()
assert not errors and not external and not uploads and not csp,(errors,external,uploads,csp)
report={'cross_origin_system_and_host_combinations':cross_origin,'theme_code_and_exact_clipboard_checks':copies,'theme_changes_keep_document_inputs_and_outputs':'passed','system_preference_changes_without_reload':'passed','unknown_tokens_and_legacy_default':'passed','main_input_and_location_excluded':'passed','theme_changes_create_requests':0,'parent_messages':0,'rendered_text_contrast_checks':palettes,'error_text_contrast':'passed','responsive_builder_layouts':len(layouts),'page_errors':errors,'CSP_errors':csp,'external_requests':external,'input_upload_requests':uploads}
(OUT/'theme-browser-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='rendered_text_contrast_checks'},indent=2))
