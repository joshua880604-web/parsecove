"""HTML entity conformance, URL contexts, UUID randomness boundaries and product UI."""
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
from html.entities import html5
import os,json,re

BASE=os.environ.get('PARSECOVE_TEST_URL','http://127.0.0.1:3016').rstrip('/')
OUT=Path('/workspace/work/parsecove-encoding-qa');OUT.mkdir(exist_ok=True)
ROUTES=['html-encode-decode','url-encode-decode','uuid-generator']
errors=[];external=[];uploads=[];requests=[]
v4=re.compile(r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$',re.I)
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 ctx=browser.new_context(viewport={'width':1440,'height':1050},permissions=['clipboard-read','clipboard-write'],accept_downloads=True)
 ctx.add_init_script('''const original=Crypto.prototype.randomUUID;globalThis.__uuidCalls=0;
  if(original)Crypto.prototype.randomUUID=function(){globalThis.__uuidCalls++;return original.call(this);};''')
 page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('request',lambda r:requests.append(r.url))
 page.on('request',lambda r:external.append(r.url) if not r.url.startswith((BASE,'blob:','data:','about:')) else None)
 page.on('request',lambda r:uploads.append(r.url) if r.method not in ['GET','HEAD'] else None)
 def go(slug):
  assert page.goto(BASE+'/'+slug+'/').status==200
  if slug=='uuid-generator':expect(page.locator('#uuid-status')).to_contain_text('10 UUIDs')
  else:expect(page.locator('#enc-status')).to_contain_text('encoded')
 def operation(mode,value,context=None,style=None):
  page.locator('#enc-modes [data-mode="'+mode+'"]').click()
  if context:page.locator('#enc-context').select_option(context)
  if style:page.locator('#enc-style').select_option(style)
  page.locator('#enc-input').fill(value);page.locator('#enc-run').click()
 def exact_output(value):
  assert page.locator('#enc-copy').text_content()==value
  page.locator('[data-copy="enc-copy"]').click();assert page.evaluate('navigator.clipboard.readText()')==value
  with page.expect_download() as d:page.locator('#enc-download').click()
  target=OUT/d.value.suggested_filename;d.value.save_as(str(target));assert target.read_bytes()==value.encode('utf-8')
 go('html-encode-decode')
 assert page.locator('#enc-copy').text_content()=='&lt;p title=&quot;Hello&quot;&gt;Tom &amp; Ada&lt;/p&gt;'
 # Check the full HTML5 named table against Python's independent standard-library table.
 references=[['&'+name,value] for name,value in html5.items()]
 mismatches=page.evaluate('''async refs=>{const {htmlDecode}=await import('/assets/html-entities-core.js');return refs.filter(([raw,expected])=>htmlDecode(raw)!==expected);}''',references)
 assert not mismatches,mismatches[:10]
 for context,value,expected in [('text','&notit; &copy=1','¬it; ©=1'),('attribute','&notit; &copy=1','&notit; &copy=1'),('terminated','&copy &copy; &#65 &#65;','&copy © &#65 A'),('text','&#0;&#xD800;&#x110000;','���'),('text','&NotEqualTilde;&nbsp;','\u2242\u0338\u00a0')]:
  operation('decode',value,context=context);assert page.locator('#enc-copy').text_content()==expected
 operation('decode','&amp;lt;',context='text');exact_output('&lt;')
 page.locator('#enc-reuse').click();expect(page.locator('#enc-output')).to_have_value('');expect(page.locator('[data-copy="enc-copy"]')).to_be_disabled()
 page.locator('#enc-run').click();exact_output('<')
 operation('decode','&#13;&#10;&#65279;',context='text');exact_output('\r\n\uFEFF')
 operation('encode','Hello, 世界 👋',style='ascii');encoded=page.locator('#enc-copy').text_content();assert encoded.isascii()
 operation('decode',encoded,context='text');exact_output('Hello, 世界 👋')
 # Unsafe markup remains text in both literal and entity-encoded inputs.
 attack='</textarea><img src="https://never-request.example/image" onerror="window.__encodingExecuted=true"><script>window.__encodingExecuted=true</script>'
 operation('decode',attack,context='text');assert page.locator('#enc-copy').text_content()==attack
 operation('encode',attack,style='essential');safe=page.locator('#enc-copy').text_content()
 operation('decode',safe,context='text');assert page.locator('#enc-copy').text_content()==attack
 assert page.evaluate('window.__encodingExecuted') is None
 assert page.locator('.encoding-workbench img,.encoding-workbench script').count()==0
 # Changing inputs/options invalidates old output; an explicitly empty result is valid.
 page.locator('#enc-input').fill('new input');expect(page.locator('#enc-output')).to_have_value('');expect(page.locator('#enc-download')).to_be_disabled()
 operation('encode','',style='essential');expect(page.locator('#enc-status')).to_contain_text('valid empty text')
 with page.expect_download() as d:page.locator('#enc-download').click()
 target=OUT/'empty.txt';d.value.save_as(str(target));assert target.read_bytes()==b''
 page.locator('[data-encoding-example="context"]').click();expect(page.locator('#enc-output')).to_have_value('¬it; ©=1')
 before=len(requests);go('url-encode-decode')
 assert not any('/vendor/' in r for r in requests[before:]),requests[before:]
 cases=[('encode','component','a b+c&d=e','a%20b%2Bc%26d%3De'),('encode','uri','a b+c&d=e','a%20b+c&d=e'),('encode','form',"!'()~*",'%21%27%28%29%7E*'),('decode','component','a+b%2Bc','a+b+c'),('decode','form','a+b%2Bc','a b+c'),('decode','uri','%2f%3F%26','%2f%3F%26'),('decode','component','%2f%3F%26','/?&'),('decode','component','%2520','%20')]
 for mode,context,value,expected in cases:
  operation(mode,value,context=context);assert page.locator('#enc-copy').text_content()==expected
 operation('decode','%0D%0A%00%EF%BB%BF',context='component');exact_output('\r\n\0\uFEFF')
 for context in ['component','uri','form']:
  for bad in ['%','%GG','%FF','%E2%82','%ED%A0%80']:
   operation('decode',bad,context=context);expect(page.locator('#enc-error')).to_be_visible();expect(page.locator('#enc-output')).to_have_value('');expect(page.locator('[data-copy="enc-copy"]')).to_be_disabled();expect(page.locator('#enc-download')).to_be_disabled()
 operation('encode','https://never-request.example/test?secret=private+value',context='uri')
 operation('decode','javascript%3Aalert%281%29',context='component');assert page.locator('#enc-copy').text_content()=='javascript:alert(1)'
 assert not page.locator('.encoding-workbench a').count()
 for slug in ROUTES[:2]:
  go(slug);operation('encode','x'*250001)
  expect(page.locator('#enc-error')).to_contain_text('250,000');expect(page.locator('#enc-output')).to_have_value('')
 before=len(requests);go('uuid-generator');assert not any('/vendor/' in r for r in requests[before:])
 ids=page.locator('#uuid-copy').text_content().splitlines();assert len(ids)==10 and all(v4.fullmatch(x) for x in ids)
 calls=page.evaluate('window.__uuidCalls');assert calls==10
 page.locator('#uuid-uppercase').check();page.locator('#uuid-format').select_option('json')
 assert json.loads(page.locator('#uuid-copy').text_content())==[x.upper() for x in ids]
 assert page.evaluate('window.__uuidCalls')==calls
 page.locator('[data-copy="uuid-first"]').click();assert page.evaluate('navigator.clipboard.readText()')==ids[0].upper()
 page.locator('#uuid-count').fill('1000');expect(page.locator('#uuid-output')).to_have_value('');expect(page.locator('[data-copy="uuid-copy"]')).to_be_disabled()
 page.locator('#uuid-generate').click();expect(page.locator('#uuid-status')).to_contain_text('1,000 UUIDs')
 large=json.loads(page.locator('#uuid-copy').text_content());assert len(large)==len(set(large))==1000 and all(v4.fullmatch(x) for x in large)
 exact=page.locator('#uuid-copy').text_content();page.locator('[data-copy="uuid-copy"]').click();assert page.evaluate('navigator.clipboard.readText()')==exact
 with page.expect_download() as d:page.locator('#uuid-download').click()
 assert d.value.suggested_filename=='parsecove-uuids.json';target=OUT/'uuids.json';d.value.save_as(str(target));assert target.read_bytes()==exact.encode('utf-8')
 for bad in ['','0','1001','1.5','1e3','-1']:
  page.locator('#uuid-count').fill(bad);page.locator('#uuid-generate').click();expect(page.locator('#uuid-error')).to_be_visible();expect(page.locator('#uuid-output')).to_have_value('');expect(page.locator('#uuid-download')).to_be_disabled()
 page.locator('[data-uuid-count="1"]').click();expect(page.locator('#uuid-status')).to_contain_text('1 UUID ·')
 # Capability fallbacks are tested in separate real browser contexts.
 fallback=browser.new_context();fallback.add_init_script("Object.defineProperty(Crypto.prototype,'randomUUID',{value:undefined});")
 f=fallback.new_page();f.goto(BASE+'/uuid-generator/');expect(f.locator('#uuid-status')).to_contain_text('10 UUIDs')
 assert all(v4.fullmatch(x) for x in f.locator('#uuid-copy').text_content().splitlines());fallback.close()
 absent=browser.new_context();absent.add_init_script("Object.defineProperty(Crypto.prototype,'randomUUID',{value:undefined});Object.defineProperty(Crypto.prototype,'getRandomValues',{value:undefined});")
 f=absent.new_page();f.goto(BASE+'/uuid-generator/');expect(f.locator('#uuid-error')).to_contain_text('Web Crypto is unavailable');expect(f.locator('#uuid-output')).to_have_value('');expect(f.locator('[data-copy="uuid-copy"]')).to_be_disabled();absent.close()
 # Visible navigation, static examples and responsive workbenches.
 page.goto(BASE+'/data-format-tools/');expect(page.locator('#collection-task')).to_be_enabled();page.locator('#collection-task').select_option('uuid');page.locator('#collection-choice-link').click();expect(page).to_have_url(BASE+'/uuid-generator/')
 layouts=[]
 for width in [320,390,768,1024,1440]:
  page.set_viewport_size({'width':width,'height':1000})
  for slug in ROUTES:
   go(slug)
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(slug,width)
   assert page.locator('h1').count()==1
   controls=page.locator('.workbench input:visible,.workbench select:visible,.workbench textarea:visible')
   for i in range(controls.count()):
    b=controls.nth(i).bounding_box();assert b['x']>=0 and b['x']+b['width']<=width+.5,(slug,width,b)
   if width in [390,1440]:
    page.evaluate('document.activeElement.blur();document.querySelector(".toast").hidden=true;window.scrollTo(0,0)');page.screenshot(path=str(OUT/f'{slug}-{width}.png'),full_page=True)
   assert page.evaluate('Object.keys(localStorage).length===0 && Object.keys(sessionStorage).length===0')
   assert page.url==BASE+'/'+slug+'/'
   layouts.append([slug,width])
 page.goto(BASE+'/');expect(page.locator('.tools-grid .tool-card')).to_have_count(20)
 for query,slug in [('HTML entity','html-encode-decode'),('URL encode','url-encode-decode'),('UUID','uuid-generator')]:
  page.locator('#tool-filter').fill(query);expect(page.locator('.tools-grid a[href="/'+slug+'/"]')).to_be_visible()
 static_ctx=browser.new_context(java_script_enabled=False);static=static_ctx.new_page()
 for slug in ROUTES:
  static.goto(BASE+'/'+slug+'/');expect(static.locator('link[rel=canonical]')).to_have_attribute('href','https://parsecove.com/'+slug+'/')
  assert static.locator('.learn').count()==1 and static.locator('.task-guide').count()==1
  if slug=='uuid-generator':expect(static.locator('#uuid-generate')).to_be_disabled();expect(static.locator('#uuid-output')).to_have_value('')
  else:expect(static.locator('#enc-input')).to_be_disabled();assert static.locator('#enc-copy').text_content()
 static_ctx.close();assert not errors and not external and not uploads,(errors,external,uploads);browser.close()
report={'HTML5_named_references':len(references),'HTML_contexts_layers_and_numeric_rules':'passed','URL_context_examples':len(cases),'strict_URL_invalid_cases':15,'exact_CRLF_BOM_NUL_clipboard_and_download':'passed','no_markup_execution_or_URL_fetch':'passed','UUID_max_batch':1000,'UUID_v4_bits_native_fallback_and_unavailable_crypto':'passed','UUID_stable_reformatting':'passed','stale_output_and_input_limits':'passed','per_route_vendor_loading':'passed','responsive_layouts':len(layouts),'static_content_and_navigation':'passed','storage_and_location_inputs':'none','page_errors':errors,'external_requests':external,'input_uploads':uploads}
(OUT/'browser-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
