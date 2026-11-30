"""Keep real HTTP caches warm with legacy scripts, then test the new release."""
from http.server import ThreadingHTTPServer
from threading import Thread
from functools import partial
from pathlib import Path
import json,re
from playwright.sync_api import sync_playwright,expect
from serve_embed import Site,ROOT

BASE='http://127.0.0.1:3030';OUT=Path('/workspace/work/parsecove-share-fix-qa');OUT.mkdir(exist_ok=True)
legacy={
    '/assets/app.js':"window.__legacyAppLoaded=true; // old release without Share initialization",
    '/assets/share-entry.js':"window.__legacyShareLoaded=true;",
    '/assets/sharing.js':"export function initSharing(){} // obsolete module",
    '/assets/embed-core.js':"export function embedCode(){throw Error('obsolete embed module');}",
}
hits={path:0 for path in legacy}
class CachedSite(Site):
    def respond(self,body,content_type,cache):
        data=body.encode();self.send_response(200);self.send_header('Content-Type',content_type);self.send_header('Cache-Control',cache);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if self.path in legacy:
            hits[self.path]+=1;self.respond(legacy[self.path],'text/javascript','public, max-age=31536000, immutable');return
        if self.path=='/prime/':
            html=(ROOT/'dist/px-to-rem/index.html').read_text()
            html=re.sub(r'<script type="module" src="[^"]+/share-entry.js"></script>','',html)
            html=re.sub(r'src="[^"]+/app.js"','src="/assets/app.js"',html)
            self.respond(html,'text/html; charset=utf-8','no-store');return
        super().do_GET()

server=ThreadingHTTPServer(('127.0.0.1',3030),partial(CachedSite,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start()
errors=[];pages=0
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        context=browser.new_context(permissions=['clipboard-read','clipboard-write'],viewport={'width':1280,'height':1000})
        page=context.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
        # No route interception: Chromium's actual HTTP cache remains enabled.
        page.goto(BASE+'/prime/');page.wait_for_load_state('networkidle')
        expect(page.locator('.share-trigger')).to_be_disabled();assert page.evaluate('window.__legacyAppLoaded')
        for path,body in legacy.items():assert page.evaluate('(p)=>fetch(p).then(r=>r.text())',path)==body
        primed=dict(hits);assert all(count==1 for count in primed.values()),primed
        for slug in ['px-to-rem','rem-to-px','hex-to-rgba','base64','guides/utf8-bom']:
            page.goto(BASE+'/'+slug+'/');expect(page.locator('.share-trigger')).to_be_enabled()
            assert page.evaluate('window.__legacyAppLoaded') is None
            page.locator('.share-trigger').click();expect(page.locator('#share-dialog')).to_be_visible()
            page.locator('#share-copy-link').click();expect(page.locator('#share-status')).to_have_text('Link copied.')
            assert page.evaluate('navigator.clipboard.readText()')=='https://parsecove.com/'+slug+'/'
            if slug in ['px-to-rem','rem-to-px','hex-to-rgba']:
                page.locator('#share-tab-embed').click();page.locator('#embed-preview').click()
                expect(page.frame_locator('#embed-preview-slot iframe').locator('#embed-input')).to_be_enabled()
                page.locator('#embed-copy').click();expect(page.locator('#share-status')).to_have_text('Embed code copied.')
            page.keyboard.press('Escape');expect(page.locator('.share-trigger')).to_be_focused();pages+=1
        assert hits==primed,'The new release must never request stale unversioned modules'
        # Cache entries still contain old bytes: success cannot depend on clearing cache.
        for path,body in legacy.items():assert page.evaluate('(p)=>fetch(p).then(r=>r.text())',path)==body
        assert hits==primed
        # Sharing still works if the unrelated main app cannot load.
        isolated=browser.new_context(permissions=['clipboard-read','clipboard-write'])
        isolated.route('**/assets/runtime/*/app.js',lambda route:route.abort())
        other=isolated.new_page();other.goto(BASE+'/px-to-rem/')
        expect(other.locator('.share-trigger')).to_be_enabled();other.locator('.share-trigger').click()
        expect(other.locator('#share-dialog')).to_be_visible();other.locator('#share-copy-link').click()
        expect(other.locator('#share-status')).to_have_text('Link copied.')
        # Reinitialization is harmless and cannot add duplicate native-share handlers.
        other.evaluate('''async()=>{const entry=document.querySelector('script[src$="/share-entry.js"]').src;const m=await import(new URL('./sharing.js',entry));m.initSharing();}''')
        other.locator('#share-close').click();other.locator('.share-trigger').click();expect(other.locator('#share-dialog')).to_be_visible()
        isolated.close();context.close();browser.close()
    assert not errors,errors
    report={'legacy_HTTP_cache_reproduction':'disabled Share button reproduced before new release','new_release_with_warm_legacy_cache':f'passed on {pages} tool/guide pages','old_cache_entries_remain_unchanged':True,'share_initialization_without_main_app':'passed','idempotent_initialization':'passed','exact_clipboard_and_embed_preview':'passed','legacy_requests_during_fixed_release':0,'page_errors':errors}
    (OUT/'cache-browser-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
finally:server.shutdown();server.server_close()
