"""Published guide labs, exact copies and actual cross-tool workflows in Chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
import json, os

ROOT=Path(__file__).resolve().parents[1]
BASE=os.environ.get('PARSECOVE_TEST_URL','http://127.0.0.1:3023').rstrip('/')
OUT=Path('/workspace/work/parsecove-advanced-guides-qa');OUT.mkdir(exist_ok=True)
F=json.loads((ROOT/'advanced-guide-fixtures.json').read_text())
C=json.loads((ROOT/'workflow-guide-fixtures.json').read_text())['records']['dedupe']
REGEX='guides/javascript-regex-capture-groups';BYTES='guides/utf8-bytes-characters'
errors=[];external=[];uploads=[];requests=[];copies=0;downloads=0;layouts=[]
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 context=browser.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'],accept_downloads=True)
 page=context.new_page();page.emulate_media(reduced_motion='reduce');page.on('pageerror',lambda e:errors.append(str(e)))
 def requested(r):
  requests.append(r.url)
  if not r.url.startswith((BASE,'blob:','data:','about:')):external.append(r.url)
  if r.method not in ['GET','HEAD']:uploads.append(r.url)
 page.on('request',requested)
 def go(route):
  assert page.goto(BASE+'/'+route+'/').status==200
  if route in [REGEX,BYTES]:expect(page.locator('#advanced-guide-case')).to_be_enabled()
  if route==REGEX:expect(page.locator('#regex-guide-matches')).not_to_have_value('')
 def copied(identifier,value=None):
  global copies
  if value is None:value=page.locator('#'+identifier).input_value()
  page.locator('[data-copy="'+identifier+'"]').click();assert page.evaluate('navigator.clipboard.readText()')==value,identifier
  copies+=1;return value
 def downloaded(selector,expected):
  global downloads
  with page.expect_download() as pending:page.locator(selector).click()
  assert Path(pending.value.path()).read_bytes()==expected;downloads+=1
 go('guides');expect(page.locator('.guide-card')).to_have_count(12)
 for route in [REGEX,BYTES]:
  page.locator('.guide-card[href="/'+route+'/"]').click();expect(page.locator('#advanced-guide-case')).to_be_enabled()
  schema=json.loads(page.locator('script[type="application/ld+json"]').text_content())
  article=next(x for x in schema['@graph'] if x['@type']=='TechArticle')
  assert article['datePublished']==article['dateModified']=='2026-11-30'
  assert article['headline']==page.locator('h1').text_content()
  expect(page.locator('link[rel="canonical"]')).to_have_attribute('href','https://parsecove.com/'+route+'/')
  page.locator('.guide-breadcrumbs a[href="/guides/"]').click()
 before=len(requests);go(REGEX);assert not any('/vendor/' in u for u in requests[before:])
 for c in F['regex']['cases']:
  page.locator('#advanced-guide-case').select_option(c['id'])
  expect(page.locator('#regex-guide-status')).not_to_contain_text('Checking')
  expect(page.locator('#regex-guide-error')).to_be_hidden()
  for key in ['pattern','flags','input','template']:expect(page.locator('#regex-guide-'+key)).to_have_value(c['replacement' if key=='template' else key])
  matches=json.loads(page.locator('#regex-guide-matches').input_value())
  assert [m['start'] for m in matches]==c['expected']['starts'];assert [m['value'] for m in matches]==c['expected']['values']
  expect(page.locator('#regex-guide-output')).to_have_value(c['expected']['replacement'])
  copied('regex-guide-matches');copied('regex-guide-output',c['expected']['replacement'])
  if c['id']=='optional':assert matches[1]['captures'][1] is None and matches[1]['indices']['captures'][1] is None
 page.locator('#advanced-guide-case').select_option('first');page.locator('#advanced-guide-case').select_option('unicode')
 expect(page.locator('#regex-guide-output')).to_have_value('|A|😀|B|');expect(page.locator('#regex-guide-error')).to_be_hidden()
 page.locator('#advanced-guide-case').select_option('global');expect(page.locator('#regex-guide-output')).to_have_value(F['regex']['cases'][0]['expected']['replacement'])
 pattern=copied('regex-guide-pattern');flags=copied('regex-guide-flags');source=copied('regex-guide-input');template=copied('regex-guide-template')
 page.locator('.guide-next a[href="/regex-tester/"]').click();expect(page.locator('#regex-results')).to_be_visible()
 for key,value in [('pattern',pattern),('flags',flags),('input',source),('template',template)]:page.locator('#regex-'+key).fill(value)
 page.locator('#regex-run').click();expect(page.locator('#regex-stop')).to_be_disabled();expect(page.locator('#regex-results')).to_be_visible()
 report=json.loads(page.locator('#regex-report').input_value());assert [m['groups']['id'] for m in report['matches']]==['001','002']
 assert report['replacement']['text']==F['regex']['cases'][0]['expected']['replacement']

 before=len(requests);go(BYTES);assert not any('/vendor/' in u for u in requests[before:])
 for c in F['bytes']['cases']:
  page.locator('#advanced-guide-case').select_option(c['id']);expect(page.locator('#bytes-guide-source')).to_have_value(c['source'])
  expected=c['expected']
  for key in ['hex','binary','base64','base64url']:expect(page.locator('#bytes-guide-'+key)).to_have_value(expected[key])
  expect(page.locator('#bytes-guide-count-bytes')).to_have_text(str(expected['bytes']))
  expect(page.locator('#bytes-guide-status')).to_contain_text('identical')
  copied('bytes-guide-hex',expected['hex']);copied('bytes-guide-binary',expected['binary'])
  if expected['textJSON'] is None:
   expect(page.locator('#bytes-guide-error')).to_contain_text('invalid UTF-8');expect(page.locator('#bytes-guide-decoded')).to_have_value('')
   expect(page.locator('[data-copy="bytes-guide-decoded"]')).to_be_disabled();expect(page.locator('#bytes-guide-count-units')).to_have_text('—')
  else:
   expect(page.locator('#bytes-guide-error')).to_be_hidden()
   assert json.loads(page.locator('#bytes-guide-decoded').input_value())==json.loads(expected['textJSON'])
   expect(page.locator('#bytes-guide-count-units')).to_have_text(str(expected['units']));expect(page.locator('#bytes-guide-count-points')).to_have_text(str(expected['points']))
   copied('bytes-guide-decoded')
  if c['id'] in ['main','alphabet']:copied('bytes-guide-base64',expected['base64']);copied('bytes-guide-base64url',expected['base64url'])
 page.locator('#advanced-guide-case').select_option('main');hex_value=copied('bytes-guide-hex')
 page.locator('.guide-next a[href="/hex-to-text/"]').click();expect(page.locator('#hex-convert')).to_be_enabled()
 page.locator('#hex-input').fill(hex_value);page.locator('#hex-convert').click()
 assert page.locator('#hex-copy').text_content()=='A中😀';downloaded('#hex-bytes-download','A中😀'.encode('utf-8'))
 go(BYTES);page.locator('#advanced-guide-case').select_option('controls');binary=copied('bytes-guide-binary')
 page.locator('.guide-next a[href="/text-to-binary/"]').click();expect(page.locator('#binary-run')).to_be_enabled()
 page.locator('#binary-direction').select_option('decode');page.locator('#binary-input').fill(binary);page.locator('#binary-run').click()
 assert page.locator('#binary-copy').text_content()=='A\r\n\0';downloaded('#binary-bytes-download',b'A\r\n\x00')
 go(BYTES);page.locator('#advanced-guide-case').select_option('alphabet');url=copied('bytes-guide-base64url')
 page.locator('.guide-next a[href="/base64url-decode/"]').click();expect(page.locator('#url-convert')).to_be_enabled()
 page.locator('#url-format').select_option('hex');page.locator('#url-input').fill(url);page.locator('#url-convert').click()
 expect(page.locator('#url-output')).to_have_value('fb ff ef');downloaded('#url-bytes-download',bytes.fromhex('FB FF EF'))

 go('guides/csv-json-jsonl');expect(page.locator('#workflow-case')).to_be_enabled()
 copied('records-dedupe-source',C['source']);copied('records-dedupe-clean',C['cleaned'])
 assert json.loads(page.locator('#records-dedupe-array').input_value())==C['records'];copied('records-dedupe-array')
 page.locator('.guide-next a[href="/remove-duplicate-lines/"]').click();expect(page.locator('#dedupe-run')).to_be_enabled()
 page.locator('#dedupe-keep').select_option('first')
 for key in ['case','trim','blank']:page.locator('#dedupe-'+key).uncheck()
 page.locator('#dedupe-ending').select_option('lf');page.locator('#dedupe-final').select_option('preserve')
 page.locator('#dedupe-input').fill(C['source']);page.locator('#dedupe-run').click()
 cleaned=page.locator('#dedupe-copy').text_content();assert cleaned==C['cleaned'];expect(page.locator('#dedupe-count-kept')).to_have_text('3')
 page.locator('.related a[href="/jsonl-viewer/"]').click();expect(page.locator('#jsonl-inspect')).to_be_enabled()
 page.locator('#jsonl-input-mode').select_option('jsonl');page.locator('#jsonl-input').fill(cleaned);page.locator('#jsonl-inspect').click()
 expect(page.locator('#jsonl-total')).to_have_text('3');expect(page.locator('#jsonl-errors')).to_have_text('0')
 page.locator('#jsonl-output-format').select_option('array');page.locator('#jsonl-export').click()
 array=page.locator('#jsonl-output-copy').text_content();assert json.loads(array)==C['records']
 page.locator('.related a[href="/csv-to-json/"]').click();expect(page.locator('#data-convert')).to_be_enabled()
 page.locator('#data-modes [data-mode=reverse]').click();page.locator('#data-input').fill(array);page.locator('#data-convert').click()
 csv=page.locator('#data-copy').text_content();assert '001' in csv and 'False' in csv
 page.locator('#data-modes [data-mode=forward]').click();page.locator('#data-delimiter').select_option(',');page.locator('#data-headers').check();page.locator('#data-infer').uncheck()
 page.locator('#data-input').fill(csv);page.locator('#data-convert').click();assert json.loads(page.locator('#data-copy').text_content())==C['records']
 assert page.evaluate('Object.keys(localStorage).length+Object.keys(sessionStorage).length')==0

 for tool,guide in [('regex-tester',REGEX),('text-to-binary',BYTES),('base64',BYTES)]:
  go(tool);page.locator('.related a[href="/'+guide+'/"]').click();expect(page.locator('#advanced-guide-case')).to_be_enabled()
 for hub,guide in [('data-format-tools',REGEX),('encoding-tools',BYTES)]:
  go(hub);page.locator('.hub-guide-card[href="/'+guide+'/"]').click();expect(page.locator('#advanced-guide-case')).to_be_enabled()
  page.locator('.hub-guide-callout a[href="/'+hub+'/"]').click();expect(page.locator('#collection-task')).to_be_enabled()
 for width in [320,390,768,1024,1440]:
  page.set_viewport_size({'width':width,'height':950})
  for route in [REGEX,BYTES,'guides/csv-json-jsonl']:
   go(route);assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,route)
   if width in [390,1440]:page.screenshot(path=str(OUT/f'{route.split("/")[-1]}-{width}.png'),animations='disabled')
   target='#advanced-guide-lab' if route in [REGEX,BYTES] else '#duplicate-text-lines'
   page.locator(target).scroll_into_view_if_needed();assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
   if width in [390,1440]:page.screenshot(path=str(OUT/f'{route.split("/")[-1]}-lab-{width}.png'),animations='disabled')
   layouts.append({'width':width,'route':route})
 static_context=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':844});static=static_context.new_page()
 for route in [REGEX,BYTES]:
  static.goto(BASE+'/'+route+'/');expect(static.locator('#advanced-guide-case')).to_be_disabled();expect(static.locator('h1')).to_be_visible()
  if route==REGEX:
   assert [m['groups']['id'] for m in json.loads(static.locator('#regex-guide-matches').input_value())]==['001','002']
   expect(static.locator('#regex-guide-output')).to_have_value(F['regex']['cases'][0]['expected']['replacement'])
  else:expect(static.locator('#bytes-guide-binary')).to_have_value(F['bytes']['cases'][0]['expected']['binary'])
  assert static.evaluate('document.documentElement.scrollWidth<=innerWidth')
 static_context.close();context.close();browser.close()
assert not errors and not external and not uploads,(errors,external,uploads)
report={'regex_fixed_cases':len(F['regex']['cases']),'byte_fixed_cases':len(F['bytes']['cases']),'exact_clipboard_checks':copies,'byte_exact_downloads':downloads,'regex_worker_switch_and_tool_handoff':'passed','UTF8_HEX_binary_Base64URL_handoffs':'passed','four_line_cleanup_to_JSONL_array_CSV_roundtrip':'passed','case_sensitive_strings_and_leading_zero_IDs':'passed','structured_data_and_dates':'passed','tool_hub_guide_links':'passed','responsive_layouts':len(layouts),'no_JS_default_results':'passed','page_errors':errors,'external_requests':external,'upload_requests':uploads}
(OUT/'browser-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
