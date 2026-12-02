"""Functional embeds in a separate publisher origin; no real external sharing."""
from pathlib import Path
import json,base64 as b64
from playwright.sync_api import sync_playwright, expect
from serve_embed import SITE, PUBLISHER, SLUGS, ADS, guard_context, DEFAULT_INPUTS, MAIN_INPUTS, PRIVATE_VALUES

OUT=Path('/workspace/work/parsecove-embed-qa');OUT.mkdir(exist_ok=True)
errors=[];external=[];uploads=[];csp=[];requests=[];layouts=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':1200,'height':1000},permissions=['clipboard-read','clipboard-write'])
    guard_context(ctx)
    page=ctx.new_page();page.emulate_media(reduced_motion='reduce')
    ctx.on('page',lambda pg:pg.on('pageerror',lambda e:errors.append(str(e))))
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('console',lambda m:csp.append(m.text) if m.type=='error' and ('Content Security Policy' in m.text or 'Refused to' in m.text) else None)
    def requested(r):
        requests.append((r.method,r.url,r.headers.get('referer','')))
        if r.url!=ADS and not r.url.startswith((SITE,PUBLISHER,'blob:','data:','about:')):external.append(r.url)
        if r.method not in ['GET','HEAD']:uploads.append(r.url)
    ctx.on('request',requested)
    def publisher(slug):
        page.goto(PUBLISHER+'/'+slug);frame=page.frame_locator('iframe')
        expect(frame.locator('#embed-input')).to_be_enabled();return frame
    def value(frame,selector,expected):expect(frame.locator(selector)).to_have_value(expected)
    def copy(frame,target,expected):
        frame.locator('[data-embed-copy="'+target+'"]').click()
        expect(frame.locator('#embed-status')).to_have_text('Copied to clipboard.')
        assert page.evaluate('navigator.clipboard.readText()')==expected

    # The color widget preserves the main tool's byte-aligned RGB alpha policy.
    f=publisher('hex-to-rgb');value(f,'#embed-output','rgb(36, 76, 218)');value(f,'#embed-hex-output','#244CDA')
    f.locator('#embed-input').fill('#0f08');value(f,'#embed-output','rgba(0, 255, 0, 0.533333)')
    f.locator('#embed-color-mode').select_option('rgb');value(f,'#embed-green','255')
    for field,v in [('red','51'),('green','102'),('blue','153'),('rgb-alpha','0.5')]:f.locator('#embed-'+field).fill(v)
    value(f,'#embed-output','rgba(51, 102, 153, 0.501961)');value(f,'#embed-hex-output','#33669980')
    expect(f.locator('#embed-status')).to_contain_text('nearest byte')
    copy(f,'embed-output','rgba(51, 102, 153, 0.501961)');copy(f,'embed-hex-output','#33669980')
    f.locator('#embed-red').fill('256');value(f,'#embed-output','');value(f,'#embed-hex-output','')
    expect(f.locator('#embed-error')).to_be_visible()
    for button in f.locator('[data-embed-copy]').all():expect(button).to_be_disabled()
    f.locator('#embed-red').fill('51');f.locator('#embed-rgb-alpha').fill('1.1');expect(f.locator('#embed-error')).to_be_visible()
    f.locator('#embed-rgb-alpha').fill('');value(f,'#embed-output','rgb(51, 102, 153)')
    f.locator('#embed-color-mode').select_option('hex');value(f,'#embed-input','#336699')
    f.locator('#embed-input').fill('#abc');value(f,'#embed-output','rgb(170, 187, 204)')
    f.locator('#embed-input').fill('#ggg');expect(f.locator('#embed-error')).to_be_visible()
    f.locator('#embed-input').fill('#123456780');value(f,'#embed-input','#123456780');value(f,'#embed-output','');expect(f.locator('#embed-error')).to_be_visible()
    f.locator('#embed-input').fill('');expect(f.locator('#embed-error')).not_to_be_visible()

    # URL schemes stay distinct and decode one known layer without rendering markup.
    f=publisher('url-encode-decode');value(f,'#embed-output','tea%20%26%20cake%20%2B%20coffee')
    f.locator('#embed-input').fill(' ');value(f,'#embed-output','%20')
    f.locator('#embed-input').fill('');value(f,'#embed-output','');expect(f.locator('[data-embed-copy]')).to_be_disabled()
    expect(f.locator('#embed-status')).to_have_text('Valid empty result.')
    f.locator('#embed-input').fill('a+b &');f.locator('#embed-context').select_option('form');value(f,'#embed-output','a%2Bb+%26')
    f.locator('#embed-context').select_option('uri');f.locator('#embed-input').fill('https://example.com/a b?q=茶&x=1')
    value(f,'#embed-output','https://example.com/a%20b?q=%E8%8C%B6&x=1')
    f.locator('#embed-operation').select_option('decode');f.locator('#embed-context').select_option('component')
    value(f,'#embed-input','tea%20%26%20cake%20%2B%20coffee');value(f,'#embed-output','tea & cake + coffee')
    f.locator('#embed-input').fill('%2520');value(f,'#embed-output','%20')
    for invalid in ['%ZZ','%FF']:
        f.locator('#embed-input').fill(invalid);value(f,'#embed-output','');expect(f.locator('#embed-error')).to_be_visible()
    f.locator('#embed-input').fill('a+b%2Bc');f.locator('#embed-context').select_option('form');value(f,'#embed-output','a b+c')
    f.locator('#embed-context').select_option('component');value(f,'#embed-output','a+b+c')
    f.locator('#embed-input').fill('%3Cimg%20src%3Dx%20onerror%3Dalert(1)%3E');value(f,'#embed-output','<img src=x onerror=alert(1)>')
    expect(f.locator('img')).to_have_count(0)
    f.locator('#embed-operation').select_option('encode');value(f,'#embed-input','https://example.com/a b?q=茶&x=1')
    f.locator('#embed-input').fill('x'*64000);assert len(f.locator('#embed-output').input_value())==64000
    f.locator('#embed-input').fill('x'*64001)
    assert len(f.locator('#embed-input').input_value())==64001
    value(f,'#embed-output','');expect(f.locator('#embed-error')).to_contain_text('64,000')

    # Base64 accepts UTF-8, selected alphabets and valid unpadded input, not malformed bytes.
    f=publisher('base64');value(f,'#embed-output','SGVsbG8sIHdvcmxkIQ==')
    f.locator('#embed-input').fill(' \n');value(f,'#embed-output','IAo=')
    f.locator('#embed-input').fill('😀');value(f,'#embed-output','8J+YgA==')
    f.locator('#embed-alphabet').select_option('url');value(f,'#embed-output','8J-YgA==')
    f.locator('#embed-padding').uncheck();value(f,'#embed-output','8J-YgA');copy(f,'embed-output','8J-YgA')
    f.locator('#embed-operation').select_option('decode');value(f,'#embed-input','SGVsbG8sIHdvcmxkIQ==')
    f.locator('#embed-input').fill('8J-YgA');value(f,'#embed-output','😀');copy(f,'embed-output','😀')
    f.locator('#embed-alphabet').select_option('standard');value(f,'#embed-output','');expect(f.locator('#embed-error')).to_be_visible()
    f.locator('#embed-input').fill(' \nSGVsbG8=\t');value(f,'#embed-output','Hello')
    f.locator('#embed-input').fill('Zg');value(f,'#embed-output','f')
    for invalid in ['Zh==','Zg=','/w==']:
        f.locator('#embed-input').fill(invalid);value(f,'#embed-output','');expect(f.locator('#embed-error')).to_be_visible()
        expect(f.locator('[data-embed-copy]')).to_be_disabled()
    hostile='<img src=x onerror=alert(1)>'
    f.locator('#embed-input').fill(b64.b64encode(hostile.encode()).decode());value(f,'#embed-output',hostile);expect(f.locator('img')).to_have_count(0)
    f.locator('#embed-input').fill('');value(f,'#embed-output','');expect(f.locator('#embed-error')).not_to_be_visible()
    f.locator('#embed-operation').select_option('encode');value(f,'#embed-input','😀')
    f.locator('#embed-alphabet').select_option('url');value(f,'#embed-output','8J-YgA')
    page.wait_for_load_state('networkidle');before=len(requests)
    f.locator('#embed-input').fill('x'*64001);assert len(f.locator('#embed-input').input_value())==64001
    value(f,'#embed-output','');expect(f.locator('#embed-error')).to_contain_text('64,000')
    f.locator('#embed-input').fill('Hello, 世界');page.wait_for_timeout(100)
    assert len(requests)==before and page.evaluate('receivedMessages.length')==0

    # Real, separate-origin frame functionality uses the same core as each main tool.
    f=publisher('px-to-rem');value(f,'#embed-output','1.5rem')
    assert page.evaluate('''()=>{try{document.querySelector('iframe').contentWindow.document;return false}catch(e){return e.name==='SecurityError'}}''')
    response=ctx.request.get(SITE+'/embed/px-to-rem/')
    assert response.headers['x-robots-tag']=='noindex, follow'
    assert 'frame-ancestors *' in response.headers['content-security-policy']
    f.locator('#embed-root').fill('20');value(f,'#embed-output','1.2rem')
    f.locator('#embed-input').fill('10, 20\n-5');value(f,'#embed-output','0.5rem\n1rem\n-0.25rem')
    copy(f,'embed-output','0.5rem\n1rem\n-0.25rem')
    f.locator('#embed-root').fill('0');value(f,'#embed-output','');expect(f.locator('#embed-error')).to_be_visible()
    expect(f.locator('[data-embed-copy]')).to_be_disabled()
    f.locator('#embed-root').fill('16');f.locator('#embed-input').fill('24px');value(f,'#embed-output','')
    f.locator('#embed-input').fill(' '.join(['1']*1001));expect(f.locator('#embed-error')).to_contain_text('1,000')
    f.locator('#embed-input').fill('');expect(f.locator('#embed-error')).not_to_be_visible()
    assert page.evaluate('receivedMessages.length')==0

    # Explicit epoch units, timezone offsets, subsecond/negative dates and mode drafts.
    f=publisher('unix-timestamp-converter')
    value(f,'#embed-output','2023-11-14T22:13:20.000Z')
    value(f,'#embed-seconds-output','1700000000');value(f,'#embed-ms-output','1700000000000')
    f.locator('#embed-time-unit').select_option('milliseconds')
    value(f,'#embed-output','1970-01-20T16:13:20.000Z')
    f.locator('#embed-input').fill('1700000000123');value(f,'#embed-output','2023-11-14T22:13:20.123Z')
    copy(f,'embed-output','2023-11-14T22:13:20.123Z')
    copy(f,'embed-seconds-output','1700000000.123');copy(f,'embed-ms-output','1700000000123')
    f.locator('#embed-input').fill('-1');value(f,'#embed-output','1969-12-31T23:59:59.999Z')
    value(f,'#embed-seconds-output','-0.001')
    f.locator('#embed-input').fill('1.5');value(f,'#embed-output','');value(f,'#embed-ms-output','')
    expect(f.locator('#embed-error')).to_be_visible()
    for button in f.locator('[data-embed-copy]').all():expect(button).to_be_disabled()
    f.locator('#embed-time-mode').select_option('date');value(f,'#embed-input','2023-11-14T22:13:20Z')
    expect(f.locator('#embed-time-unit')).to_be_disabled();expect(f.locator('#embed-error')).not_to_be_visible()
    f.locator('#embed-input').fill('2023-11-14T17:13:20.123-05:00')
    value(f,'#embed-output','2023-11-14T22:13:20.123Z');value(f,'#embed-ms-output','1700000000123')
    for invalid in ['2023-02-29T12:00:00Z','2023-11-14T17:13:20','2023-11-14T22:13:20.1234Z']:
        f.locator('#embed-input').fill(invalid);value(f,'#embed-output','');expect(f.locator('#embed-error')).to_be_visible()
    f.locator('#embed-input').fill('2024-02-29T12:00:00Z');value(f,'#embed-output','2024-02-29T12:00:00.000Z')
    f.locator('#embed-time-mode').select_option('timestamp');value(f,'#embed-input','1.5')
    expect(f.locator('#embed-error')).to_be_visible();expect(f.locator('#embed-time-unit')).to_be_enabled()
    f.locator('#embed-input').fill('8640000000000001');value(f,'#embed-output','');expect(f.locator('#embed-error')).to_contain_text('outside')
    f.locator('body').evaluate('()=>Date.now=()=>1700000000456')
    f.locator('#embed-time-now').click();value(f,'#embed-input','1700000000456');value(f,'#embed-output','2023-11-14T22:13:20.456Z')
    f.locator('#embed-time-unit').select_option('seconds');f.locator('#embed-time-now').click();value(f,'#embed-input','1700000000')
    f.locator('#embed-time-mode').select_option('date');value(f,'#embed-input','2024-02-29T12:00:00Z')
    f.locator('#embed-time-now').click();value(f,'#embed-input','2023-11-14T22:13:20.456Z')
    page.wait_for_load_state('networkidle');before=len(requests)
    f.locator('#embed-input').fill('1970-01-01T00:00:00Z');page.wait_for_timeout(100)
    assert len(requests)==before and page.evaluate('receivedMessages.length')==0

    # Complete fluid rule, container context, decreasing/fixed slopes and recovery.
    f=publisher('css-clamp-generator')
    default_css='.fluid-text {\n  font-size: clamp(1rem, calc(0.5rem + 2vw), 2rem);\n}'
    value(f,'#embed-output',default_css);copy(f,'embed-output',default_css)
    expect(f.locator('#embed-reference')).to_contain_text('800px width gives 24px')
    f.locator('#embed-width-unit').select_option('cqw')
    assert 'container-type: inline-size' in f.locator('#embed-output').input_value()
    assert '2cqw' in f.locator('#embed-output').input_value()
    expect(f.locator('#embed-container-note')).to_be_visible()
    f.locator('#embed-input-unit').select_option('rem')
    f.locator('#embed-input').fill('2');f.locator('#embed-clamp-end').fill('1')
    assert 'clamp(1rem, calc(2.5rem - 2cqw), 2rem)' in f.locator('#embed-output').input_value()
    expect(f.locator('#embed-reference')).to_contain_text('400px width gives 32px')
    f.locator('#embed-clamp-end').fill('2')
    assert 'clamp(2rem, 2rem, 2rem)' in f.locator('#embed-output').input_value()
    f.locator('#embed-max-width').fill('400');value(f,'#embed-output','')
    expect(f.locator('#embed-error')).to_contain_text('greater than')
    expect(f.locator('[data-embed-copy]')).to_be_disabled();expect(f.locator('#embed-reference')).to_be_empty()
    f.locator('#embed-max-width').fill('1200');f.locator('#embed-root').fill('0')
    value(f,'#embed-output','');expect(f.locator('#embed-error')).to_be_visible()
    f.locator('#embed-root').fill('20');f.locator('#embed-clamp-end').fill('1')
    f.locator('#embed-output-unit').select_option('px');f.locator('#embed-width-unit').select_option('vw')
    value(f,'#embed-output','.fluid-text {\n  font-size: clamp(20px, calc(50px - 2.5vw), 40px);\n}')
    expect(f.locator('#embed-error')).not_to_be_visible();expect(f.locator('#embed-container-note')).not_to_be_visible()
    page.wait_for_load_state('networkidle');before=len(requests)
    f.locator('#embed-input').fill('1.5');f.locator('#embed-root').fill('16');page.wait_for_timeout(100)
    assert len(requests)==before and page.evaluate('receivedMessages.length')==0
    f=publisher('rem-to-px');value(f,'#embed-output','24px');f.locator('#embed-root').fill('20')
    value(f,'#embed-output','30px');copy(f,'embed-output','30px')
    f.locator('#embed-input').fill('.333333');f.locator('#embed-precision').select_option('2');value(f,'#embed-output','6.67px')
    f=publisher('hex-to-rgba');value(f,'#embed-output','rgba(36, 76, 218, 0.5)');value(f,'#embed-hex-output','#244CDA80')
    copy(f,'embed-output','rgba(36, 76, 218, 0.5)');copy(f,'embed-hex-output','#244CDA80')
    f.locator('#embed-input').fill('#0f08');value(f,'#embed-output','rgba(0, 255, 0, 0.533333)')
    expect(f.locator('#embed-alpha')).to_be_disabled()
    f.locator('#embed-input').fill('#33669980');value(f,'#embed-output','rgba(51, 102, 153, 0.501961)')
    f.locator('#embed-input').fill('invalid');value(f,'#embed-output','');value(f,'#embed-hex-output','')
    expect(f.locator('#embed-alpha')).to_be_enabled();expect(f.locator('#embed-alpha-note')).not_to_contain_text('ignored')
    for button in f.locator('[data-embed-copy]').all():expect(button).to_be_disabled()
    f.locator('#embed-input').fill('#244cda');f.locator('#embed-alpha').fill('2');value(f,'#embed-output','')
    f.locator('#embed-alpha').fill('0.1234');value(f,'#embed-output','rgba(36, 76, 218, 0.1234)')
    page.wait_for_load_state('networkidle');before=len(requests)
    f.locator('#embed-input').fill('#abcdef');f.locator('#embed-alpha').fill('0.7');page.wait_for_timeout(100)
    assert len(requests)==before,'Conversions should cause no network requests'
    assert page.evaluate('receivedMessages.length')==0

    # Size controls, exact generated code, optional source and private-value exclusion.
    combinations=0
    for slug in SLUGS:
        page.set_viewport_size({'width':1440,'height':1100});page.goto(SITE+'/'+slug+'/?input=PRIVATE_MARKER#PRIVATE_MARKER')
        expect(page.locator('.share-trigger')).to_be_enabled()
        main_input=MAIN_INPUTS[slug]
        page.locator(main_input).fill(PRIVATE_VALUES[slug])
        page.locator('.share-trigger').click();page.locator('#share-tab-embed').click()
        expect(page.locator('#share-tab-embed')).to_have_attribute('aria-selected','true')
        expect(page.locator('#share-panel')).not_to_be_visible()
        assert page.locator('#share-dialog').get_attribute('aria-describedby')=='embed-intro'
        code=page.locator('#embed-code').input_value()
        assert all(v not in code for v in ['PRIVATE_MARKER','739123','739.123','#abcdef'])
        page.locator('#embed-preview').click();preview=page.frame_locator('#embed-preview-slot iframe')
        expect(preview.locator('#embed-input')).to_be_enabled()
        value(preview,'#embed-input',DEFAULT_INPUTS[slug])
        for width in ['responsive','360','600']:
            page.locator('#embed-width').select_option(width)
            for height in ['560','680','800']:
                page.locator('#embed-height').select_option(height)
                for credit in [True,False]:
                    page.locator('#embed-credit').set_checked(credit);code=page.locator('#embed-code').input_value()
                    assert ('<a ' in code)==credit and f'height="{height}"' in code
                    page.locator('#embed-copy').click();expect(page.locator('#share-status')).to_have_text('Embed code copied.')
                    assert page.evaluate('navigator.clipboard.readText()')==code
                    frame=page.locator('#embed-preview-slot iframe')
                    assert frame.get_attribute('height')==height and frame.get_attribute('src')=='/embed/'+slug+'/#theme=light'
                    assert frame.get_attribute('width')==('100%' if width=='responsive' else width)
                    combinations+=1
        page.locator('#share-tab-embed').focus();page.keyboard.press('Home');expect(page.locator('#share-tab-share')).to_be_focused()
        expect(page.locator('#embed-preview-slot iframe')).to_have_count(0)
        page.keyboard.press('ArrowRight');expect(page.locator('#share-tab-embed')).to_be_focused()
        page.keyboard.press('ArrowLeft');expect(page.locator('#share-tab-share')).to_be_focused()
        page.keyboard.press('End');expect(page.locator('#share-tab-export')).to_be_focused()
        page.locator('#share-tab-embed').click()
        page.locator('#embed-preview').click();preview=page.frame_locator('#embed-preview-slot iframe')
        preview.locator('#embed-input').press('Escape');expect(page.locator('#share-dialog')).not_to_be_visible()
        expect(page.locator('.share-trigger')).to_be_focused();expect(page.locator('#embed-preview-slot iframe')).to_have_count(0)
        page.locator('.share-trigger').click();page.locator('#share-tab-embed').click()
        value(page,'#embed-width','responsive');value(page,'#embed-height','680');expect(page.locator('#embed-credit')).to_be_checked()
        page.locator('#share-close').click()
        # The publisher callout opens Embed directly and restores its own focus.
        page.locator('[data-open-embed]').click()
        expect(page.locator('#share-tab-embed')).to_be_focused()
        expect(page.locator('#share-tab-embed')).to_have_attribute('aria-selected','true')
        expect(page.locator('#embed-preview-slot iframe')).to_have_count(0)
        page.keyboard.press('Escape');expect(page.locator('[data-open-embed]')).to_be_focused()
    page.goto(SITE+'/json-compare/');page.locator('.share-trigger').click();expect(page.locator('[role="tablist"]')).to_have_count(1)
    expect(page.locator('#share-tab-embed')).to_have_count(0);expect(page.locator('#share-tab-cite')).to_be_visible()

    # Narrow frames and Share/Embed panels remain within the viewport.
    for width in [280,320,390,600,720]:
        page.set_viewport_size({'width':width,'height':1000})
        for slug in SLUGS:
            f=publisher(slug)
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert f.locator('html').evaluate('el=>el.scrollWidth<=innerWidth'),(width,slug)
            if width in [320,720]:page.screenshot(path=str(OUT/f'publisher-{slug}-{width}.png'),full_page=True)
            layouts.append({'width':width,'slug':slug})
        page.goto(SITE+'/hex-to-rgba/');page.locator('.share-trigger').click();page.locator('#share-tab-embed').click()
        page.locator('#embed-preview').click();expect(page.frame_locator('#embed-preview-slot iframe').locator('#embed-input')).to_be_enabled()
        assert page.locator('#share-dialog').evaluate('el=>el.scrollWidth<=el.clientWidth')
        if width in [320,720]:page.screenshot(path=str(OUT/f'embed-dialog-{width}.png'))
        page.locator('#share-close').click()

    # Clipboard denial selects the exact result/code for manual copying.
    denied=browser.new_context(viewport={'width':1000,'height':1000})
    guard_context(denied)
    denied.add_init_script("Object.defineProperty(navigator,'clipboard',{value:{writeText:async()=>{throw new DOMException('Denied','NotAllowedError')}}})")
    d=denied.new_page();d.goto(PUBLISHER+'/px-to-rem');f=d.frame_locator('iframe');expect(f.locator('[data-embed-copy]')).to_be_enabled()
    f.locator('[data-embed-copy]').click();expect(f.locator('#embed-status')).to_contain_text('copy it manually')
    expect(f.locator('#embed-output')).to_be_focused();assert f.locator('#embed-output').evaluate('e=>e.selectionStart===0&&e.selectionEnd===e.value.length')
    f.locator('body').evaluate("()=>{navigator.clipboard.writeText=()=>new Promise(resolve=>window.finishCopy=resolve)}")
    f.locator('[data-embed-copy]').click();f.locator('#embed-input').fill('invalid')
    f.locator('body').evaluate('()=>window.finishCopy()');expect(f.locator('#embed-status')).to_be_empty()
    expect(f.locator('#embed-error')).to_be_visible()
    d.goto(SITE+'/px-to-rem/');d.locator('.share-trigger').click();d.locator('#share-tab-embed').click();d.locator('#embed-copy').click()
    expect(d.locator('#embed-code')).to_be_focused();expect(d.locator('#share-status')).to_contain_text('copy it manually');denied.close()
    nojs=browser.new_context(java_script_enabled=False,viewport={'width':320,'height':900});static=nojs.new_page()
    guard_context(nojs)
    for slug in SLUGS:
        static.goto(SITE+'/embed/'+slug+'/');expect(static.locator('#embed-input')).to_be_disabled()
        assert static.locator('#embed-output').input_value() and static.evaluate('document.documentElement.scrollWidth<=innerWidth')
        expect(static.locator('noscript')).to_be_visible()
    nojs.close();ctx.close();browser.close()

assert not errors and not csp and not uploads and not external,(errors,csp,uploads,external)
assert all(not referer for method,url,referer in requests if '/embed/' in url),'Embed document should receive no publisher referrer'
report={'embedded_calculators':SLUGS,'cross_origin_iframe':'passed; parent DOM access blocked','size_credit_clipboard_combinations':combinations,'conversion_copy_invalid_input_and_limits':'passed','clipboard_denial_manual_copy':'passed','main_inputs_results_queries_and_hashes_excluded':'passed','conversion_requests':0,'parent_messages':0,'responsive_publisher_layouts':len(layouts),'tabs_keyboard_Escape_focus_and_preview_cleanup':'passed','no_JS_defaults':'passed','local_generated_response_headers':'passed; not a live Cloudflare header check','page_errors':errors,'CSP_errors':csp,'external_requests':external,'input_upload_requests':uploads}
(OUT/'browser-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
