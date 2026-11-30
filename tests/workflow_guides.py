"""Exercise the published guides, clipboard examples and real tool handoffs."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
import json, os

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-workflow-guides-qa');OUT.mkdir(exist_ok=True)
BASE=os.environ.get('PARSECOVE_TEST_URL','http://127.0.0.1:3018').rstrip('/')
F=json.loads((ROOT/'workflow-guide-fixtures.json').read_text())
ROUTES=['guides/json-parse-errors','guides/csv-json-jsonl','guides/url-encoding-query-parameters']
BACKLINKS={'json-minify':ROUTES[0],'json-unescape':ROUTES[0],'json-compare':ROUTES[0],'csv-to-json':ROUTES[1],'jsonl-viewer':ROUTES[1],'url-encode-decode':ROUTES[2],'html-encode-decode':ROUTES[2]}
errors=[];external=[];uploads=[];requests=[];copies=0
def jsonl(records):return ''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in records)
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
    def go(slug):
        assert page.goto(BASE+'/'+slug+'/').status==200
        expect(page.locator('#workflow-case')).to_be_enabled()
    def copied(identifier,value):
        global copies
        page.locator('[data-copy="'+identifier+'"]').click()
        assert page.evaluate('navigator.clipboard.readText()')==value,(identifier,value)
        copies+=1
    page.goto(BASE+'/guides/');expect(page.locator('.guide-card')).to_have_count(12)
    for slug in ROUTES:
        page.locator('.guide-card[href="/'+slug+'/"]').click();expect(page.locator('#workflow-case')).to_be_enabled()
        expect(page.locator('link[rel="canonical"]')).to_have_attribute('href','https://parsecove.com/'+slug+'/')
        schema=json.loads(page.locator('script[type="application/ld+json"]').text_content())
        article=next(x for x in schema['@graph'] if x['@type']=='TechArticle')
        assert article['datePublished']==article['dateModified']=='2026-11-30'
        assert article['headline']==page.locator('h1').text_content()
        page.locator('.guide-breadcrumbs a[href="/guides/"]').click()
    before=len(requests);go(ROUTES[0])
    assert not any('/vendor/' in u for u in requests[before:]),'Native JSON guide should not load a conversion parser'
    for c in F['parse']['cases']:
        page.locator('#workflow-case').select_option(c['id'])
        expect(page.locator('#parse-source')).to_have_value(c['input'])
        if c['input']:copied('parse-source',c['input'])
        if c.get('error'):
            expect(page.locator('#parse-error')).to_contain_text('SyntaxError')
            expect(page.locator('#parse-output')).to_have_value('')
            expect(page.locator('[data-copy="parse-output"]')).to_be_disabled()
        else:
            expect(page.locator('#parse-error')).to_be_hidden()
            value=page.locator('#parse-output').input_value()
            if c['id']=='precision':assert '9007199254740992' in value and '9007199254740993' not in value
            else:assert json.loads(value)==json.loads(c['input'])
            copied('parse-output',value)
    page.locator('#workflow-case').select_option('valid');expect(page.locator('[data-copy="parse-output"]')).to_be_enabled()
    page.locator('.guide-next a[href="/json-minify/"]').click();expect(page.locator('#json-run')).to_be_enabled()
    exact=next(c['input'] for c in F['parse']['cases'] if c['id']=='precision')
    page.locator('#json-input').fill(exact);page.locator('#json-run').click();expect(page.locator('#json-output')).to_have_value(exact)

    go(ROUTES[1]);copied('records-csv',F['records']['csv'])
    for option in F['records']['cases']:
        page.locator('#workflow-case').select_option(option['id'])
        array=page.locator('#records-array').input_value();lines=page.locator('#records-jsonl').input_value()
        assert json.loads(array)==F['records'][option['id']]
        assert lines==jsonl(F['records'][option['id']])
        assert page.locator('#records-jsonl').evaluate('(e)=>getComputedStyle(e).whiteSpace')=='pre'
        copied('records-array',array);copied('records-jsonl',lines)
    for key,identifier in [('broken_jsonl','records-broken'),('fixed_jsonl','records-fixed')]:copied(identifier,F['records'][key])
    page.locator('.guide-next a[href="/csv-to-json/"]').click();expect(page.locator('#data-convert')).to_be_enabled()
    page.locator('#data-delimiter').select_option(',');page.locator('#data-headers').check();page.locator('#data-infer').uncheck()
    page.locator('#data-input').fill(F['records']['csv']);page.locator('#data-convert').click()
    array=page.locator('#data-copy').text_content();assert json.loads(array)==F['records']['strings']
    go(ROUTES[1]);page.locator('.guide-next a[href="/jsonl-viewer/"]').click();expect(page.locator('#jsonl-inspect')).to_be_enabled()
    page.locator('#jsonl-input-mode').select_option('array');page.locator('#jsonl-input').fill(array);page.locator('#jsonl-inspect').click()
    expect(page.locator('#jsonl-total')).to_have_text('2');expect(page.locator('#jsonl-errors')).to_have_text('0')
    page.locator('#jsonl-output-format').select_option('jsonl');page.locator('#jsonl-export').click()
    assert page.locator('#jsonl-output-copy').text_content()==jsonl(F['records']['strings'])
    page.locator('#jsonl-input-mode').select_option('jsonl');page.locator('#jsonl-input').fill(F['records']['broken_jsonl']);page.locator('#jsonl-inspect').click()
    expect(page.locator('#jsonl-diagnostics')).to_contain_text('source line 2');expect(page.locator('#jsonl-export')).to_be_disabled()
    page.locator('#jsonl-filter').select_option('valid');expect(page.locator('#jsonl-export')).to_be_disabled()
    page.locator('#jsonl-input').fill(F['records']['fixed_jsonl']);page.locator('#jsonl-inspect').click();expect(page.locator('#jsonl-export')).to_be_enabled()

    go(ROUTES[2])
    for c in F['url']['cases']:
        page.locator('#workflow-case').select_option(c['id'])
        for identifier,value in [('url-original',c['value']),('url-component',c['component']),('url-query',c['query']),('url-restored',c['value'])]:
            expect(page.locator('#'+identifier)).to_have_value(value);copied(identifier,value)
        if c.get('inner_tag'):expect(page.locator('#url-inner')).to_contain_text(c['inner_tag'])
        else:expect(page.locator('#url-inner')).to_be_hidden()
    nested=next(c for c in F['url']['cases'] if c['id']=='nested')
    page.locator('.guide-next a[href="/url-encode-decode/"]').click();expect(page.locator('#enc-run')).to_be_enabled()
    page.locator('#enc-context').select_option('component');page.locator('#enc-input').fill(nested['value']);page.locator('#enc-run').click()
    expect(page.locator('#enc-output')).to_have_value(nested['component'])
    page.locator('#enc-modes [data-mode="decode"]').click();page.locator('#enc-context').select_option('form')
    page.locator('#enc-input').fill(nested['query'].split('=',1)[1]);page.locator('#enc-run').click();expect(page.locator('#enc-output')).to_have_value(nested['value'])
    go(ROUTES[2]);markup=page.locator('#html-context pre code').text_content()
    snippet=context.new_page();snippet.set_content(markup)
    assert snippet.locator('a').evaluate('(a)=>new URL(a.href).searchParams.get("lang")')=='en'
    assert snippet.locator('a').evaluate('(a)=>new URL(a.href).searchParams.get("amp;lang")') is None
    snippet.close()
    for tool,guide in BACKLINKS.items():
        page.goto(BASE+'/'+tool+'/');expect(page.locator('.related a[href="/'+guide+'/"]')).to_be_visible()
        page.locator('.related a[href="/'+guide+'/"]').click();expect(page.locator('#workflow-case')).to_be_enabled()
    for hub,slugs in [('data-format-tools',ROUTES[:2]),('encoding-tools',ROUTES[2:])]:
        page.goto(BASE+'/'+hub+'/')
        for slug in slugs:expect(page.locator('.hub-guide-card[href="/'+slug+'/"]')).to_be_visible()
    page.locator('.search-trigger').click();page.locator('#global-search').fill('query encoding')
    expect(page.locator('#search-list a[href="/'+ROUTES[2]+'/"]')).to_be_visible();page.keyboard.press('Escape')
    layouts=[]
    for width in [320,390,768,1024,1440]:
        page.set_viewport_size({'width':width,'height':950})
        for slug in ROUTES+['guides','data-format-tools','encoding-tools']:
            page.goto(BASE+'/'+slug+'/')
            if slug in ROUTES:
                expect(page.locator('#workflow-case')).to_be_enabled()
                page.locator('#workflow-case').select_option(F[{'guides/json-parse-errors':'parse','guides/csv-json-jsonl':'records','guides/url-encoding-query-parameters':'url'}[slug]]['cases'][-1]['id'])
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,slug)
            if slug in ROUTES and width in [390,1440]:
                page.screenshot(path=str(OUT/(slug.split('/')[-1]+'-'+str(width)+'.png')),animations='disabled')
                page.locator('.guide-toc a[href="#workflow-lab"]').click()
                assert page.locator('#workflow-lab').bounding_box()['y']>=64,(width,slug,'covered by header')
                page.screenshot(path=str(OUT/(slug.split('/')[-1]+'-lab-'+str(width)+'.png')),animations='disabled')
            layouts.append({'width':width,'route':slug})
    nojs=browser.new_context(java_script_enabled=False,viewport={'width':390,'height':844});static=nojs.new_page()
    for slug in ROUTES:
        static.goto(BASE+'/'+slug+'/');expect(static.locator('#workflow-case')).to_be_disabled()
        expect(static.locator('h1')).to_be_visible();assert static.locator('.workflow-lab textarea').count()>=2
        assert all(x!='' for x in static.locator('.workflow-lab textarea').evaluate_all('(els)=>els.map(e=>e.value)'))
        assert static.evaluate('document.documentElement.scrollWidth<=innerWidth')
    nojs.close();assert not errors and not external and not uploads,(errors,external,uploads);browser.close()
report={'guides':ROUTES,'native_parse_cases':len(F['parse']['cases']),'CSV_type_policies':2,'URL_roundtrip_cases':3,'clipboard_checks':copies,'real_tool_handoffs':['JSON precision kept in formatter','quoted CSV to JSON array to JSONL viewer','JSONL source line and export blocking','nested URL through strict form decode'],'HTML_attribute_example':'passed','tool_backlinks':len(BACKLINKS),'hub_guide_links':3,'responsive_layouts':len(layouts),'no_javascript_readable':'passed','page_errors':errors,'external_requests':external,'input_uploads':uploads}
(OUT/'browser-report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
