"""Exercise URL parsing in Chromium, including exact exports and URL query diagnostics."""
from pathlib import Path
from urllib.parse import quote
from playwright.sync_api import sync_playwright, expect
import json, os

BASE=os.environ.get('PARSECOVE_TEST_URL','http://127.0.0.1:3019').rstrip('/')
OUT=Path('/workspace/work/parsecove-url-parser-qa');OUT.mkdir(exist_ok=True)
errors=[];external=[];uploads=[];requests=[];copies=0;downloads=0;layouts=[]
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 context=browser.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'],accept_downloads=True)
 page=context.new_page();page.emulate_media(reduced_motion='reduce')
 page.on('pageerror',lambda e:errors.append(str(e)))
 def requested(r):
  requests.append(r.url)
  if not r.url.startswith((BASE,'blob:','data:','about:')):external.append(r.url)
  if r.method not in ['GET','HEAD']:uploads.append(r.url)
 page.on('request',requested)
 def go():
  assert page.goto(BASE+'/url-parser/').status==200
  expect(page.locator('#url-parser-run')).to_be_enabled();expect(page.locator('#url-parser-result')).to_be_visible()
 def parse(value,base=''):
  page.locator('#url-parser-input').fill(value);page.locator('#url-parser-base').fill(base);page.locator('#url-parser-run').click()
 def result():return json.loads(page.locator('#url-parser-output').input_value())
 def stale():
  expect(page.locator('#url-parser-result')).to_be_hidden();expect(page.locator('#url-parser-output')).to_have_value('')
  expect(page.locator('#url-parser-normalized')).to_have_value('');expect(page.locator('#url-parser-rows tr')).to_have_count(0)
  expect(page.locator('#url-parser-download')).to_be_disabled()
  assert page.locator('#url-parser-result [data-copy]:enabled').count()==0
 def copied(identifier):
  global copies
  value=page.locator('#'+identifier).input_value();page.locator('[data-copy="'+identifier+'"]').click()
  assert page.evaluate('navigator.clipboard.readText()')==value;copies+=1
 def downloaded(filename):
  global downloads
  output=page.locator('#url-parser-output').input_value()
  with page.expect_download() as pending:page.locator('#url-parser-download').click()
  d=pending.value;assert d.suggested_filename==filename
  assert Path(d.path()).read_bytes()==output.encode('utf-8');downloads+=1

 go();sample=page.locator('#url-parser-input').input_value()
 expect(page.locator('#url-parser-rows tr')).to_have_count(6)
 expect(page.locator('#url-part-host')).to_have_value('example.com:8443');expect(page.locator('#url-part-pathname')).to_have_value('/a%20b')
 pairs=result();assert pairs[0]['name']==pairs[1]['name']=='tag';assert pairs[2]['hasEquals'] and not pairs[3]['hasEquals']
 assert pairs[4]['value']=='a b' and pairs[5]['value']=='a+b'
 copied('url-parser-normalized');copied('url-part-hostname');copied('url-parser-output');downloaded('parsecove-query-pairs.json')
 page.locator('#url-parser-export-scope').select_option('details');details=result()
 assert details['input']==sample and details['query']['duplicateNames']==[{'name':'tag','count':2}]
 copied('url-parser-output');downloaded('parsecove-url-details.json')
 page.locator('#url-parser-query-mode').select_option('literal');stale();page.locator('#url-parser-run').click()
 assert result()['query']['pairs'][4]['value']=='a+b'
 page.locator('#url-parser-export-scope').select_option('pairs')

 parse('../report');expect(page.locator('#url-parser-error')).to_contain_text('explicit');stale()
 page.locator('[data-url-parser-example="relative"]').click()
 expect(page.locator('#url-parser-normalized')).to_have_value('https://example.com/app/report?tag=one&tag=two#part')
 expect(page.locator('#url-parser-resolution')).to_contain_text('explicit base')
 parse('#part','https://example.com/a?from=base');assert result()[0]['value']=='base'
 parse('https://example.com/','invalid unused base');expect(page.locator('#url-parser-resolution')).to_contain_text('not used')
 page.locator('[data-url-parser-example="unicode"]').click()
 expect(page.locator('#url-part-hostname')).to_have_value('xn--bcher-kva.example');expect(page.locator('#url-part-port')).to_have_value('')
 assert result()[0]['value']=='café';expect(page.locator('[data-copy="url-part-port"]')).to_be_disabled()
 page.locator('[data-url-parser-example="malformed"]').click()
 expect(page.locator('#url-parser-rows tr')).to_have_count(4);expect(page.locator('#url-parser-query-issues')).to_contain_text('3 query field(s)')
 assert result()[1]['value'] is None and result()[1]['encodedValue']=='%FF' and result()[3]['name'] is None
 copied('url-parser-output');downloaded('parsecove-query-pairs.json')

 for bad in ['javascript:alert(1)','https://bad host/',' https://example.com/','https://example.com:99999/']:
  page.locator('[data-url-parser-example="basic"]').click();page.locator('#url-parser-input').fill(bad);stale()
  page.locator('#url-parser-run').click();expect(page.locator('#url-parser-error')).to_be_visible();stale()
 page.locator('[data-url-parser-example="basic"]').click();page.locator('#url-parser-base').fill('https://other.example/');stale()
 page.locator('#url-parser-clear').click();expect(page.locator('#url-parser-input')).to_have_value('');expect(page.locator('#url-parser-base')).to_have_value('');stale()

 parse('https://example.com/?&&=empty&flag&empty=&x=a%26b%3Dc&')
 assert len(result())==4 and result()[0]['name']=='' and result()[3]['value']=='a&b=c'
 expect(page.locator('#url-parser-query-note')).to_contain_text('3 empty & segment(s)')
 parse('https://example.com/?');expect(page.locator('#url-parser-query-note')).to_contain_text('empty query marker');assert result()==[]
 parse('https://user:p%40ss@[2001:db8::1]:8080/')
 expect(page.locator('#url-parser-userinfo')).to_be_visible();expect(page.locator('#url-part-hostname')).to_have_value('[2001:db8::1]')

 boundary='https://example.com/?'+'&'.join('tag='+str(i) for i in range(500))
 parse(boundary);expect(page.locator('#url-parser-rows tr')).to_have_count(500);assert result()[-1]['value']=='499'
 parse(boundary+'&tag=500');expect(page.locator('#url-parser-error')).to_contain_text('500');stale()
 parse('https://example.com/?'+'x'*250001);expect(page.locator('#url-parser-error')).to_contain_text('250,000');stale()
 markup='<img src="https://no-fetch.example/beacon" onerror="window.urlParserInjected=1"><script>window.urlParserInjected=1</script>'
 long_value=markup+'😀'*250
 parse('https://no-fetch.example/?__proto__='+quote(long_value)+'&__proto__=second')
 expect(page.locator('#url-parser-preview-note')).to_be_visible();assert result()[0]['value']==long_value
 assert page.locator('#url-parser-result img, #url-parser-result script').count()==0
 assert page.evaluate('window.urlParserInjected') is None
 copied('url-parser-output');downloaded('parsecove-query-pairs.json')
 assert page.url==BASE+'/url-parser/'
 assert page.evaluate('Object.keys(localStorage).length+Object.keys(sessionStorage).length')==0
 assert not any('/vendor/' in u for u in requests),'URL inspection should load no extra conversion parser'

 for width in [320,390,768,1024,1440]:
  page.set_viewport_size({'width':width,'height':900})
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
  overflow=page.locator('.url-parser-table').evaluate('(e)=>({scroll:e.scrollWidth,client:e.clientWidth,height:e.clientHeight})')
  assert overflow['height']<=560 and overflow['client']<=width
  page.locator('#url-parser-run').scroll_into_view_if_needed();assert page.locator('#url-parser-run').bounding_box()['width']>=44
  if width in [390,1440]:
   page.evaluate('scrollTo(0,0)');page.screenshot(path=str(OUT/f'url-parser-{width}.png'),animations='disabled')
   page.locator('#url-parser-query-heading').scroll_into_view_if_needed();page.screenshot(path=str(OUT/f'query-pairs-{width}.png'),animations='disabled')
  layouts.append(width)
 page.set_viewport_size({'width':1440,'height':1000})
 for route,selector in [('/', '.tool-card'),('/url-encode-decode/','.related'),('/guides/url-encoding-query-parameters/','.guide-next'),('/encoding-tools/','.hub-tool-grid')]:
  page.goto(BASE+route);link=page.locator(selector+' a[href="/url-parser/"]') if selector!='.tool-card' else page.locator('.tool-card[href="/url-parser/"]')
  expect(link).to_be_visible();link.click();expect(page.locator('#url-parser-run')).to_be_enabled()
  expect(page.locator('.crumb-collection')).to_have_attribute('href','/encoding-tools/')
 page.locator('.search-trigger').click();page.locator('#global-search').fill('URL parser')
 page.locator('#search-list a[href="/url-parser/"]').click();expect(page.locator('#url-parser-run')).to_be_enabled()
 page.locator('.related a[href="/guides/url-encoding-query-parameters/"]').click();expect(page.locator('#workflow-case')).to_be_enabled()
 page.set_viewport_size({'width':390,'height':844});page.locator('.mobile-menu').click()
 page.locator('nav[aria-label="Tools"] a[href="/url-parser/"]').click();expect(page.locator('#url-parser-run')).to_be_enabled()
 expect(page.locator('.mobile-menu')).to_have_attribute('aria-expanded','false')
 static_context=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':844});static=static_context.new_page()
 static.goto(BASE+'/url-parser/');expect(static.locator('h1')).to_be_visible();expect(static.locator('#url-parser-run')).to_be_disabled()
 expect(static.locator('#url-parser-example')).to_contain_text('flag');expect(static.locator('#url-parser-example')).to_contain_text('six query pairs')
 expect(static.locator('a[href="/guides/url-encoding-query-parameters/"]').first).to_be_visible()
 assert static.evaluate('document.documentElement.scrollWidth<=innerWidth')
 static_context.close();context.close();browser.close()
assert not errors and not external and not uploads,(errors,external,uploads)
report={'default_ordered_pairs':6,'query_boundary_pairs':500,'strict_decoding_diagnostics':'passed','exact_clipboard_checks':copies,'byte_exact_downloads':downloads,'stale_output_and_invalid_input':'passed','inert_markup_and_no_storage':'passed','navigation_and_guide_handoffs':'passed','no_JS_content':'passed','responsive_widths':layouts,'page_errors':errors,'external_requests':external,'upload_requests':uploads}
(OUT/'browser-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
