"""Local two-origin fixture; applies the generated Cloudflare embed headers."""
from functools import partial
from fnmatch import fnmatchcase
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread, Event

ROOT=Path(__file__).resolve().parents[1]
SITE='http://127.0.0.1:3028'
PUBLISHER='http://127.0.0.1:3029'
SLUGS=['px-to-rem','rem-to-px','hex-to-rgba','css-clamp-generator','unix-timestamp-converter','hex-to-rgb','url-encode-decode','base64']
DEFAULT_INPUTS={'px-to-rem':'24','rem-to-px':'1.5','hex-to-rgba':'#244cda','css-clamp-generator':'16','unix-timestamp-converter':'1700000000','hex-to-rgb':'#244cda','url-encode-decode':'tea & cake + coffee','base64':'Hello, world!'}
MAIN_INPUTS={'px-to-rem':'#px-input','rem-to-px':'#px-input','hex-to-rgba':'#rgba-input','css-clamp-generator':'#clamp-start','unix-timestamp-converter':'#timestamp-input','hex-to-rgb':'#color-input','url-encode-decode':'#enc-input','base64':'#b64-input'}
PRIVATE_VALUES={s:'#abcdef' if s in ['hex-to-rgb','hex-to-rgba'] else '739.123' if s=='css-clamp-generator' else '739123' for s in SLUGS}
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'

def guard_context(context):
    def guard(route):
        if route.request.url==ADS:
            route.fulfill(status=200,content_type='application/javascript',body='/* Mock advertising during embed QA. */')
        elif route.request.url.startswith((SITE+'/',PUBLISHER+'/','data:','blob:','about:')):route.continue_()
        else:route.abort()
    context.route('**/*',guard)

class Site(SimpleHTTPRequestHandler):
    def end_headers(self):
        active=False
        for line in (ROOT/'dist/_headers').read_text().splitlines():
            if not line.strip():continue
            if not line[0].isspace():active=fnmatchcase(self.path.split('?')[0],line.strip())
            elif active:
                key,value=line.strip().split(':',1);self.send_header(key,value.strip())
        super().end_headers()
    def log_message(self,*args):pass

class Publisher(SimpleHTTPRequestHandler):
    def do_GET(self):
        slug=self.path.strip('/').split('?')[0]
        if slug not in SLUGS:self.send_error(404);return
        html=f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Publisher fixture</title><style>body{{margin:0;padding:16px;font:16px system-ui}}iframe{{max-width:100%;border:0}}a{{display:block;margin:10px 0}}</style><h1>Publisher page</h1><iframe src="{SITE}/embed/{slug}/" title="ParseCove calculator" width="100%" height="680" loading="lazy" referrerpolicy="no-referrer" allow="clipboard-write" sandbox="allow-scripts allow-same-origin" style="width:100%;max-width:720px;border:0;"></iframe><p><a href="https://parsecove.com/{slug}/" target="_blank" rel="nofollow noopener">ParseCove source</a></p><script>window.receivedMessages=[];addEventListener('message',e=>receivedMessages.push(e.data));</script></html>'''.encode()
        self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(html)));self.end_headers();self.wfile.write(html)
    def log_message(self,*args):pass

def start_servers():
    servers=[ThreadingHTTPServer(('127.0.0.1',3028),partial(Site,directory=str(ROOT/'dist'))),ThreadingHTTPServer(('127.0.0.1',3029),Publisher)]
    for server in servers:Thread(target=server.serve_forever,daemon=True).start()
    return servers

if __name__=='__main__':
    servers=start_servers();print('Embed QA site on 3028; independent publisher on 3029',flush=True)
    try:Event().wait()
    except KeyboardInterrupt:pass
    finally:
        for server in servers:server.shutdown();server.server_close()
