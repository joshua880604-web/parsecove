"""Task tabs retain documents and results, support deep links and remain readable without JS."""
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import json
from playwright.sync_api import sync_playwright,expect
from serve_embed import Site
ROOT=Path(__file__).resolve().parents[1];OUT=Path('/workspace/work/parsecove-tasks-schema-qa-2026-12-08');OUT.mkdir(exist_ok=True)
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')));Thread(target=server.serve_forever,daemon=True).start();base=f'http://127.0.0.1:{server.server_port}'
errors=[];external=[];layouts=[];contrasts=[];SCAN=(ROOT/'tests/theme_contrast.js').read_text()
def guard(route):
 if route.request.url==ADS:route.fulfill(content_type='application/javascript',body='/* mocked */')
 elif route.request.url.startswith((base+'/', 'data:', 'blob:')):route.continue_()
 else:external.append(route.request.url);route.abort()
def tab(page,task):return page.locator('[data-compare-task="'+task+'"]')
try:
 with sync_playwright() as p:
  browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
  ctx=browser.new_context(viewport={'width':1440,'height':1000},reduced_motion='reduce');ctx.route('**/*',guard);page=ctx.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto(base+'/json-compare/');expect(tab(page,'compare')).to_have_attribute('aria-selected','true');expect(page.locator('#comparison-task')).to_be_visible();expect(page.locator('#json-patch')).to_be_hidden();expect(page.locator('#merge-patch')).to_be_hidden()
  page.locator('#compare-left').fill('{"id":9007199254740993,"n":1}');page.locator('#compare-right').fill('{"id":9007199254740993,"n":2}');page.locator('#compare-run').click();report=page.locator('#compare-report').text_content()
  tab(page,'patch').click();expect(page.locator('#compare-left')).to_be_visible();expect(page.locator('#comparison-task')).to_be_hidden();page.locator('#jpatch-generate').click();patch=page.locator('#jpatch-input').input_value();output=page.locator('#jpatch-output').input_value()
  tab(page,'merge').click();page.locator('#jmp-generate').click();merge=page.locator('#jmp-input').input_value();tab(page,'compare').click()
  assert page.locator('#compare-report').text_content()==report;expect(page.locator('#compare-left')).to_have_value('{"id":9007199254740993,"n":1}')
  tab(page,'patch').click();expect(page.locator('#jpatch-input')).to_have_value(patch);expect(page.locator('#jpatch-output')).to_have_value(output);tab(page,'merge').click();expect(page.locator('#jmp-input')).to_have_value(merge)
  tab(page,'patch').click();page.locator('#compare-shared-rules>summary').click();expect(page.locator('#compare-array-mode')).to_be_visible();page.locator('#compare-array-mode').select_option('unordered');tab(page,'merge').click();expect(page.locator('#jmp-generate')).to_be_disabled();tab(page,'compare').click();expect(page.locator('#compare-array-mode')).to_have_value('unordered');page.locator('#compare-array-mode').select_option('ordered');tab(page,'merge').click();
  tab(page,'merge').press('Home');expect(tab(page,'compare')).to_be_focused();expect(tab(page,'compare')).to_have_attribute('aria-selected','true');tab(page,'compare').press('ArrowLeft');expect(tab(page,'merge')).to_be_focused();expect(tab(page,'merge')).to_have_attribute('aria-selected','true')
  # An existing workspace jump reveals the hidden comparison result before focusing it.
  page.locator('[data-workspace-jump=result]').first.click();expect(page.locator('#diff-title')).to_be_focused();expect(tab(page,'compare')).to_have_attribute('aria-selected','true')
  for path,task in [('#json-patch','patch'),('#jpatch-review','patch'),('#merge-patch','merge'),('#jmp-review','merge'),('#diff-title','compare')]:
   page.goto(base+'/json-compare/'+path);expect(tab(page,task)).to_have_attribute('aria-selected','true');expect(page.locator('[data-compare-panel="'+task+'"]').first).to_be_visible()
  # A tab switch neither cancels the current file read nor enables premature patch actions.
  page.goto(base+'/json-compare/');expect(page.locator('#compare-tasks')).to_have_attribute('role','tablist');page.evaluate("""()=>{File.prototype.arrayBuffer=function(){return new Promise(resolve=>window.releaseRead=()=>resolve(new TextEncoder().encode('{"file":true}').buffer))}}""")
  page.locator('#compare-left-file').set_input_files({'name':'slow.json','mimeType':'application/json','buffer':b'{}'});tab(page,'patch').click();expect(page.locator('#jpatch-apply')).to_be_disabled();tab(page,'merge').click();expect(page.locator('#jmp-apply')).to_be_disabled();page.evaluate('window.releaseRead()');expect(page.locator('#jmp-apply')).to_be_enabled();expect(page.locator('#compare-left')).to_have_value('{"file":true}')
  for width in [320,390,768,1440]:
   for theme in ['light','dark']:
    for task in ['compare','patch','merge']:
     page.set_viewport_size({'width':width,'height':1000});page.goto(base+'/json-compare/');page.locator(f'[data-site-theme="{theme}"]').click();tab(page,task).click();assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1')
     result=page.evaluate(SCAN);assert not result['failures'],(width,theme,task,result['failures']);contrasts.append(result['checks']);layouts.append([width,theme,task])
  assert set(page.evaluate('Object.keys(localStorage)'))<= {'parsecove.theme.v1'}
  ctx.close();nojs=browser.new_context(java_script_enabled=False,reduced_motion='reduce');nojs.route('**/*',guard);static=nojs.new_page();static.goto(base+'/json-compare/')
  for selector in ['#comparison-task','#json-patch','#merge-patch']:expect(static.locator(selector)).to_be_visible()
  expect(static.locator('#compare-tasks a')).to_have_count(3);nojs.close();browser.close()
finally:server.shutdown();server.server_close()
assert not errors and not external,(errors,external)
r={'retained_inputs_rules_results':True,'keyboard_tabs':True,'deep_links_and_workspace_focus':True,'pending_file_read_retained':True,'responsive_theme_layouts':len(layouts),'contrast_checks':sum(contrasts),'no_js_all_tasks_readable':True,'page_errors':errors,'external_requests':external};(OUT/'tasks-browser.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
