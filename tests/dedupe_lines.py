"""Browser workflows for physical-line retention, exact exports and comparison policies."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
import json, os

BASE=os.environ.get('PARSECOVE_TEST_URL','http://127.0.0.1:3020').rstrip('/')
OUT=Path('/workspace/work/parsecove-dedupe-lines-qa');OUT.mkdir(exist_ok=True)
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
 def go():
  assert page.goto(BASE+'/remove-duplicate-lines/').status==200
  expect(page.locator('#dedupe-run')).to_be_enabled();expect(page.locator('#dedupe-stats')).to_be_visible()
 def run(value=None):
  if value is not None:page.locator('#dedupe-input').fill(value)
  page.locator('#dedupe-run').click()
 def exact():return page.locator('#dedupe-copy').text_content()
 def stale():
  expect(page.locator('#dedupe-output')).to_have_value('');expect(page.locator('#dedupe-copy')).to_have_text('')
  expect(page.locator('[data-copy="dedupe-copy"]')).to_be_disabled();expect(page.locator('#dedupe-download')).to_be_disabled()
  expect(page.locator('#dedupe-stats')).to_be_hidden();expect(page.locator('#dedupe-removals')).to_be_hidden()
  expect(page.locator('#dedupe-rows tr')).to_have_count(0)
 def export(expected):
  global copies,downloads
  assert exact()==expected
  page.locator('[data-copy="dedupe-copy"]').click();assert page.evaluate('navigator.clipboard.readText()')==expected;copies+=1
  with page.expect_download() as pending:page.locator('#dedupe-download').click()
  d=pending.value;assert d.suggested_filename=='parsecove-unique-lines.txt'
  assert Path(d.path()).read_bytes()==expected.encode('utf-8');downloads+=1

 go();expect(page.locator('#dedupe-count-input')).to_have_text('5');expect(page.locator('#dedupe-count-kept')).to_have_text('3')
 expect(page.locator('#dedupe-count-duplicates')).to_have_text('2');expect(page.locator('#dedupe-rows tr')).to_have_count(2)
 export('pear\napple\nbanana\n')
 page.locator('#dedupe-keep').select_option('last');stale();run();export('pear\nbanana\napple\n')
 expect(page.locator('#dedupe-rows tr').first).to_contain_text('Duplicate of line 3')
 page.locator('[data-dedupe-example="comparison"]').click();export('Alpha\nBETA\n')
 page.locator('#dedupe-keep').select_option('last');stale();run();export('beta\nAlpha\n')
 page.locator('[data-dedupe-example="basic"]').click();run(' Alpha \nalpha');assert exact()==' Alpha \nalpha'
 page.locator('#dedupe-case').check();stale();run();assert exact()==' Alpha \nalpha'
 page.locator('#dedupe-trim').check();stale();run();export(' Alpha ')
 page.locator('#dedupe-ending').select_option('crlf');stale();page.locator('#dedupe-final').select_option('always');run()
 export(' Alpha \r\n');expect(page.locator('#dedupe-output')).to_have_value(' Alpha \n')
 page.locator('#dedupe-final').select_option('never');stale();run();export(' Alpha ')
 page.locator('[data-dedupe-example="blanks"]').click()
 expect(page.locator('#dedupe-count-input')).to_have_text('6');expect(page.locator('#dedupe-count-kept')).to_have_text('2')
 expect(page.locator('#dedupe-count-duplicates')).to_have_text('1');expect(page.locator('#dedupe-count-blanks')).to_have_text('3')
 export('alpha\nbeta\n');expect(page.locator('#dedupe-rows')).to_contain_text('Blank line')
 page.locator('[data-dedupe-example="basic"]').click();run('a\r\nb\ra\r\n')
 expect(page.locator('#dedupe-input')).to_have_value('a\nb\na\n');expect(page.locator('#dedupe-count-input')).to_have_text('3')
 page.locator('#dedupe-ending').select_option('crlf');run();export('a\r\nb\r\n')
 page.locator('#dedupe-final').select_option('never');run();export('a\r\nb')
 page.locator('[data-dedupe-example="jsonl"]').click()
 export('{"id":"001","value":1}\n{"value":1,"id":"001"}\n')
 page.locator('[data-dedupe-example="basic"]').click();run('\n');expect(page.locator('#dedupe-count-input')).to_have_text('1')
 page.locator('#dedupe-final').select_option('never');run();expect(page.locator('#dedupe-count-kept')).to_have_text('1')
 expect(page.locator('#dedupe-download')).to_be_disabled();expect(page.locator('#dedupe-newline-note')).to_contain_text('one empty line')
 run('');expect(page.locator('#dedupe-count-input')).to_have_text('0');expect(page.locator('#dedupe-error')).to_be_hidden()
 page.locator('[data-dedupe-example="basic"]').click();page.locator('#dedupe-blank').check();stale();run();page.locator('#dedupe-clear').click();stale()
 expect(page.locator('#dedupe-input')).to_be_focused()
 # Set boundary fixtures directly to avoid measuring Playwright's large-text editing path.
 for value,message in [('x'*1000001,'1,000,000'),('a\n'*100001,'100,000')]:
  page.locator('#dedupe-input').evaluate('(e,value)=>{e.value=value;e.dispatchEvent(new Event("input",{bubbles:true}));}',value)
  page.locator('#dedupe-run').evaluate('(button)=>button.click()')
  expect(page.locator('#dedupe-error')).to_contain_text(message);stale()
 page.locator('[data-dedupe-example="basic"]').click()
 run('same\n'*301+'last\n');expect(page.locator('#dedupe-count-duplicates')).to_have_text('300')
 expect(page.locator('#dedupe-rows tr')).to_have_count(100);expect(page.locator('#dedupe-preview-note')).to_contain_text('100 of 300')
 export('same\nlast\n')
 malicious='<img src="https://no-upload.example/beacon" onerror="window.dedupeInjected=1"><script>window.dedupeInjected=1</script>'+'😀'*200
 run(malicious+'\n'+malicious+'\nother\n');export(malicious+'\nother\n')
 assert page.locator('#dedupe-rows img, #dedupe-rows script, #dedupe-copy img, #dedupe-copy script').count()==0
 assert page.evaluate('window.dedupeInjected') is None
 assert page.url==BASE+'/remove-duplicate-lines/'
 assert page.evaluate('Object.keys(localStorage).length+Object.keys(sessionStorage).length')==0
 assert not any('/vendor/' in r for r in requests)
 for width in [320,390,768,1024,1440]:
  page.set_viewport_size({'width':width,'height':950})
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
  assert page.locator('.dedupe-removal-table').evaluate('(e)=>e.clientHeight<=460&&e.clientWidth<=innerWidth')
  for identifier in ['dedupe-run','dedupe-download']:
   page.locator('#'+identifier).scroll_into_view_if_needed();assert page.locator('#'+identifier).bounding_box()['width']>=44
  layouts.append(width)
 page.set_viewport_size({'width':1440,'height':1000})
 page.goto(BASE+'/');page.locator('#tool-filter').fill('remove duplicate lines')
 page.locator('.tool-card[href="/remove-duplicate-lines/"]').click();expect(page.locator('#dedupe-run')).to_be_enabled()
 expect(page.locator('.crumb-collection')).to_have_attribute('href','/data-format-tools/')
 for route,selector in [('jsonl-viewer','.related'),('guides/csv-json-jsonl','.guide-section')]:
  page.goto(BASE+'/'+route+'/');page.locator(selector+' a[href="/remove-duplicate-lines/"]').click();expect(page.locator('#dedupe-run')).to_be_enabled()
 page.locator('.collection-link a').click();expect(page.locator('#collection-task')).to_be_enabled()
 page.locator('#collection-task').select_option('lines');page.locator('#collection-choice-link').click();expect(page.locator('#dedupe-run')).to_be_enabled()
 page.locator('.search-trigger').click();page.locator('#global-search').fill('duplicate lines')
 page.locator('#search-list a[href="/remove-duplicate-lines/"]').click();expect(page.locator('#dedupe-run')).to_be_enabled()
 page.locator('.related a[href="/jsonl-viewer/"]').click();expect(page.locator('#jsonl-inspect')).to_be_enabled()
 page.set_viewport_size({'width':390,'height':844});page.locator('.mobile-menu').click()
 page.locator('nav[aria-label="Tools"] a[href="/remove-duplicate-lines/"]').click();expect(page.locator('#dedupe-run')).to_be_enabled()
 expect(page.locator('.mobile-menu')).to_have_attribute('aria-expanded','false')
 for width in [390,1440]:
  page.set_viewport_size({'width':width,'height':1000});page.locator('[data-dedupe-example="basic"]').click()
  page.evaluate("document.documentElement.style.scrollBehavior='auto';scrollTo(0,0)")
  page.screenshot(path=str(OUT/f'dedupe-default-{width}.png'),animations='disabled')
  page.evaluate("scrollTo(0,document.querySelector('#dedupe-stats').getBoundingClientRect().top+scrollY-90)")
  page.screenshot(path=str(OUT/f'dedupe-results-{width}.png'),animations='disabled')
 static_context=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':844});static=static_context.new_page()
 static.goto(BASE+'/remove-duplicate-lines/');expect(static.locator('#dedupe-run')).to_be_disabled();expect(static.locator('h1')).to_be_visible()
 expect(static.locator('#dedupe-input')).to_have_value('pear\napple\npear\nbanana\napple\n')
 expect(static.locator('#dedupe-examples')).to_contain_text('source lines 3, 4, 5')
 expect(static.locator('#dedupe-examples a[href="/guides/csv-json-jsonl/"]')).to_be_visible()
 assert static.evaluate('document.documentElement.scrollWidth<=innerWidth')
 static_context.close();context.close();browser.close()
assert not errors and not external and not uploads,(errors,external,uploads)
report={'first_and_last_retention':'passed','comparison_and_blank_policies':'passed','exact_clipboard_checks':copies,'byte_exact_TXT_downloads':downloads,'LF_CRLF_exports':'passed','bounded_removal_rows':100,'input_and_line_limits':'passed','inert_markup_and_no_storage':'passed','navigation_and_guides':'passed','no_JS_content':'passed','responsive_widths':layouts,'page_errors':errors,'external_requests':external,'upload_requests':uploads}
(OUT/'browser-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
