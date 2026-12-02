"""Check generated AdSense placement and browser flows without contacting Google."""
from functools import partial
from html.parser import HTMLParser
from http.server import ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlsplit
import json
from playwright.sync_api import sync_playwright, expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-adsense-qa');OUT.mkdir(exist_ok=True)
SCRIPT='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
class Document(HTMLParser):
    def __init__(self):super().__init__();self.head=False;self.ads=[];self.canonical=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='head':self.head=True
        if tag=='link' and a.get('rel')=='canonical':self.canonical=a['href']
        if tag=='script' and 'googlesyndication.com' in a.get('src',''):self.ads.append((self.head,a))
    def handle_endtag(self,tag):
        if tag=='head':self.head=False

routes=[];excluded=[]
for file in (ROOT/'dist').rglob('*.html'):
    d=Document();d.feed(file.read_text())
    if file.name=='404.html' or 'embed' in file.relative_to(ROOT/'dist').parts:
        assert d.ads==[],file;excluded.append(str(file.relative_to(ROOT/'dist')))
    else:
        assert len(d.ads)==1 and d.ads[0][0],file
        attrs=d.ads[0][1];assert attrs['src']==SCRIPT and 'async' in attrs and attrs['crossorigin']=='anonymous',file
        routes.append(urlsplit(d.canonical).path)
assert len(routes)==45 and len(excluded)==9
assert (ROOT/'ads.txt').read_bytes()==(ROOT/'dist/ads.txt').read_bytes()
privacy=(ROOT/'dist/privacy/index.html').read_text()
assert 'Google advertising' in privacy and 'https://policies.google.com/technologies/partner-sites' in privacy
assert 'or include advertising, analytics or session-replay scripts' not in privacy

server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
errors=[];unexpected=[];mocked=[];uploads=[]
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'])
        def route_request(route):
            req=route.request
            if req.url==SCRIPT:
                assert req.method=='GET';mocked.append(req.url)
                route.fulfill(status=200,content_type='application/javascript',headers={'Access-Control-Allow-Origin':'*'},body='window.__adsenseTestLoads=(window.__adsenseTestLoads||0)+1;')
            elif req.url.startswith((base+'/', 'data:','blob:','about:')):route.continue_()
            else:unexpected.append(req.url);route.abort()
        ctx.route('**/*',route_request)
        ctx.on('request',lambda r:uploads.append(r.url) if r.method not in ['GET','HEAD'] else None)
        page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
        for route in routes:
            page.goto(base+route);page.wait_for_function('window.__adsenseTestLoads===1')
            expect(page.locator('head script[src="'+SCRIPT+'"]')).to_have_count(1)
        for route in ['/404.html','/embed/px-to-rem/','/embed/rem-to-px/','/embed/hex-to-rgba/','/embed/css-clamp-generator/','/embed/unix-timestamp-converter/','/embed/hex-to-rgb/','/embed/url-encode-decode/','/embed/base64/']:
            page.goto(base+route);assert page.evaluate('window.__adsenseTestLoads===undefined')
        # Actual tool interactions do not add input text to the configured loader URL.
        marker='PRIVATE_AD_CHECK_618'
        for width in [320,390,1440]:
            page.set_viewport_size({'width':width,'height':1000})
            page.goto(base+'/base64/');expect(page.locator('#b64-output')).to_have_value('Hello, world!')
            page.get_by_role('button',name='Encode',exact=True).click();page.locator('#b64-input').fill(marker);page.locator('#b64-convert').click()
            expect(page.locator('#b64-output')).not_to_be_empty()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            assert marker not in page.locator('head script[src*="adsbygoogle.js"]').get_attribute('src')
        # A blocked loader leaves conversion, sharing and clipboard controls usable.
        ctx.route(SCRIPT,lambda route:route.abort())
        page.goto(base+'/px-to-rem/');expect(page.locator('#px-output')).to_have_value('1.5rem')
        page.locator('#px-base').fill('20');expect(page.locator('#px-output')).to_have_value('1.2rem')
        page.locator('[data-copy="px-output"]').click();assert page.evaluate('navigator.clipboard.readText()')=='1.2rem'
        page.locator('.share-trigger').click();expect(page.locator('#share-url')).to_have_value('https://parsecove.com/px-to-rem/')
        page.locator('#share-close').click();expect(page.locator('#px-output')).to_have_value('1.2rem')
        ctx.close();browser.close()
finally:server.shutdown();server.server_close()
assert not errors and not unexpected and not uploads,(errors,unexpected,uploads)
result={'standard_pages_with_one_async_script':len(routes),'ad_free_documents':excluded,'mocked_loader_requests':len(mocked),'live_Google_requests_sent':0,'blocked_loader_conversion_share_clipboard':'passed','responsive_widths':[320,390,1440],'configured_loader_excludes_tool_inputs':'passed','privacy_disclosure':'updated','unexpected_requests':unexpected,'input_uploads':uploads,'page_errors':errors,'limitation':'The Google script is mocked or blocked. Real ad rendering, approval, Auto ads and account consent settings are not tested.'}
(OUT/'adsense-browser-report.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
