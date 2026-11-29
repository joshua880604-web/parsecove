"""Verify generated CSS in a real viewport, including frozen CSS at a different root."""
from pathlib import Path
from playwright.sync_api import sync_playwright,expect
import os,json

BASE=os.environ.get('PARSECOVE_TEST_URL','http://127.0.0.1:3015').rstrip('/')
OUT=Path('/workspace/work/parsecove-clamp-qa');OUT.mkdir(exist_ok=True)
errors=[];external=[];uploads=[]
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 context=browser.new_context(viewport={'width':1440,'height':1050},permissions=['clipboard-read','clipboard-write'])
 page=context.new_page();page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('request',lambda r:external.append(r.url) if not r.url.startswith((BASE,'about:','blob:','data:')) else None)
 page.on('request',lambda r:uploads.append(r.url) if r.method not in ['GET','HEAD'] else None)
 assert page.goto(BASE+'/css-clamp-generator/').status==200
 expect(page.locator('#clamp-measure')).to_contain_text('24px font · 800px viewport · 16px root')
 expression='clamp(1rem, calc(0.5rem + 2vw), 2rem)'
 expect(page.locator('#clamp-output')).to_have_value(expression)
 for target,value in [('clamp-output',expression),('clamp-css','.fluid-text {\n  font-size: '+expression+';\n}')]:
  page.locator('[data-copy="'+target+'"]').click();assert page.evaluate('navigator.clipboard.readText()')==value
 def size_at(width,expected,root='reference'):
  page.locator('#clamp-preview-root').select_option(root)
  page.locator('#clamp-preview-width').fill(str(width))
  expect(page.locator('#clamp-measure')).to_contain_text(str(width)+'px viewport')
  actual=page.locator('#clamp-frame').evaluate('(f)=>({width:f.contentWindow.innerWidth,font:parseFloat(f.contentWindow.getComputedStyle(f.contentDocument.getElementById("specimen")).fontSize)})')
  assert actual['width']==width and abs(actual['font']-expected)<.005,(actual,expected)
 for w,n in [(100,16),(400,16),(800,24),(1200,32),(1600,32)]:size_at(w,n)
 size_at(800,26,'20');size_at(500,20,'20');size_at(1500,40,'20');size_at(800,32,'32')
 expect(page.locator('#clamp-output')).to_have_value(expression)
 page.locator('#clamp-output-unit').select_option('px');size_at(800,24,'32')
 expect(page.locator('#clamp-output')).to_have_value('clamp(16px, calc(8px + 2vw), 32px)')
 page.locator('[data-clamp-example="decreasing"]').click()
 expect(page.locator('#clamp-output')).to_have_value('clamp(1rem, calc(2.5rem - 2vw), 2rem)')
 for w,n in [(100,32),(400,32),(800,24),(1200,16),(1600,16)]:size_at(w,n)
 page.locator('#clamp-end').fill('32');expect(page.locator('#clamp-output')).to_have_value('clamp(2rem, 2rem, 2rem)');size_at(800,32)
 # Changing generation root recomputes units; changing preview root keeps copied CSS fixed.
 page.locator('#clamp-reset').click();page.locator('#clamp-root').fill('20')
 expect(page.locator('#clamp-output')).to_have_value('clamp(0.8rem, calc(0.4rem + 2vw), 1.6rem)');size_at(800,24)
 page.locator('#clamp-input-unit').select_option('rem');page.locator('#clamp-start').fill('1');page.locator('#clamp-end').fill('2')
 expect(page.locator('#clamp-output')).to_have_value('clamp(1rem, calc(0.5rem + 2.5vw), 2rem)');size_at(800,30)
 # Invalid data clears old results; no stale CSS remains copyable or previewed.
 invalid=[('start',''),('start','NaN'),('end','0'),('min-width','1200'),('max-width','300'),('min-width','400.5'),('root','101'),('start','1001')]
 for key,value in invalid:
  page.locator('#clamp-reset').click();page.locator('#clamp-'+key).fill(value)
  expect(page.locator('#clamp-error')).to_be_visible();expect(page.locator('#clamp-output')).to_have_value('')
  expect(page.locator('#clamp-css')).to_be_empty();expect(page.locator('#clamp-frame')).to_be_hidden()
  expect(page.locator('[data-copy="clamp-output"]')).to_be_disabled();expect(page.locator('[data-copy="clamp-css"]')).to_be_disabled()
 page.locator('#clamp-reset').click();page.locator('#clamp-preview-width').fill('')
 expect(page.locator('#clamp-frame')).to_be_hidden();expect(page.locator('#clamp-measure')).to_have_text('Invalid preview width')
 page.locator('#clamp-preview-width').fill('12000');expect(page.locator('#clamp-measure')).to_contain_text('12000px viewport')
 # Independently calculate expected sizes, then use the actual copied syntax in Chromium.
 cases=[]
 for a,b,w0,w1 in [(16,32,400,1200),(32,16,400,1200),(16,16,400,1200),(12.5,35.75,333,1229),(.01,1000,9999,10000),(1000,.01,100,101),(12,80,800,1000)]:
  for unit in ['px','rem']:
   for width in [100,w0,(w0+w1)//2,w1,12000]:
    for root in [16,20,32]:
     scale=root/16 if unit=='rem' else 1
     expected=max(min(a,b)*scale,min(max(a,b)*scale,(a-(b-a)/(w1-w0)*w0)*scale+(b-a)/(w1-w0)*width))
     cases.append({'a':a,'b':b,'w0':w0,'w1':w1,'unit':unit,'width':width,'root':root,'expected':expected})
 actual=page.evaluate('''async cases=>{
  const {generateClamp,clampDefaults}=await import('/assets/clamp-core.js');
  const f=document.createElement('iframe');f.style.height='80px';f.style.border='0';document.body.append(f);
  const d=f.contentDocument;d.body.innerHTML='<p id="test">Sample</p>';const el=d.getElementById('test');
  const out=cases.map(c=>{const r=generateClamp({...clampDefaults,start:String(c.a),end:String(c.b),minWidth:String(c.w0),maxWidth:String(c.w1),outputUnit:c.unit});
   f.style.width=c.width+'px';d.documentElement.style.fontSize=c.root+'px';el.style.fontSize=r.expression;
   f.getBoundingClientRect();return {syntax:CSS.supports('font-size',r.expression),width:f.contentWindow.innerWidth,font:parseFloat(f.contentWindow.getComputedStyle(el).fontSize)};});f.remove();return out;
 }''',cases)
 for case,r in zip(cases,actual):assert r['syntax'] and r['width']==case['width'] and abs(r['font']-case['expected'])<.005,(case,r)
 # Responsive controls and scaled frame still use an independent CSS viewport.
 layouts=[];page.locator('#clamp-reset').click()
 for width in [320,390,768,1024,1440]:
  page.set_viewport_size({'width':width,'height':1000});size_at(800,24)
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
  for control in ['#clamp-input-unit','#clamp-output-unit','#clamp-preview-width','#clamp-preview-root','#clamp-output']:
   box=page.locator(control).bounding_box();assert box['x']>=0 and box['x']+box['width']<=width+.5,(width,control,box)
  if width in [390,1440]:
   page.evaluate('document.activeElement.blur();document.querySelector(".toast").hidden=true;window.scrollTo(0,0)')
   page.screenshot(path=str(OUT/f'clamp-{width}.png'),full_page=True)
  layouts.append(width)
 page.goto(BASE+'/css-tools/');expect(page.locator('#collection-task')).to_be_enabled()
 page.locator('#collection-task').select_option('fluid');page.locator('#collection-choice-link').click();expect(page).to_have_url(BASE+'/css-clamp-generator/')
 expect(page.locator('.crumb-collection')).to_have_attribute('href','/css-tools/')
 for source in ['px-to-rem','rem-to-px','guides/rem-vs-em']:
  page.goto(BASE+'/'+source+'/');assert page.locator('main a[href="/css-clamp-generator/"]').count()>=1
 page.goto(BASE+'/');page.locator('#tool-filter').fill('clamp');expect(page.locator('.tools-grid .tool-card:visible')).to_have_count(1)
 page.locator('.tools-grid .tool-card:visible').click();expect(page).to_have_url(BASE+'/css-clamp-generator/')
 static_context=browser.new_context(java_script_enabled=False);static=static_context.new_page();static.goto(BASE+'/css-clamp-generator/')
 expect(static.locator('#clamp-output')).to_have_value(expression);expect(static.locator('#fluid-type-example')).to_contain_text('26px')
 expect(static.locator('link[rel=canonical]')).to_have_attribute('href','https://parsecove.com/css-clamp-generator/')
 expect(static.locator('#clamp-start')).to_be_disabled();static_context.close()
 assert not errors and not external and not uploads,(errors,external,uploads)
 browser.close()
report={'actual_browser_CSS_cases':len(cases),'root_and_output_mode_checks':'passed','invalid_input_cases':len(invalid),'exact_clipboard':'passed','responsive_widths':layouts,'navigation_and_static_content':'passed','page_errors':errors,'external_requests':external,'input_uploads':uploads,'browser_UI_zoom':'not simulated; consuming layouts require a separate real zoom check'}
(OUT/'browser-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
