"""Verify actual color/element layers, copied CSS, invalidation and navigation."""
from pathlib import Path
import json, os
from playwright.sync_api import sync_playwright, expect

BASE=os.environ.get('PARSECOVE_TEST_URL','http://127.0.0.1:3026').rstrip('/')
OUT=Path('/workspace/work/parsecove-rgba-comparison-qa');OUT.mkdir(exist_ok=True)
CASES=[
 ('#244cda','0.5','rgba(36, 76, 218, 0.5)','#244CDA80','rgb(36, 76, 218)',0.5,False),
 ('#244cda','0','rgba(36, 76, 218, 0)','#244CDA00','rgb(36, 76, 218)',0,False),
 ('#244cda','1','rgba(36, 76, 218, 1)','#244CDAFF','rgb(36, 76, 218)',1,False),
 ('#0f08','0.2','rgba(0, 255, 0, 0.533333)','#00FF0088','rgb(0, 255, 0)',0.533333,True),
 ('#33669980','0.2','rgba(51, 102, 153, 0.501961)','#33669980','rgb(51, 102, 153)',0.501961,True),
 ('#123456','0.123456789','rgba(18, 52, 86, 0.123456789)','#1234561F','rgb(18, 52, 86)',0.123456789,False),
]
errors=[];external=[];uploads=[];copies=0;layouts=[]
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 context=browser.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'])
 page=context.new_page();page.emulate_media(reduced_motion='reduce');page.on('pageerror',lambda e:errors.append(str(e)))
 def request(r):
  if not r.url.startswith((BASE,'blob:','data:','about:')):external.append(r.url)
  if r.method not in ['GET','HEAD']:uploads.append(r.url)
 page.on('request',request)
 assert page.goto(BASE+'/hex-to-rgba/').status==200
 def set_color(value,alpha):
  # A six-digit value re-enables the separate alpha control before each case.
  page.locator('#rgba-input').fill('#244cda');page.locator('#rgba-alpha').fill(alpha)
  page.locator('#rgba-input').fill(value)
 def copy(identifier,expected):
  global copies
  page.locator('[data-copy="'+identifier+'"]').click()
  assert page.evaluate('navigator.clipboard.readText()')==expected
  copies+=1
 for value,alpha,rgba,hexa,rgb,opacity,embedded in CASES:
  set_color(value,alpha);expect(page.locator('#alpha-vs-opacity')).to_be_visible()
  expect(page.locator('#rgba-output')).to_have_value(rgba);expect(page.locator('#rgba-hex-output')).to_have_value(hexa)
  assert page.locator('#rgba-alpha').is_disabled()==embedded
  background_css='.panel {\n  background-color: '+rgba+';\n}'
  element_css='.panel {\n  background-color: '+rgb+';\n  opacity: '+str(opacity).removesuffix('.0')+';\n}'
  expect(page.locator('#rgba-color-alpha-css')).to_have_text(background_css)
  expect(page.locator('#rgba-element-opacity-css')).to_have_text(element_css)
  copy('rgba-color-alpha-css',background_css);copy('rgba-element-opacity-css',element_css)
  styles=page.evaluate('''() => {
   const a=document.querySelector('#rgba-color-alpha-demo'),b=document.querySelector('#rgba-element-opacity-demo');
   return {leftOpacity:getComputedStyle(a).opacity,rightOpacity:getComputedStyle(b).opacity,
    leftBackground:getComputedStyle(a).backgroundColor,rightBackground:getComputedStyle(b).backgroundColor,
    children:[...document.querySelectorAll('.rgba-comparison-content')].map(el=>({opacity:getComputedStyle(el).opacity,background:getComputedStyle(el).backgroundColor,text:getComputedStyle(el).color}))};
  }''')
  assert float(styles['leftOpacity'])==1
  assert abs(float(styles['rightOpacity'])-opacity)<0.000001
  assert styles['rightBackground']==rgb
  assert styles['children'][0]==styles['children'][1]
  assert styles['children'][0]['opacity']=='1' # opacity is applied to the parent group, not inherited
  if opacity==0:assert styles['leftBackground'].endswith(', 0)')
 # Invalid and cleared inputs cannot leave an old comparison or copyable snippet.
 for invalid in ['#12','not-a-color']:
  page.locator('#rgba-input').fill(invalid)
  expect(page.locator('#rgba-error')).to_be_visible();expect(page.locator('#alpha-vs-opacity')).to_be_hidden()
  for identifier in ['rgba-color-alpha-css','rgba-element-opacity-css']:
   expect(page.locator('#'+identifier)).to_be_empty();expect(page.locator('[data-copy="'+identifier+'"]').first).to_be_disabled()
 set_color('#244cda','2');expect(page.locator('#rgba-error')).to_be_visible();expect(page.locator('#alpha-vs-opacity')).to_be_hidden()
 set_color('#244cda','0.5');page.locator('#rgba-clear').click();expect(page.locator('#alpha-vs-opacity')).to_be_hidden()
 for identifier in ['rgba-color-alpha-css','rgba-element-opacity-css']:expect(page.locator('#'+identifier)).to_be_empty()
 set_color('#244cda','0.5');expect(page.locator('#rgba-error')).to_be_hidden()
 for width in [320,390,768,1024,1440]:
  page.set_viewport_size({'width':width,'height':1000})
  page.locator('#alpha-vs-opacity').scroll_into_view_if_needed()
  assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
  if width in [390,1440]:page.screenshot(path=str(OUT/f'alpha-vs-opacity-{width}.png'),animations='disabled')
  layouts.append(width)
 for route in ['hex-to-rgb','css-tools']:
  page.goto(BASE+'/'+route+'/');page.locator('main a[href="/hex-to-rgba/#alpha-vs-opacity"]').click()
  expect(page).to_have_url(BASE+'/hex-to-rgba/#alpha-vs-opacity');expect(page.locator('#alpha-vs-opacity')).to_be_visible()
  assert page.locator('#alpha-vs-opacity').bounding_box()['y']>=64
 page.locator('#alpha-vs-opacity a[href="#rgba-input"]').click()
 expect(page).to_have_url(BASE+'/hex-to-rgba/#rgba-input');assert page.locator('#rgba-input').bounding_box()['y']>=64
 static=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':844});nojs=static.new_page()
 nojs.goto(BASE+'/hex-to-rgba/');expect(nojs.locator('#alpha-vs-opacity')).to_be_visible()
 expect(nojs.locator('#rgba-color-alpha-css')).to_contain_text('rgba(36, 76, 218, 0.5)')
 expect(nojs.locator('.rgba-comparison [data-copy]')).to_have_count(2)
 for button in nojs.locator('.rgba-comparison [data-copy]').all():expect(button).to_be_disabled()
 assert nojs.evaluate('document.documentElement.scrollWidth<=innerWidth')
 static.close();context.close();browser.close()
assert not errors and not external and not uploads,(errors,external,uploads)
report={'color_cases':len(CASES),'exact_clipboard_checks':copies,'computed_parent_and_child_styles':'passed','embedded_alpha_ignores_separate_control':'passed','invalid_and_clear_remove_stale_results':'passed','responsive_widths':layouts,'source_page_links_and_sticky_anchors':'passed','no_JS_default_comparison':'passed','page_errors':errors,'external_requests':external,'input_upload_requests':uploads}
(OUT/'browser-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
