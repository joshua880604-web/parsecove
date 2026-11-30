"""Real worker isolation, native JavaScript semantics and exact regex exports."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
import json, os, time

BASE=os.environ.get('PARSECOVE_TEST_URL','http://127.0.0.1:3022').rstrip('/')
OUT=Path('/workspace/work/parsecove-regex-qa');OUT.mkdir(exist_ok=True)
errors=[];external=[];uploads=[];requests=[];copies=0;downloads=0;layouts=[]
TRACK='''(()=>{const Original=window.Worker;window.regexWorkersStarted=0;window.regexWorkersEnded=0;window.Worker=class extends Original{constructor(...args){super(...args);window.regexWorkersStarted++;}terminate(){window.regexWorkersEnded++;return super.terminate();}};})();'''
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 context=browser.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'],accept_downloads=True)
 context.add_init_script(TRACK)
 page=context.new_page();page.emulate_media(reduced_motion='reduce');page.on('pageerror',lambda e:errors.append(str(e)))
 def requested(r):
  requests.append(r.url)
  if not r.url.startswith((BASE,'blob:','data:','about:')):external.append(r.url)
  if r.method not in ['GET','HEAD']:uploads.append(r.url)
 page.on('request',requested)
 def ready():
  expect(page.locator('#regex-stop')).to_be_disabled(timeout=12000)
  expect(page.locator('#regex-results')).to_be_visible()
 def config(pattern,flags,text,template):
  for key,value in [('pattern',pattern),('flags',flags),('input',text),('template',template)]:page.locator('#regex-'+key).fill(value)
 def run(pattern,flags,text,template,success=True):
  config(pattern,flags,text,template);page.locator('#regex-run').click()
  expect(page.locator('#regex-stop')).to_be_disabled(timeout=12000)
  if success:expect(page.locator('#regex-results')).to_be_visible()
 def data():return json.loads(page.locator('#regex-report').input_value())
 def stale():
  expect(page.locator('#regex-results')).to_be_hidden();expect(page.locator('#regex-report')).to_have_value('')
  expect(page.locator('#regex-replacement-output')).to_have_value('');expect(page.locator('#regex-rows tr')).to_have_count(0)
  for s in ['[data-copy="regex-report"]','#regex-report-download','[data-copy="regex-replacement-copy"]','#regex-replacement-download']:expect(page.locator(s)).to_be_disabled()
 def copied(selector,value):
  global copies
  page.locator(selector).click();assert page.evaluate('navigator.clipboard.readText()')==value;copies+=1
 def download(selector,name,expected):
  global downloads
  with page.expect_download() as pending:page.locator(selector).click()
  d=pending.value;assert d.suggested_filename==name;assert Path(d.path()).read_bytes()==expected;downloads+=1
 def report_export():
  exact=page.locator('#regex-report').input_value();copied('[data-copy="regex-report"]',exact)
  download('#regex-report-download','parsecove-regex-report.json',exact.encode('utf-8'))
 def replacement_export(expected):
  assert page.locator('#regex-replacement-copy').text_content()==expected
  if expected:copied('[data-copy="regex-replacement-copy"]',expected)
  download('#regex-replacement-download','parsecove-regex-replacement.txt',expected.encode('utf-8'))

 assert page.goto(BASE+'/regex-tester/').status==200;ready()
 expect(page.locator('#regex-count-matches')).to_have_text('2');expect(page.locator('#regex-highlight mark')).to_have_count(2)
 assert data()['matches'][0]['groups']=={'id':'001'};assert data()['matches'][1]['groups']=={'id':'002'}
 replacement_export('user-001; name=Lin\nuser-002; name=Mei');report_export()
 page.locator('[data-regex-example="optional"]').click();ready();r=data()
 assert r['matches'][1]['captures']==['beta',None];assert r['matches'][1]['indices']['captures'][1] is None
 replacement_export('[alpha:12] [beta:] [gamma:7]');report_export()
 page.locator('[data-regex-example="unicode"]').click();ready()
 assert [m['start'] for m in data()['matches']]==[0,1,3,4];expect(page.locator('#regex-highlight .regex-zero')).to_have_count(4)
 replacement_export('|A|😀|B|')
 page.locator('[data-regex-example="sticky"]').click();ready();assert data()['matchesRecorded']==1;replacement_export('[12] 34')
 run('(?<=(x))y','d','xy','$1');assert data()['matches'][0]['indices']['captures']==[[0,1]];replacement_export('xx')
 run('(a)?(b*)','','x','$1:$2');assert data()['matches'][0]['captures']==[None,''];replacement_export(':x')
 run('z','g','unchanged','x');assert data()['matchesRecorded']==0;replacement_export('unchanged')
 run('a','','a',r'\n');replacement_export(r'\n')
 run('a','','a','\n');replacement_export('\n')
 run('x','g','\ufeffx\0\nx','Y$&');replacement_export('\ufeffYx\0\nYx')
 run('.','','😀','');assert data()['replacement']['text']=='\ude00';assert data()['replacement']['wellFormed'] is False
 expect(page.locator('#regex-highlight')).to_be_hidden();expect(page.locator('#regex-highlight-note')).to_contain_text('surrogates')
 expect(page.locator('#regex-replacement-output')).to_have_value('');expect(page.locator('#regex-replacement-download')).to_be_disabled();report_export()
 run('.','u','😀','');assert data()['replacement']['text']=='';replacement_export('')
 for pattern,flags in [('[','g'),('a','gg'),('a','uv'),('a','z')]:
  run(pattern,flags,'test','x',False);expect(page.locator('#regex-error')).to_be_visible();stale()
 run('a','g','a'*501,'b');assert data()['matchesLimited'] and data()['matchesRecorded']==500
 expect(page.locator('#regex-count-matches')).to_have_text('500+');expect(page.locator('#regex-rows tr')).to_have_count(100)
 expect(page.locator('#regex-replacement-download')).to_be_disabled();expect(page.locator('#regex-limit-note')).to_contain_text('500');report_export()
 run('a','g','a'*101,'x'*10000);assert data()['replacement']['complete'] is False
 expect(page.locator('#regex-replacement-note')).to_contain_text('1,000,000');expect(page.locator('#regex-replacement-download')).to_be_disabled()
 for field,value,message in [('pattern','x'*10001,'10,000'),('flags','g'*17,'16'),('input','a'*200001,'200,000'),('template','a'*10001,'10,000')]:
  config('a','g','a','b')
  page.locator('#regex-'+field).evaluate('(e,v)=>{e.value=v;e.dispatchEvent(new Event("input",{bubbles:true}));}',value)
  page.locator('#regex-run').click();expect(page.locator('#regex-stop')).to_be_disabled(timeout=12000)
  expect(page.locator('#regex-error')).to_contain_text(message);stale()

 # Backreferences prevent an experimental non-backtracking fallback from turning this into a quick linear test.
 slow=r'^(a+)+\1$';slow_input='a'*60+'!'
 config(slow,'',slow_input,'x');page.locator('#regex-run').click()
 expect(page.locator('#regex-status')).to_contain_text('Testing the pattern')
 expect(page.locator('#regex-error')).to_contain_text('Stopped after 2 seconds',timeout=12000);stale()
 assert page.evaluate('regexWorkersStarted===regexWorkersEnded')
 config(slow,'',slow_input,'x');page.locator('#regex-run').click();expect(page.locator('#regex-status')).to_contain_text('Testing the pattern')
 page.locator('#regex-stop').click();stale();expect(page.locator('#regex-status')).to_contain_text('stopped')
 config(slow,'',slow_input,'x');page.locator('#regex-run').click();expect(page.locator('#regex-status')).to_contain_text('Testing the pattern')
 page.evaluate('dispatchEvent(new Event("pagehide"))');stale();expect(page.locator('#regex-status')).to_contain_text('page was left')
 assert page.evaluate('regexWorkersStarted===regexWorkersEnded')
 config(slow,'',slow_input,'x');page.locator('#regex-run').click();expect(page.locator('#regex-status')).to_contain_text('Testing the pattern')
 page.locator('#regex-pattern').fill('a');stale()
 run('a','g','aa','b');replacement_export('bb')
 page.wait_for_timeout(2300);expect(page.locator('#regex-replacement-output')).to_have_value('bb')
 assert page.evaluate('regexWorkersStarted===regexWorkersEnded')
 page.locator('[data-regex-example="ids"]').click();page.locator('[data-regex-example="optional"]').click();ready()
 assert data()['requested']['pattern'].startswith('(?<word>')
 page.locator('[data-regex-example="literal"]').click();ready()
 assert page.locator('#regex-highlight img, #regex-highlight script, #regex-rows img, #regex-rows script').count()==0
 assert not external and not uploads
 assert page.url==BASE+'/regex-tester/'
 assert page.evaluate('Object.keys(localStorage).length+Object.keys(sessionStorage).length')==0
 assert page.evaluate('regexWorkersStarted===regexWorkersEnded')
 for width in [320,390,768,1024,1440]:
  page.set_viewport_size({'width':width,'height':950})
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
  assert page.locator('.regex-match-table').evaluate('(e)=>e.clientHeight<=520&&e.clientWidth<=innerWidth')
  for identifier in ['regex-run','regex-report-download','regex-replacement-download']:
   page.locator('#'+identifier).scroll_into_view_if_needed();assert page.locator('#'+identifier).bounding_box()['width']>=44
  layouts.append(width)
 page.set_viewport_size({'width':1440,'height':1000})
 for route,selector in [('/','.tool-card'),('/remove-duplicate-lines/','.related'),('/guides/json-parse-errors/','#regex-pattern-escaping')]:
  page.goto(BASE+route)
  link=page.locator('.tool-card[href="/regex-tester/"]') if selector=='.tool-card' else page.locator(selector+' a[href="/regex-tester/"]')
  expect(link).to_be_visible();link.click();ready();expect(page.locator('.crumb-collection')).to_have_attribute('href','/data-format-tools/')
 page.locator('.collection-link a').click();expect(page.locator('#collection-task')).to_be_enabled()
 page.locator('#collection-task').select_option('regex');page.locator('#collection-choice-link').click();ready()
 page.locator('.search-trigger').click();page.locator('#global-search').fill('regex tester')
 page.locator('#search-list a[href="/regex-tester/"]').click();ready()
 page.locator('.related a[href="/guides/json-parse-errors/"]').click();expect(page.locator('#workflow-case')).to_be_enabled()
 page.set_viewport_size({'width':390,'height':844});page.locator('.mobile-menu').click()
 page.locator('nav[aria-label="Tools"] a[href="/regex-tester/"]').click();ready();expect(page.locator('.mobile-menu')).to_have_attribute('aria-expanded','false')
 for width in [390,1440]:
  page.set_viewport_size({'width':width,'height':1000});page.locator('[data-regex-example="ids"]').click();ready()
  page.evaluate("document.documentElement.style.scrollBehavior='auto';scrollTo(0,0)");page.screenshot(path=str(OUT/f'regex-default-{width}.png'),animations='disabled')
  page.evaluate("scrollTo(0,document.querySelector('#regex-results').getBoundingClientRect().top+scrollY-90)");page.screenshot(path=str(OUT/f'regex-matches-{width}.png'),animations='disabled')
 static_context=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':844});static=static_context.new_page()
 static.goto(BASE+'/regex-tester/');expect(static.locator('#regex-run')).to_be_disabled();expect(static.locator('h1')).to_be_visible()
 expect(static.locator('#regex-worked-examples')).to_contain_text('user-001; name=Lin');assert static.evaluate('document.documentElement.scrollWidth<=innerWidth')
 static_context.close()
 unavailable=browser.new_context();unavailable.add_init_script('Object.defineProperty(window,"Worker",{value:undefined});');blocked=unavailable.new_page()
 blocked.on('pageerror',lambda e:errors.append(str(e)));blocked.goto(BASE+'/regex-tester/')
 expect(blocked.locator('#regex-error')).to_contain_text('Web Workers are unavailable');expect(blocked.locator('#regex-results')).to_be_hidden();expect(blocked.locator('#regex-report')).to_have_value('')
 unavailable.close();context.close();browser.close()
assert not errors and not external and not uploads,(errors,external,uploads)
report={'native_matches_and_capture_indices':'passed','unmatched_empty_and_UTF16_surrogates':'passed','real_worker_deadline':'2 seconds; catastrophic backreference terminated','manual_stop_edit_page_exit_and_stale_race':'passed','worker_lifecycle':'all started workers terminated before navigation','worker_unavailable_no_page_thread_fallback':'passed','match_and_output_limits':'passed','exact_clipboard_checks':copies,'byte_exact_downloads':downloads,'inert_markup_and_no_storage':'passed','navigation_and_guide_handoffs':'passed','no_JS_content':'passed','responsive_widths':layouts,'page_errors':errors,'external_requests':external,'upload_requests':uploads}
(OUT/'browser-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
