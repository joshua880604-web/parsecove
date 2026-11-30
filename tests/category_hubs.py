"""Collections: task routing, published examples, crawlable links and responsive UI."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
from collections import Counter
import base64, json, os, xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
BASE=os.environ.get('PARSECOVE_TEST_URL','http://127.0.0.1:3014').rstrip('/')
OUT=Path('/workspace/work/parsecove-hubs-qa');OUT.mkdir(exist_ok=True)
F=json.loads((ROOT/'collection-fixtures.json').read_text())
TASKS={
 'data-format-tools':{'format':'json-minify','yaml':'yaml-to-json','csv':'csv-to-json','jsonl':'jsonl-viewer','compare':'json-compare','string':'json-unescape','uuid':'uuid-generator','lines':'remove-duplicate-lines','regex':'regex-tester'},
 'css-tools':{'px':'px-to-rem','rem':'rem-to-px','fluid':'css-clamp-generator','rgb':'hex-to-rgb','alpha':'hex-to-rgba'},
 'encoding-tools':{'text':'base64','bytes':'base64url-decode','html':'html-encode-decode','url':'url-encode-decode','url-parts':'url-parser','hex':'hex-to-text','binary':'text-to-binary','image':'base64-to-image','image-text':'image-to-base64'},
}
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 context=browser.new_context(viewport={'width':1440,'height':1000},permissions=['clipboard-read','clipboard-write'],accept_downloads=True)
 page=context.new_page();page.emulate_media(reduced_motion='reduce');errors=[];external=[];requests=[];uploads=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 def requested(r):
  requests.append(r.url)
  if not r.url.startswith((BASE,'blob:','data:')):external.append(r.url)
  if r.method not in ['GET','HEAD']:uploads.append(r.url)
 page.on('request',requested)
 page.goto(BASE+'/');expect(page.locator('.group-overview:visible')).to_have_count(3)
 page.locator('#tool-filter').fill('image');expect(page.locator('.group-overview:visible')).to_have_count(1)
 expect(page.locator('.group-overview:visible')).to_have_attribute('href','/encoding-tools/')
 page.locator('#tool-filter-clear').click();page.locator('#tool-group-0 .group-overview').click()
 expect(page).to_have_url(BASE+'/data-format-tools/')
 for slug,mapping in TASKS.items():
  before=len(requests);page.goto(BASE+'/'+slug+'/');expect(page.locator('#collection-task')).to_be_enabled()
  assert not any('/vendor/' in url or 'json-document.js' in url or 'data-tools.js' in url for url in requests[before:])
  expect(page.locator('.hub-tool-grid .tool-card')).to_have_count(len(mapping))
  expect(page.locator('.nav-group-link[aria-current="page"]')).to_have_attribute('href','/'+slug+'/')
  for task,target in mapping.items():
   page.locator('#collection-task').select_option(task)
   expect(page.locator('#collection-choice-link')).to_have_attribute('href','/'+target+'/')
   page.locator('#collection-choice-link').click();expect(page).to_have_url(BASE+'/'+target+'/')
   expect(page.locator('.crumb-collection')).to_have_attribute('href','/'+slug+'/')
   expect(page.locator('.collection-link a')).to_have_attribute('href','/'+slug+'/')
   page.locator('.collection-link a').click();expect(page).to_have_url(BASE+'/'+slug+'/')
   expect(page.locator('#collection-task')).to_be_enabled()
  page.locator('.search-trigger').click();page.locator('#global-search').fill(slug.split('-')[0])
  expect(page.locator('#search-list a[href="/'+slug+'/"]')).to_be_visible();page.keyboard.press('Escape')
 page.goto(BASE+'/data-format-tools/');expect(page.locator('#collection-task')).to_be_enabled()
 for identifier,key in [('hub-yaml-input',F['yaml']['input']),('hub-yaml-result',F['yaml']['compact']),('hub-csv-input',F['csv']['input']),('hub-jsonl-result',F['csv']['jsonl']),('hub-string-input',F['string']['input']),('hub-string-result',F['string']['document'])]:
  assert page.locator('#'+identifier).text_content()==key
  page.locator('[data-copy="'+identifier+'"]').click();assert page.evaluate('navigator.clipboard.readText()')==key
 # Execute the complete document handoff using the collection's own task links.
 page.locator('#collection-task').select_option('yaml');page.locator('#collection-choice-link').click()
 expect(page.locator('#data-output')).not_to_have_value('')
 page.locator('#data-input').fill(F['yaml']['input']);page.locator('#data-convert').click()
 document=page.locator('#data-output').input_value();assert json.loads(document)['owner']['id']=='001'
 page.locator('.collection-link a').click();page.locator('#collection-task').select_option('format');page.locator('#collection-choice-link').click()
 expect(page.locator('#json-status')).to_contain_text('Minified valid JSON')
 page.locator('#json-input').fill(document);page.locator('#json-run').click();expect(page.locator('#json-output')).to_have_value(F['yaml']['compact'])
 page.goto(BASE+'/data-format-tools/');page.locator('#collection-task').select_option('csv');page.locator('#collection-choice-link').click()
 expect(page.locator('#data-output')).not_to_have_value('')
 page.locator('#data-csv-format').select_option('jsonl');page.locator('#data-input').fill(F['csv']['input']);page.locator('#data-convert').click()
 assert page.locator('#data-copy').text_content()==F['csv']['jsonl']
 page.goto(BASE+'/data-format-tools/');page.locator('#collection-task').select_option('string');page.locator('#collection-choice-link').click()
 expect(page.locator('#json-convert')).to_be_enabled();page.locator('#json-input-kind').select_option('literal')
 page.locator('#json-input').fill(F['string']['input']);page.locator('#json-convert').click();expect(page.locator('#json-output')).to_have_value(F['string']['document'])
 page.goto(BASE+'/css-tools/');expect(page.locator('#collection-task')).to_be_enabled()
 for identifier,key in [('hub-unit-css',F['units']['css']),('hub-alpha-css',F['alpha']['css'])]:
  page.locator('[data-copy="'+identifier+'"]').click();assert page.evaluate('navigator.clipboard.readText()')==key
 rendered=page.evaluate('''({unit,alpha})=>{
  const frame=document.createElement('iframe');document.body.append(frame);
  const doc=frame.contentDocument;doc.open();doc.write('<style>html{font-size:16px}'+unit+alpha+'</style><div class="caption">Size</div><div class="overlay">Color</div>');doc.close();
  const view=frame.contentWindow,result={at16:view.getComputedStyle(doc.querySelector('.caption')).fontSize,color:view.getComputedStyle(doc.querySelector('.overlay')).backgroundColor};
  doc.documentElement.style.fontSize='20px';result.at20=view.getComputedStyle(doc.querySelector('.caption')).fontSize;frame.remove();return result;
 }''',{'unit':F['units']['css'],'alpha':F['alpha']['css']})
 assert rendered=={'at16':'24px','at20':'30px','color':F['alpha']['rgba']},rendered
 # Follow the published encoding handoffs using the real linked tool controls.
 encoding=F['encoding'];forms=encoding['representations'];layers=encoding['layers']
 original_image=(ROOT/'dist'/encoding['image']['path'].lstrip('/')).read_bytes()
 data_url='data:image/png;base64,'+base64.b64encode(original_image).decode('ascii')
 page.goto(BASE+'/encoding-tools/');expect(page.locator('#collection-task')).to_be_enabled()
 page.locator('.hub-image-payload summary').click()
 encoding_examples=[('hub-percent-input',layers['input']),('hub-percent-result',layers['base64']),('hub-layer-text',layers['text']),('hub-representation-text',forms['text']),('hub-image-data-url',data_url)]
 encoding_examples+=[('hub-representation-'+key,forms[key]) for key in ['html','url_component','base64','hex']]
 for identifier,value in encoding_examples:
  assert page.locator('#'+identifier).text_content()==value
  page.locator('[data-copy="'+identifier+'"]').click();assert page.evaluate('navigator.clipboard.readText()')==value
 page.locator('#collection-task').select_option('url');page.locator('#collection-choice-link').click()
 expect(page.locator('#enc-run')).to_be_enabled()
 page.locator('#enc-modes [data-mode="decode"]').click();page.locator('#enc-context').select_option('component')
 page.locator('#enc-input').fill(layers['input']);page.locator('#enc-run').click()
 assert page.locator('#enc-copy').text_content()==layers['base64']
 page.locator('.collection-link a').click();page.locator('#collection-task').select_option('text');page.locator('#collection-choice-link').click()
 page.locator('#b64-input').fill(layers['base64']);page.locator('#b64-convert').click();expect(page.locator('#b64-output')).to_have_value(layers['text'])
 for task,identifier,run,output,mode in [('html','enc-input','enc-run','enc-output','#enc-modes [data-mode="encode"]'),('url','enc-input','enc-run','enc-output','#enc-modes [data-mode="encode"]'),('text','b64-input','b64-convert','b64-output','#b64-modes [data-mode="encode"]'),('hex','hex-input','hex-convert','hex-output','#hex-modes [data-mode="encode"]')]:
  page.goto(BASE+'/encoding-tools/');page.locator('#collection-task').select_option(task);page.locator('#collection-choice-link').click()
  expect(page.locator('#'+run)).to_be_enabled();page.locator(mode).click()
  page.locator('#'+identifier).fill(forms['text']);page.locator('#'+run).click()
  expected=forms[{'html':'html','url':'url_component','text':'base64','hex':'hex'}[task]]
  expect(page.locator('#'+output)).to_have_value(expected)
 page.goto(BASE+'/encoding-tools/')
 with page.expect_download() as downloaded:page.locator('.hub-image-example a[download]').click()
 bundled=OUT/'hub-original.png';downloaded.value.save_as(str(bundled));assert bundled.read_bytes()==original_image
 page.locator('#collection-task').select_option('image-text');page.locator('#collection-choice-link').click()
 page.locator('#image-file').set_input_files(str(bundled));expect(page.locator('#image-status')).to_have_text('Ready')
 page.locator('#image-format').select_option('uri');expect(page.locator('#image-text')).to_have_value(data_url)
 page.locator('.collection-link a').click();page.locator('#collection-task').select_option('image');page.locator('#collection-choice-link').click()
 page.locator('#image-input').fill(data_url);page.locator('#image-convert').click()
 expect(page.locator('#image-status')).to_have_text('Ready');expect(page.locator('#image-dimensions')).to_have_text('320 × 180')
 with page.expect_download() as downloaded:page.locator('#image-download').click()
 restored=OUT/'hub-restored.png';downloaded.value.save_as(str(restored));assert restored.read_bytes()==original_image
 # Guide navigation supports returning to a collection without changing article URLs.
 for route,target in [('guides/yaml-vs-json','data-format-tools'),('guides/json-double-encoding','data-format-tools'),('guides/rem-vs-em','css-tools'),('guides/fix-invalid-base64','encoding-tools'),('guides/save-base64-image','encoding-tools')]:
  page.goto(BASE+'/'+route+'/');expect(page.locator('.hub-guide-callout a[href="/'+target+'/"]')).to_have_attribute('href','/'+target+'/')
  page.locator('.hub-guide-callout a[href="/'+target+'/"]').click();expect(page).to_have_url(BASE+'/'+target+'/')
 layouts=[]
 for width in [320,390,768,1024,1440]:
  page.set_viewport_size({'width':width,'height':900})
  for slug,mapping in TASKS.items():
   page.goto(BASE+'/'+slug+'/');expect(page.locator('#collection-task')).to_be_enabled()
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,slug)
   if width in [390,1440]:page.screenshot(path=str(OUT/f'{slug}-{width}.png'),animations='disabled')
   page.locator('.hub-jumps a[href="#compare-tools"]').click()
   assert page.locator('#compare-tools').bounding_box()['y']>=64,(width,slug,'sticky header covers target')
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
   if width==390:page.screenshot(path=str(OUT/f'{slug}-comparison-mobile.png'),animations='disabled')
   page.locator('.hub-jumps a[href="#workflows"]').click()
   assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
   layouts.append({'width':width,'route':slug})
 page.set_viewport_size({'width':390,'height':844});page.goto(BASE+'/data-format-tools/')
 page.locator('.mobile-menu').click();expect(page.locator('.sidebar-close')).to_be_focused()
 page.locator('.nav-group-link[href="/css-tools/"]').click();expect(page).to_have_url(BASE+'/css-tools/')
 expect(page.locator('.mobile-menu')).to_have_attribute('aria-expanded','false')
 nojs=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':844});static=nojs.new_page()
 for slug,mapping in TASKS.items():
  static.goto(BASE+'/'+slug+'/');expect(static.locator('#collection-task')).to_be_disabled()
  expect(static.locator('.hub-tool-grid .tool-card:visible')).to_have_count(len(mapping))
  expect(static.locator('#compare-tools .hub-comparison tbody tr')).to_have_count(len(mapping))
  expect(static.locator('.hub-workflow')).to_have_count(2 if slug=='css-tools' else 3)
  expect(static.locator('h1')).to_be_visible()
  assert json.loads(static.locator('script[type="application/ld+json"]').text_content())['@graph'][0]['@type']=='CollectionPage'
 nojs.close();assert not errors and not external and not uploads,(errors,external,uploads);browser.close()

class Links(HTMLParser):
 def __init__(self):super().__init__();self.links=[];self.ids=set();self.title=False;self.name='';self.description=''
 def handle_starttag(self,t,attrs):
  a=dict(attrs)
  if a.get('id'):assert a['id'] not in self.ids;self.ids.add(a['id'])
  if t=='a' and a.get('href'):self.links.append(a['href'])
  if t=='title':self.title=True
  if t=='meta' and a.get('name')=='description':self.description=a['content']
 def handle_endtag(self,t):
  if t=='title':self.title=False
 def handle_data(self,d):
  if self.title:self.name+=d
dist=ROOT/'dist';docs={}
for file in dist.rglob('*.html'):
 parsed=Links();parsed.feed(file.read_text());docs[file.relative_to(dist).as_posix()]=parsed
checks=0
for file,doc in docs.items():
 for href in doc.links:
  u=urlsplit(href)
  if u.netloc not in ['', 'parsecove.com'] or u.scheme not in ['', 'https','http']:continue
  key=(u.path.lstrip('/')+'index.html') if u.path.endswith('/') else u.path.lstrip('/')
  if not u.path:key=file
  if key in docs:
   if u.fragment:assert unquote(u.fragment) in docs[key].ids,(file,href)
  else:assert (dist/key).is_file(),(file,href)
  checks+=1
urls=[n.text for n in ET.parse(dist/'sitemap.xml').findall('.//{*}loc')]
assert len(urls)==len(set(urls))==43 and len(docs)==47
assert all(v==1 for v in Counter(p.name for key,p in docs.items() if key!='404.html').values())
assert all(v==1 for v in Counter(p.description for key,p in docs.items() if key!='404.html').values())
result={'task_destinations':sum(len(m) for m in TASKS.values()),'published_data_handoffs':'passed','published_CSS_in_actual_browser':rendered,'encoding_layer_and_representation_handoffs':'passed','image_roundtrip_bytes_equal':True,'clipboard_examples':8+len(encoding_examples),'no_JS_direct_tool_links':'passed','navigation_and_mobile_drawer':'passed','responsive_layouts':len(layouts),'internal_link_checks':checks,'sitemap_urls':len(urls),'page_errors':errors,'external_requests':external,'input_upload_requests':uploads}
(OUT/'browser-report.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
