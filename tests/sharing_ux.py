"""Citations, reviewed share drafts, compact embeds and scroll-safe modal controls."""
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import html,json,re
from playwright.sync_api import sync_playwright,expect
from serve_embed import SITE

ROOT=Path(__file__).resolve().parents[1];OUT=Path('/workspace/work/parsecove-share-ux-qa');OUT.mkdir(exist_ok=True)
pages=[]
for file in (ROOT/'dist').rglob('*.html'):
    match=re.search(r'id="share-page-data">([\s\S]*?)</script>',file.read_text())
    if match:pages.append(json.loads(match[1]))
errors=[];external=[];uploads=[];copies=0;drafts=0;layouts=[]
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
    ctx=browser.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'])
    page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
    def requested(r):
        if not r.url.startswith((SITE,'blob:','data:','about:')):external.append(r.url)
        if r.method not in ['GET','HEAD']:uploads.append(r.url)
    ctx.on('request',requested)
    for info in pages:
        page.goto(SITE+urlsplit(info['url']).path+'?input=PRIVATE_MARKER#PRIVATE_MARKER')
        expect(page.locator('.share-trigger')).to_be_enabled();page.locator('.share-trigger').click()
        expect(page.locator('#share-copy-link')).to_be_focused()
        expect(page.locator('#share-tab-cite')).to_be_visible()
        assert page.locator('#share-tab-embed').count()==bool(info['embed'])
        page.locator('#share-tab-cite').click();expect(page.locator('#share-panel')).not_to_be_visible()
        assert page.locator('#share-dialog').get_attribute('aria-describedby')=='cite-intro'
        for format in ['markdown','html','text']:
            page.locator('#share-cite-format').select_option(format)
            value=page.locator('#share-markdown').input_value();assert 'PRIVATE_MARKER' not in value
            assert info['url'] in value and '?example=' not in value
            if format=='html':assert value==f'<a href="{info["url"]}">{html.escape(info["title"],quote=False).replace(chr(34),"&quot;")} — ParseCove</a>'
            if format=='text':assert value==f'ParseCove. {info["title"]}. {info["url"]}'
            page.locator('#share-copy-markdown').click();expect(page.locator('#share-copy-markdown')).to_have_text('Copied')
            assert page.evaluate('navigator.clipboard.readText()')==value;copies+=1
            expect(page.locator('#share-status')).to_contain_text('copied.')
        page.locator('#share-tab-share').click()
        if info['examples']:page.locator('#share-example').select_option(info['examples'][0]['value'])
        selected=page.locator('#share-url').input_value()
        links={name:page.locator('[data-share-destination="'+name+'"]').get_attribute('href') for name in ['x','linkedin','email']}
        assert parse_qs(urlsplit(links['x']).query)['url']==[selected]
        assert parse_qs(urlsplit(links['linkedin']).query)['url']==[selected]
        assert selected in parse_qs(urlsplit(links['email']).query)['body'][0]
        assert 'PRIVATE_MARKER' not in json.dumps(links)
        # Prevent navigation before any provider/mail app can open. No real messages are sent.
        page.evaluate("window.draftLinks=[];document.querySelectorAll('[data-share-destination]').forEach(a=>a.addEventListener('click',e=>{e.preventDefault();draftLinks.push(a.href)}))")
        for destination in ['x','linkedin','email']:
            anchor=page.locator('[data-share-destination="'+destination+'"]');anchor.click();drafts+=1
            if destination!='email':assert anchor.get_attribute('rel')=='noopener noreferrer' and anchor.get_attribute('referrerpolicy')=='no-referrer'
        assert page.evaluate('draftLinks')==list(links.values())
        # Cite still references the canonical page after selecting a public example in Share.
        page.locator('#share-tab-cite').click();assert '?example=' not in page.locator('#share-markdown').input_value()
        page.locator('#share-tab-share').focus();page.keyboard.press('End');expect(page.locator('#share-tab-export')).to_be_focused()
        page.keyboard.press('ArrowRight');expect(page.locator('#share-tab-share')).to_be_focused()
        page.keyboard.press('ArrowLeft');expect(page.locator('#share-tab-export')).to_be_focused()
        page.keyboard.press('Home');expect(page.locator('#share-tab-share')).to_be_focused()
        page.locator('#share-close').click();expect(page.locator('.share-trigger')).to_be_focused()
    assert len(pages)==38 and copies==114 and drafts==114
    print('Passed all 114 citation copies and 114 intercepted draft actions.',flush=True)

    # Pending copies must not put stale feedback or hidden-field selection in another tab.
    page.goto(SITE+'/hex-to-rgba/');page.locator('.share-trigger').click()
    page.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:()=>new Promise(resolve=>window.finishCopy=resolve)}})")
    page.locator('#share-copy-link').click();page.locator('#share-tab-cite').click();page.locator('#share-cite-format').select_option('html')
    page.evaluate('window.finishCopy()');expect(page.locator('#share-status')).to_be_empty()
    expect(page.locator('#share-copy-markdown')).to_have_text('Copy HTML link')
    page.evaluate("()=>{navigator.clipboard.writeText=async()=>{throw new DOMException('Denied','NotAllowedError')}}")
    page.locator('#share-copy-markdown').click();expect(page.locator('#share-status')).to_contain_text('copy it manually')
    expect(page.locator('#share-markdown')).to_be_focused();assert page.locator('#share-markdown').evaluate('e=>e.selectionStart===0&&e.selectionEnd===e.value.length')
    page.locator('#share-close').click()

    for width in [280,320,390,768,1440]:
        page.set_viewport_size({'width':width,'height':844 if width<768 else 1000})
        for tab in ['share','embed','cite']:
            page.goto(SITE+'/hex-to-rgba/');page.locator('.share-trigger').click();page.locator('#share-tab-'+tab).click()
            if tab=='share':page.locator('.share-preview summary').click()
            if tab=='embed':
                assert page.locator('#embed-preview-slot iframe').count()==0
                assert page.locator('#embed-copy').evaluate("e=>!!(e.compareDocumentPosition(document.querySelector('#embed-preview-slot'))&Node.DOCUMENT_POSITION_FOLLOWING)")
                page.locator('#embed-preview').click();expect(page.locator('#embed-preview')).to_have_attribute('aria-expanded','true')
                expect(page.frame_locator('#embed-preview-slot iframe').locator('#embed-input')).to_be_enabled()
                frame=page.locator('#embed-preview-slot iframe');assert frame.get_attribute('src')=='/embed/hex-to-rgba/#theme=light'
                page.locator('#embed-preview').click();expect(page.locator('#embed-preview')).to_have_attribute('aria-expanded','false')
                expect(page.locator('#embed-preview-slot iframe')).to_have_count(0)
                page.locator('#embed-preview').click();expect(page.frame_locator('#embed-preview-slot iframe').locator('#embed-input')).to_be_enabled()
            assert page.locator('#share-dialog').evaluate('e=>e.scrollWidth<=e.clientWidth'),(width,tab)
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            page.locator('.share-dialog-content').evaluate('e=>e.scrollTop=e.scrollHeight')
            close=page.locator('#share-close').bounding_box();status=page.locator('#share-status').bounding_box()
            assert close['y']>=0 and status['y']+status['height']<=page.viewport_size['height'],(width,tab,close,status)
            if width in [320,1440]:page.screenshot(path=str(OUT/f'{tab}-scrolled-{width}.png'))
            page.locator('#share-close').click();expect(page.locator('#share-dialog')).not_to_be_visible()
            expect(page.locator('.share-trigger')).to_be_focused();layouts.append({'width':width,'tab':tab})
    ctx.close();browser.close()
assert not errors and not external and not uploads,(errors,external,uploads)
report={'shareable_pages':len(pages),'citation_formats':3,'exact_citation_clipboard_checks':copies,'social_and_email_draft_activations':drafts,'real_messages_or_social_requests':0,'canonical_references_and_private_input_exclusion':'passed','copy_feedback_and_stale_async_guard':'passed','HTML_reference_manual_copy_fallback':'passed','tab_keyboard_and_focus':'passed','embed_lazy_preview_toggle_and_code_before_preview':'passed','responsive_layouts':len(layouts),'close_and_feedback_visible_while_scrolling':'passed','page_errors':errors,'external_requests':external,'input_upload_requests':uploads}
(OUT/'ux-browser-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
