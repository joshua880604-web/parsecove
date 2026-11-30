"""UTF-8 byte conversion in Chromium, exact text exports and invalid-byte inspection."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
import json, os

BASE=os.environ.get('PARSECOVE_TEST_URL','http://127.0.0.1:3021').rstrip('/')
OUT=Path('/workspace/work/parsecove-binary-qa');OUT.mkdir(exist_ok=True)
errors=[];external=[];uploads=[];requests=[];copies=0;text_downloads=0;byte_downloads=0;layouts=[]
SAMPLE='Hi 👋';BITS='01001000 01101001 00100000 11110000 10011111 10010001 10001011'
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 context=browser.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'],accept_downloads=True)
 page=context.new_page();page.emulate_media(reduced_motion='reduce');page.on('pageerror',lambda e:errors.append(str(e)))
 def requested(r):
  requests.append(r.url)
  if not r.url.startswith((BASE,'blob:','data:','about:')):external.append(r.url)
  if r.method not in ['GET','HEAD']:uploads.append(r.url)
 page.on('request',requested)
 def go():
  assert page.goto(BASE+'/text-to-binary/').status==200
  expect(page.locator('#binary-run')).to_be_enabled();expect(page.locator('#binary-inspection')).to_be_visible()
 def run(value=None):
  if value is not None:page.locator('#binary-input').fill(value)
  page.locator('#binary-run').click()
 def exact():return page.locator('#binary-copy').text_content()
 def stale():
  expect(page.locator('#binary-output')).to_have_value('');expect(page.locator('#binary-copy')).to_have_text('')
  expect(page.locator('#binary-inspection')).to_be_hidden();expect(page.locator('#binary-rows tr')).to_have_count(0)
  for selector in ['[data-copy="binary-copy"]','#binary-download','#binary-bytes-download']:expect(page.locator(selector)).to_be_disabled()
 def export(expected):
  global copies,text_downloads
  assert exact()==expected
  page.locator('[data-copy="binary-copy"]').click();assert page.evaluate('navigator.clipboard.readText()')==expected;copies+=1
  with page.expect_download() as pending:page.locator('#binary-download').click()
  d=pending.value;assert d.suggested_filename==('parsecove-text-binary.txt' if page.locator('#binary-direction').input_value()=='encode' else 'parsecove-decoded-text.txt')
  assert Path(d.path()).read_bytes()==expected.encode('utf-8');text_downloads+=1
 def raw_export(expected):
  global byte_downloads
  with page.expect_download() as pending:page.locator('#binary-bytes-download').click()
  d=pending.value;assert d.suggested_filename=='parsecove-utf8-bytes.bin'
  assert Path(d.path()).read_bytes()==expected;byte_downloads+=1

 go();expect(page.locator('#binary-count-bytes')).to_have_text('7');expect(page.locator('#binary-count-bits')).to_have_text('56')
 expect(page.locator('#binary-count-text')).to_have_text('5');expect(page.locator('#binary-rows tr')).to_have_count(7)
 export(BITS);raw_export(SAMPLE.encode('utf-8'))
 for grouping,expected in [('lines',BITS.replace(' ','\n')),('compact',BITS.replace(' ','')),('space',BITS)]:
  page.locator('#binary-grouping').select_option(grouping);stale();run();export(expected)
 page.locator('#binary-direction').select_option('decode');stale();expect(page.locator('#binary-grouping')).to_be_disabled()
 expect(page.locator('#binary-input')).to_have_value(BITS);run();export(SAMPLE);raw_export(SAMPLE.encode('utf-8'))
 run(' \t0100000101000010\r\n');export('AB');raw_export(b'AB')
 page.locator('#binary-direction').select_option('encode');stale();expect(page.locator('#binary-input')).to_have_value(SAMPLE)
 run('A\r\nB');expect(page.locator('#binary-input')).to_have_value('A\nB');export('01000001 00001010 01000010');raw_export(b'A\nB')
 page.locator('[data-binary-example="controls"]').click()
 expected='\ufeffA\r\n\0';export(expected);raw_export(expected.encode('utf-8'))
 expect(page.locator('#binary-output')).to_have_value('\ufeffA\n\0');expect(page.locator('#binary-bom-note')).to_be_visible()
 expect(page.locator('#binary-text-preview')).to_contain_text('\\r\\n\\u0000')
 run('11101111 10111111 10111101');export('\ufffd');expect(page.locator('#binary-error')).to_be_hidden();expect(page.locator('#binary-bom-note')).to_be_hidden()
 page.locator('[data-binary-example="invalid"]').click()
 expect(page.locator('#binary-error')).to_contain_text('not valid UTF-8');expect(page.locator('#binary-count-text')).to_have_text('Unavailable')
 expect(page.locator('#binary-output')).to_have_value('');expect(page.locator('[data-copy="binary-copy"]')).to_be_disabled();expect(page.locator('#binary-download')).to_be_disabled()
 expect(page.locator('#binary-rows tr')).to_have_count(2);raw_export(bytes([0xc3,0x28]))
 for bad in ['0100 0001','0b01000001','01000001,01000010','01000002','01000001\u00a0']:
  page.locator('[data-binary-example="compact"]').click();page.locator('#binary-input').fill(bad);stale()
  run();expect(page.locator('#binary-error')).to_be_visible();stale()
 # Boundary fixtures bypass Playwright's large-text editing path, while exercising the DOM event and conversion handler.
 for direction,value,message in [('decode',' '*2000001,'2,000,000'),('decode','0'*(200001*8),'200,000 bytes'),('encode','x'*250001,'250,000'),('encode','x'*200001,'200,000 bytes')]:
  page.locator('#binary-direction').select_option(direction)
  page.locator('#binary-input').evaluate('(e,value)=>{e.value=value;e.dispatchEvent(new Event("input",{bubbles:true}));}',value)
  page.locator('#binary-run').evaluate('(button)=>button.click()');expect(page.locator('#binary-error')).to_contain_text(message);stale()
 page.locator('[data-binary-example="unicode"]').click();large='Hello 👋\n'*40;run(large)
 expect(page.locator('#binary-count-bytes')).to_have_text('440');expect(page.locator('#binary-rows tr')).to_have_count(128)
 expect(page.locator('#binary-byte-note')).to_contain_text('128 of 440');expect(page.locator('#binary-text-preview')).to_contain_text(' …')
 expected_bits=' '.join(format(b,'08b') for b in large.encode('utf-8'));export(expected_bits);raw_export(large.encode('utf-8'))
 page.locator('#binary-clear').click();stale();expect(page.locator('#binary-input')).to_be_focused()
 run('');expect(page.locator('#binary-count-bytes')).to_have_text('0');expect(page.locator('#binary-error')).to_be_hidden()
 expect(page.locator('#binary-download')).to_be_disabled();expect(page.locator('#binary-bytes-download')).to_be_disabled()
 markup='<img src="https://no-upload.example/beacon" onerror="window.binaryInjected=1"><script>window.binaryInjected=1</script>'
 run(markup);markup_bits=exact();page.locator('#binary-direction').select_option('decode');run(markup_bits);export(markup)
 assert page.locator('#binary-inspection img, #binary-inspection script, #binary-copy img, #binary-copy script').count()==0
 assert page.evaluate('window.binaryInjected') is None
 assert page.url==BASE+'/text-to-binary/'
 assert page.evaluate('Object.keys(localStorage).length+Object.keys(sessionStorage).length')==0
 assert not any('/vendor/' in r for r in requests)
 for width in [320,390,768,1024,1440]:
  page.set_viewport_size({'width':width,'height':950})
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,'literal-markup-text')
  page.locator('[data-binary-example="invalid"]').click()
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,'unavailable-text')
  page.locator('[data-binary-example="unicode"]').click()
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
  assert page.locator('.binary-byte-table').evaluate('(e)=>e.clientHeight<=460&&e.clientWidth<=innerWidth')
  for identifier in ['binary-run','binary-download','binary-bytes-download']:
   page.locator('#'+identifier).scroll_into_view_if_needed();assert page.locator('#'+identifier).bounding_box()['width']>=44
  layouts.append(width)
 page.set_viewport_size({'width':1440,'height':1000})
 for route,selector in [('/','.tool-card'),('/hex-to-text/','.related'),('/guides/fix-invalid-base64/','#base64-byte-type')]:
  page.goto(BASE+route)
  link=page.locator('.tool-card[href="/text-to-binary/"]') if selector=='.tool-card' else page.locator(selector+' a[href="/text-to-binary/"]')
  expect(link).to_be_visible();link.click();expect(page.locator('#binary-run')).to_be_enabled()
  expect(page.locator('.crumb-collection')).to_have_attribute('href','/encoding-tools/')
 page.locator('.collection-link a').click();expect(page.locator('#collection-task')).to_be_enabled()
 page.locator('#collection-task').select_option('binary');page.locator('#collection-choice-link').click();expect(page.locator('#binary-run')).to_be_enabled()
 page.locator('.search-trigger').click();page.locator('#global-search').fill('binary')
 page.locator('#search-list a[href="/text-to-binary/"]').click();expect(page.locator('#binary-run')).to_be_enabled()
 page.locator('.related a[href="/hex-to-text/"]').click();expect(page.locator('#hex-convert')).to_be_enabled()
 page.set_viewport_size({'width':390,'height':844});page.locator('.mobile-menu').click()
 page.locator('nav[aria-label="Tools"] a[href="/text-to-binary/"]').click();expect(page.locator('#binary-run')).to_be_enabled()
 expect(page.locator('.mobile-menu')).to_have_attribute('aria-expanded','false')
 for width in [390,1440]:
  page.set_viewport_size({'width':width,'height':1000});page.locator('[data-binary-example="unicode"]').click()
  page.evaluate("document.documentElement.style.scrollBehavior='auto';scrollTo(0,0)");page.screenshot(path=str(OUT/f'binary-default-{width}.png'),animations='disabled')
  page.evaluate("scrollTo(0,document.querySelector('#binary-inspection').getBoundingClientRect().top+scrollY-90)");page.screenshot(path=str(OUT/f'binary-bytes-{width}.png'),animations='disabled')
 static_context=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':844});static=static_context.new_page()
 static.goto(BASE+'/text-to-binary/');expect(static.locator('#binary-run')).to_be_disabled();expect(static.locator('h1')).to_be_visible()
 expect(static.locator('#binary-input')).to_have_value(SAMPLE);expect(static.locator('#binary-worked-examples')).to_contain_text(BITS)
 expect(static.locator('#binary-worked-examples a[href="/hex-to-text/"]')).to_be_visible()
 assert static.evaluate('document.documentElement.scrollWidth<=innerWidth')
 static_context.close();context.close();browser.close()
assert not errors and not external and not uploads,(errors,external,uploads)
report={'UTF8_multibyte_and_grouping':'passed','BOM_CRLF_NUL_and_literal_replacement_character':'passed','exact_clipboard_checks':copies,'byte_exact_TXT_downloads':text_downloads,'original_BIN_downloads':byte_downloads,'strict_binary_and_UTF8_errors':'passed','stale_output_and_size_limits':'passed','bounded_byte_rows':128,'inert_markup_and_no_storage':'passed','navigation_and_guides':'passed','no_JS_content':'passed','responsive_widths':layouts,'page_errors':errors,'external_requests':external,'upload_requests':uploads}
(OUT/'browser-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
