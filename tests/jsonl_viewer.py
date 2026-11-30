"""JSONL product workflows, exact bytes, source locations, paging and stale reads."""
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
import json,os,time

BASE=os.environ.get('PARSECOVE_TEST_URL','http://127.0.0.1:3017').rstrip('/')
OUT=Path('/workspace/work/parsecove-jsonl-qa');OUT.mkdir(exist_ok=True)
errors=[];external=[];uploads=[];requests=[]
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 ctx=browser.new_context(viewport={'width':1440,'height':1050},permissions=['clipboard-read','clipboard-write'],accept_downloads=True)
 page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('request',lambda r:requests.append(r.url))
 page.on('request',lambda r:external.append(r.url) if not r.url.startswith((BASE,'blob:','data:')) else None)
 page.on('request',lambda r:uploads.append(r.url) if r.method not in ['GET','HEAD'] else None)
 assert page.goto(BASE+'/jsonl-viewer/').status==200
 expect(page.locator('#jsonl-summary')).to_contain_text('3 records inspected')
 assert any('/vendor/jsonc-parser.js' in r for r in requests)
 assert not any('/vendor/entities.js' in r or '/vendor/yaml.js' in r or '/vendor/papaparse.js' in r for r in requests)
 expect(page.locator('#jsonl-record')).to_contain_text('9007199254740993')
 def inspect(value,mode='jsonl'):
  page.locator('#jsonl-input-mode').select_option(mode)
  if value.count('\n')>1000 or len(value)>100000:
   # Native Playwright fill stalls with 10k LFs even in a plain textarea control in this Chromium build.
   page.locator('#jsonl-input').evaluate('(el,value)=>{el.value=value;el.dispatchEvent(new Event("input",{bubbles:true}));}',value)
  else:page.locator('#jsonl-input').fill(value)
  page.locator('#jsonl-inspect').click()
 def export(format='array'):
  page.locator('#jsonl-output-format').select_option(format);page.locator('#jsonl-export').click();return page.locator('#jsonl-output-copy').text_content()
 def exact_download(expected,name):
  page.locator('[data-copy="jsonl-output-copy"]').click();assert page.evaluate('navigator.clipboard.readText()')==expected
  with page.expect_download() as d:page.locator('#jsonl-download').click()
  assert d.value.suggested_filename==name;path=OUT/name;d.value.save_as(str(path));assert path.read_bytes()==expected.encode('utf-8')
 exact=export();assert '9007199254740993' in exact;exact_download(exact,'parsecove-records.json')
 page.locator('[data-jsonl-example="precision"]').click();exact=export('jsonl')
 assert exact=='{"big":9007199254740993,"huge":1e+500,"tiny":1e-500,"minus":-0,"letter":"\\u0041"}\n';exact_download(exact,'parsecove-records.jsonl')
 # Explicit format selection avoids treating an array record as multiple records.
 inspect('[1,2]');expect(page.locator('#jsonl-total')).to_have_text('1');assert export()=='[[1,2]]\n'
 inspect('[\n {"id":"001"}, null,\n [2]\n]','array');expect(page.locator('#jsonl-total')).to_have_text('3')
 assert page.locator('#jsonl-rows tr td:nth-child(2)').all_text_contents()==['2','2','3']
 assert export('jsonl')=='{"id":"001"}\nnull\n[2]\n'
 # Partial errors remain browseable and block a full export even under a valid-only filter.
 page.locator('[data-jsonl-example="broken"]').click();expect(page.locator('#jsonl-total')).to_have_text('4');expect(page.locator('#jsonl-errors')).to_have_text('2')
 expect(page.locator('#jsonl-selected-label')).to_contain_text('source line 2 · invalid')
 expect(page.locator('#jsonl-record-note')).to_contain_text('column 7')
 expect(page.locator('#jsonl-export')).to_be_disabled();expect(page.locator('#jsonl-download')).to_be_disabled()
 page.locator('#jsonl-locate').click();assert page.locator('#jsonl-input').evaluate('(el)=>el.value.slice(el.selectionStart,el.selectionEnd)')=='{"id":}'
 page.locator('#jsonl-filter').select_option('valid');expect(page.locator('#jsonl-rows tr')).to_have_count(2);expect(page.locator('#jsonl-errors')).to_have_text('2');expect(page.locator('#jsonl-export')).to_be_disabled()
 page.locator('#jsonl-filter').select_option('errors');expect(page.locator('#jsonl-rows tr')).to_have_count(2)
 page.locator('#jsonl-input').fill('{"fixed":true}\nnull\n');expect(page.locator('#jsonl-record')).to_have_value('');expect(page.locator('[data-copy="jsonl-record-copy"]')).to_be_disabled()
 page.locator('#jsonl-inspect').click();expect(page.locator('#jsonl-errors')).to_have_text('0');expect(page.locator('#jsonl-export')).to_be_enabled()
 # Paging/search use stable source positions and never change full dataset output.
 source=''.join(json.dumps({'id':i,'name':'Needle' if i==78 else 'Other'},separators=(',',':'))+'\n' for i in range(123))
 inspect(source);expect(page.locator('#jsonl-rows tr')).to_have_count(25);expect(page.locator('#jsonl-page-label')).to_have_text('Page 1 of 5')
 page.locator('#jsonl-next').click();expect(page.locator('#jsonl-selected-label')).to_contain_text('Record 26 · source line 26')
 page.locator('#jsonl-prev').click();expect(page.locator('#jsonl-page-label')).to_have_text('Page 1 of 5')
 page.locator('#jsonl-search').fill('needle');expect(page.locator('#jsonl-rows tr')).to_have_count(1);expect(page.locator('#jsonl-selected-label')).to_contain_text('Record 79 · source line 79')
 all_records=json.loads(export());assert len(all_records)==123 and all_records[78]['name']=='Needle'
 page.locator('#jsonl-search').fill('missing');expect(page.locator('#jsonl-no-matches')).to_be_visible();expect(page.locator('#jsonl-record')).to_have_value('')
 assert len(json.loads(page.locator('#jsonl-output-copy').text_content()))==123
 page.locator('#jsonl-search').fill('');page.locator('#jsonl-page-size').select_option('100');expect(page.locator('#jsonl-rows tr')).to_have_count(100)
 page.locator('#jsonl-next').click();expect(page.locator('#jsonl-rows tr')).to_have_count(23)
 # Preserve file CRLF source independently from the textarea's LF display.
 raw='  {"id":9007199254740993,"s":"\\u0041"}\r\nnull\r\n'
 page.locator('#jsonl-file').set_input_files({'name':'records.jsonl','mimeType':'text/plain','buffer':raw.encode('utf-8')})
 expect(page.locator('#jsonl-file-note')).to_contain_text('read locally');expect(page.locator('#jsonl-total')).to_have_text('2')
 page.locator('#jsonl-record-view').select_option('source');assert page.locator('#jsonl-record-copy').text_content()==raw.split('\n')[0]
 page.locator('[data-copy="jsonl-record-copy"]').click();assert page.evaluate('navigator.clipboard.readText()')==raw.split('\n')[0]
 page.locator('[data-jsonl-record="1"]').click();page.locator('#jsonl-locate').click();assert page.locator('#jsonl-input').evaluate('(el)=>el.value.slice(el.selectionStart,el.selectionEnd)')=='null\n'
 assert export('jsonl')=='{"id":9007199254740993,"s":"\\u0041"}\nnull\n'
 for raw_bytes,expected in [(b'\xef\xbb\xbf{}\n{}\n','BOM'),(b'\xc3\x28','UTF-8')]:
  page.locator('#jsonl-file').set_input_files({'name':'bad.jsonl','mimeType':'text/plain','buffer':raw_bytes})
  if expected=='BOM':expect(page.locator('#jsonl-record-note')).to_contain_text('BOM');expect(page.locator('#jsonl-errors')).to_have_text('1')
  else:expect(page.locator('#jsonl-error')).to_contain_text('UTF-8');expect(page.locator('#jsonl-total')).to_have_text('—')
  expect(page.locator('#jsonl-export')).to_be_disabled();expect(page.locator('#jsonl-output')).to_have_value('')
 page.locator('#jsonl-file').set_input_files({'name':'large.jsonl','mimeType':'text/plain','buffer':b' '*2000001});expect(page.locator('#jsonl-error')).to_contain_text('2 MB')
 # A deferred file read cannot overwrite typed input or a later inspection.
 page.evaluate('''()=>{window.__originalRead=File.prototype.arrayBuffer;File.prototype.arrayBuffer=function(){return new Promise(resolve=>{window.__finishRead=()=>window.__originalRead.call(this).then(resolve);});};}''')
 page.locator('#jsonl-file').set_input_files({'name':'slow.jsonl','mimeType':'text/plain','buffer':b'{"stale":true}\n'})
 expect(page.locator('#jsonl-inspect')).to_be_disabled();page.locator('#jsonl-input').fill('{"fresh":true}\n');page.locator('#jsonl-inspect').click()
 page.evaluate('()=>window.__finishRead()');expect(page.locator('#jsonl-input')).to_have_value('{"fresh":true}\n');expect(page.locator('#jsonl-total')).to_have_text('1')
 assert export()=='[{"fresh":true}]\n';page.evaluate('()=>{File.prototype.arrayBuffer=window.__originalRead;}')
 # Input-derived markup is always text; paths and browser storage stay unchanged.
 attack='<img src="https://never-request.example/leak" onerror="window.__jsonlExecuted=true"></textarea><script>window.__jsonlExecuted=true</script>'
 inspect(json.dumps({'__proto__':{'html':attack},'message':attack},ensure_ascii=False)+'\n')
 assert '<img' in page.locator('#jsonl-record-copy').text_content();assert page.locator('.jsonl-workbench img,.jsonl-workbench script').count()==0;assert page.evaluate('window.__jsonlExecuted') is None
 # Resource limits clear results; the maximum line count stays paged rather than becoming 10k DOM rows.
 page.locator('#jsonl-page-size').select_option('25')
 inspect('0\n'*10001);expect(page.locator('#jsonl-error')).to_contain_text('10,000');expect(page.locator('#jsonl-rows tr')).to_have_count(0)
 inspect('x'*1000001);expect(page.locator('#jsonl-error')).to_contain_text('1,000,000')
 begin=time.monotonic();page.locator('#jsonl-file').set_input_files({'name':'maximum.jsonl','mimeType':'text/plain','buffer':b'0\n'*10000});expect(page.locator('#jsonl-total')).to_have_text('10,000');expect(page.locator('#jsonl-rows tr')).to_have_count(25);max_seconds=time.monotonic()-begin
 page.set_viewport_size({'width':320,'height':1000})
 for selector in ['#jsonl-total','#jsonl-valid','#jsonl-errors']:
  assert page.locator(selector).evaluate('(el)=>{const range=document.createRange();range.selectNodeContents(el);return range.getBoundingClientRect().width<=el.clientWidth+1;}'),selector
 inspect('['*80+'0'+']'*80);export();expect(page.locator('#jsonl-export-error')).to_contain_text('Wrapping');expect(page.locator('#jsonl-output')).to_have_value('');assert export('jsonl')=='['*80+'0'+']'*80+'\n'
 inspect('');expect(page.locator('#jsonl-summary')).to_contain_text('Empty dataset');assert export()=='[]\n'
 page.locator('#jsonl-output-format').select_option('jsonl');page.locator('#jsonl-export').click();expect(page.locator('#jsonl-download')).to_be_enabled()
 with page.expect_download() as d:page.locator('#jsonl-download').click()
 target=OUT/'empty.jsonl';d.value.save_as(str(target));assert target.read_bytes()==b''
 # Full workflow: CSV output -> JSONL viewer -> JSON array -> CSV tool.
 page.goto(BASE+'/csv-to-json/');expect(page.locator('#data-output')).not_to_have_value('')
 page.locator('#data-input').fill('id,name\n001,Ada\n002,Lin');page.locator('#data-csv-format').select_option('jsonl');page.locator('#data-convert').click();handoff=page.locator('#data-copy').text_content()
 page.locator('#csv-to-jsonl a[href="/jsonl-viewer/"]').click();expect(page).to_have_url(BASE+'/jsonl-viewer/')
 inspect(handoff);converted=export();assert json.loads(converted)==[{'id':'001','name':'Ada'},{'id':'002','name':'Lin'}]
 page.goto(BASE+'/csv-to-json/');page.locator('#data-modes [data-mode="reverse"]').click();page.locator('#data-input').fill(converted);page.locator('#data-convert').click();assert '"001","Ada"' in page.locator('#data-copy').text_content()
 layouts=[]
 for width in [320,390,768,1024,1440]:
  page.set_viewport_size({'width':width,'height':1050});page.goto(BASE+'/jsonl-viewer/');expect(page.locator('#jsonl-total')).to_have_text('3')
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
  for selector in ['#jsonl-input-mode','#jsonl-input','#jsonl-search','#jsonl-filter','#jsonl-record','#jsonl-output-format','#jsonl-output']:
   box=page.locator(selector).bounding_box();assert box['x']>=0 and box['x']+box['width']<=width+.5,(width,selector,box)
  if width in [390,1440]:
   page.evaluate('document.activeElement.blur();document.querySelector(".toast").hidden=true;window.scrollTo(0,0)');page.screenshot(path=str(OUT/f'viewer-{width}.png'),full_page=True)
  layouts.append(width)
 page.locator('[data-jsonl-example="broken"]').click();page.evaluate('document.activeElement.blur();window.scrollTo(0,0)');page.screenshot(path=str(OUT/'invalid-records-1440.png'),full_page=True)
 page.goto(BASE+'/data-format-tools/');expect(page.locator('#collection-task')).to_be_enabled();page.locator('#collection-task').select_option('jsonl');page.locator('#collection-choice-link').click();expect(page).to_have_url(BASE+'/jsonl-viewer/')
 expect(page.locator('.crumb-collection')).to_have_attribute('href','/data-format-tools/')
 assert page.evaluate('Object.keys(localStorage).length===0&&Object.keys(sessionStorage).length===0')
 page.goto(BASE+'/');expect(page.locator('.tools-grid .tool-card')).to_have_count(24);page.locator('#tool-filter').fill('jsonl');expect(page.locator('.tools-grid a[href="/jsonl-viewer/"]')).to_be_visible()
 static_ctx=browser.new_context(java_script_enabled=False);static=static_ctx.new_page();static.goto(BASE+'/jsonl-viewer/')
 expect(static.locator('#jsonl-input')).to_be_disabled();expect(static.locator('#jsonl-record')).to_contain_text('9007199254740993');expect(static.locator('.faq details')).to_have_count(7)
 expect(static.locator('link[rel=canonical]')).to_have_attribute('href','https://parsecove.com/jsonl-viewer/');static_ctx.close()
 assert not errors and not external and not uploads,(errors,external,uploads);browser.close()
report={'physical_lines_errors_and_positions':'passed','whole_dataset_export_never_filtered':'passed','exact_numeric_tokens_and_CRLF_source_copy':'passed','file_UTF8_BOM_limits_and_cancelled_reads':'passed','JSONL_array_and_CSV_handoffs':'passed','maximum_records':10000,'maximum_record_inspection_seconds_local':round(max_seconds,3),'rows_rendered_at_maximum':25,'large_multiline_input_method':'Native File API for maximum valid file; DOM value plus input event for oversized paste boundaries because native Playwright fill also stalls in a plain textarea control in this Chromium build.','blank_vs_empty_and_wrapper_depth':'passed','safe_text_storage_and_location':'passed','responsive_widths':layouts,'static_metadata_and_navigation':'passed','page_errors':errors,'external_requests':external,'input_uploads':uploads}
(OUT/'browser-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
