"""Complete local repair/patch handoffs, source retention and stale-verdict guards."""
from functools import partial
from http.server import ThreadingHTTPServer
from threading import Thread
from pathlib import Path
import json
from playwright.sync_api import sync_playwright, expect
from serve_embed import Site

ROOT=Path(__file__).resolve().parents[1]
OUT=Path('/workspace/work/parsecove-json-handoffs-qa-2026-12-08')
OUT.mkdir(parents=True,exist_ok=True)
ADS='https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-5145325695425659'
server=ThreadingHTTPServer(('127.0.0.1',0),partial(Site,directory=str(ROOT/'dist')))
Thread(target=server.serve_forever,daemon=True).start()
base=f'http://127.0.0.1:{server.server_port}'
errors=[];external=[];mutations=[];layouts=[];contrasts=[]

def guard(route):
    if route.request.url==ADS:
        route.fulfill(content_type='application/javascript',body='/* QA: no live ads. */')
    elif route.request.url.startswith((base+'/', 'data:', 'blob:')):
        route.continue_()
    else:
        external.append(route.request.url);route.abort()

def task(page,name):
    page.locator(f'[data-compare-task={name}]').click()

def report(page):
    expect(page.locator('#jschema-cancel')).to_be_disabled(timeout=15000)
    raw=page.locator('#jschema-report').text_content()
    assert raw,page.locator('#jschema-status').inner_text()
    return json.loads(raw)

def check(page,valid):
    page.locator('#jschema-run').click()
    r=report(page);assert r['valid'] is valid,r
    return r

def selected(page,id):
    return page.locator(id).evaluate('el=>el.value.slice(el.selectionStart,el.selectionEnd)')

try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
        ctx=browser.new_context(viewport={'width':1440,'height':1100},reduced_motion='reduce',permissions=['clipboard-read','clipboard-write'])
        ctx.route('**/*',guard)
        ctx.on('page',lambda page:page.on('pageerror',lambda e:errors.append(str(e))))
        ctx.on('request',lambda r:mutations.append(r.url) if r.method not in ['GET','HEAD'] else None)
        page=ctx.new_page();page.set_default_timeout(15000)
        page.goto(base+'/json-minify/#json-repair');expect(page.locator('#jr-preview')).to_be_enabled()
        url=page.url
        schema='{"type":"object","properties":{"count":{"minimum":2}},"required":["count"]}'
        source='```json\n{"count":1,"note":"keep  two spaces",}\n```'
        page.locator('#jschema-input').fill(schema);page.locator('#json-input').fill(source)
        page.locator('#jr-preview').click();expect(page.locator('#json-input')).to_have_value(source)
        candidate=page.locator('#jr-complete').text_content()
        page.locator('#jr-schema').click();r=report(page)
        assert r['valid'] is False and r['issues'][0]['instancePath']=='/count'
        expect(page.locator('#json-input')).to_have_value(candidate);expect(page.locator('#jschema-input')).to_have_value(schema)
        assert page.url==url and selected(page,'#json-input')!='0'
        page.locator('[data-schema-locate=instance]').click();assert selected(page,'#json-input')=='1'
        page.locator('#json-input').fill('{"count":}');expect(page.locator('#jr-schema')).to_be_disabled();expect(page.locator('#jschema-report')).to_have_text('')
        page.locator('#jr-preview').click();expect(page.locator('#jr-schema')).to_be_disabled()
        # Exact values flow through unchanged, including numbers unsupported by the schema engine.
        page.locator('#json-input').fill('```json\n{"id":9007199254740993,}\n```');page.locator('#jr-preview').click();page.locator('#jr-schema').click()
        r=report(page);assert r['state']=='precision-unsupported' and r['valid'] is None
        assert '9007199254740993' in page.locator('#json-input').input_value()
        # A source edit during a held worker response cannot resurrect a repair verdict.
        delayed=ctx.new_page()
        delayed.add_init_script('''(()=>{const Native=Worker;window.Worker=class extends Native{set onmessage(handler){super.onmessage=event=>{if(event.data.type==='result')window.releaseHandoffResult=()=>handler(event);else handler(event);};}};})();''')
        delayed.goto(base+'/json-minify/');expect(delayed.locator('#jr-preview')).to_be_enabled()
        delayed.locator('#json-input').fill('```json\n{"count":2,}\n```');delayed.locator('#jr-preview').click();delayed.locator('#jr-schema').click()
        delayed.wait_for_function('typeof window.releaseHandoffResult==="function"');delayed.locator('#json-input').fill('{"new":true}');delayed.evaluate('window.releaseHandoffResult()')
        expect(delayed.locator('#jschema-report')).to_have_text('');delayed.close()

        page.goto(base+'/json-compare/');expect(page.locator('#compare-run')).to_be_enabled();url=page.url
        page.locator('.workspace-task-links a[href="#json-schema"]').click();expect(page.locator('#jschema-input')).to_be_visible()
        page.locator('#patch-schema-validation>summary').click()
        # Empty tray cannot be checked, including when its schema changes.
        page.locator('#patch-schema-validation>summary').click();expect(page.locator('#jschema-run')).to_be_disabled()
        page.locator('#jschema-input').fill(schema);expect(page.locator('#jschema-run')).to_be_disabled()
        task(page,'patch');left='{"count":1,"id":"001"}';right='{"count":2,"id":"001"}'
        page.locator('#compare-left').fill(left);page.locator('#compare-right').fill(right);page.locator('#jpatch-generate').click()
        full=page.locator('#jpatch-result').text_content();ops=page.locator('#jpatch-input').input_value()
        page.locator('#jpatch-schema').click();expect(page.locator('#patch-schema-instance')).to_have_value(full)
        expect(page.locator('#jschema-input')).to_be_focused();expect(page.locator('#patch-schema-instance')).to_have_attribute('readonly','')
        expect(page.locator('#compare-left')).to_have_value(left);expect(page.locator('#compare-right')).to_have_value(right)
        expect(page.locator('#jschema-report')).to_have_text('');check(page,True)
        page.locator('[data-copy=jschema-report]').click();assert json.loads(page.evaluate('navigator.clipboard.readText()'))['valid']
        with page.expect_download() as pending:page.locator('#jschema-download').click()
        pending.value.save_as(OUT/'handoff-report.json');assert json.loads((OUT/'handoff-report.json').read_text())['valid']
        # Task switches preserve staged data and verdict; editing the other patch has no effect.
        task(page,'merge');page.locator('#jmp-input').fill('{"other":true}')
        expect(page.locator('#patch-schema-instance')).to_have_value(full);expect(page.locator('#jschema-report')).not_to_have_text('')
        task(page,'compare');expect(page.locator('#patch-schema-instance')).to_have_value(full)
        task(page,'patch');expect(page.locator('#jpatch-input')).to_have_value(ops)
        page.locator('#jpatch-input').fill('[]');expect(page.locator('#patch-schema-instance')).to_have_value('');expect(page.locator('#jschema-report')).to_have_text('');expect(page.locator('#jschema-run')).to_be_disabled()
        # Validate data after the truncated display boundary and locate it in the complete source.
        left=json.dumps({'message':'x'*30000,'tail':0},separators=(',',':'));page.locator('#compare-left').fill(left);page.locator('#jpatch-apply').click()
        assert 'Display truncated' in page.locator('#jpatch-output').input_value()
        page.locator('#jpatch-schema').click();assert page.locator('#patch-schema-instance').input_value()==left
        page.locator('#jschema-input').fill('{"properties":{"tail":{"const":1}}}');r=check(page,False);assert r['issues'][0]['instancePath']=='/tail'
        page.locator('[data-schema-locate=instance]').click();assert selected(page,'#patch-schema-instance')=='0'
        # Source edits and rule changes clear staged results, even outside their task tab.
        page.locator('#compare-right').fill('{"new":true}');expect(page.locator('#patch-schema-instance')).to_have_value('')
        page.locator('#jpatch-apply').click();page.locator('#jpatch-schema').click();check(page,False)
        page.locator('#compare-shared-rules>summary').click();page.locator('#compare-ignore-paths').fill('/message');expect(page.locator('#patch-schema-instance')).to_have_value('')
        page.locator('#compare-ignore-paths').fill('')
        # Root absence is not JSON null. Full exports remain available above the schema input cap.
        page.locator('#jpatch-input').fill('[{"op":"remove","path":""}]');page.locator('#jpatch-apply').click();expect(page.locator('#jpatch-schema')).to_be_disabled();expect(page.locator('#jpatch-schema-note')).to_contain_text('no document')
        page.locator('#compare-left').fill(json.dumps({'chunk':'x'*520000},separators=(',',':')));page.locator('#jpatch-input').fill('[{"op":"copy","from":"/chunk","path":"/other"}]');page.locator('#jpatch-apply').click()
        expect(page.locator('#jpatch-schema')).to_be_disabled();expect(page.locator('#jpatch-schema-note')).to_contain_text('1,000,000');expect(page.locator('#jpatch-download-result')).to_be_enabled()
        task(page,'merge');page.locator('#compare-left').fill('{"count":2}');page.locator('#jmp-input').fill('null');page.locator('#jmp-apply').click();page.locator('#jmp-schema').click()
        expect(page.locator('#patch-schema-instance')).to_have_value('null');page.locator('#jschema-input').fill('{"type":"null"}');check(page,True)
        page.locator('#patch-schema-clear').click();expect(page.locator('#patch-schema-instance')).to_have_value('');expect(page.locator('#jschema-run')).to_be_disabled();expect(page.locator('#jmp-result')).to_have_text('null')
        page.locator('#jmp-schema').click();page.locator('#jmp-input').fill('{}');expect(page.locator('#patch-schema-instance')).to_have_value('')
        page.locator('#compare-left').fill(json.dumps({'chunk':'x'*520000},separators=(',',':')));page.locator('#jmp-input').fill(json.dumps({'other':'x'*520000},separators=(',',':')));page.locator('#jmp-apply').click()
        expect(page.locator('#jmp-schema')).to_be_disabled();expect(page.locator('#jmp-schema-note')).to_contain_text('1,000,000');expect(page.locator('#jmp-download-result')).to_be_enabled()
        # Public validation examples do not overwrite comparison documents or patch results.
        original=[page.locator('#compare-'+side).input_value() for side in ['left','right']];patch_result=page.locator('#jmp-result').text_content()
        page.locator('#jschema-example-invalid').click();r=report(page);assert r['valid'] is False
        assert original==[page.locator('#compare-'+side).input_value() for side in ['left','right']]
        expect(page.locator('#jmp-result')).to_have_text(patch_result)
        # A staged patch worker result held before source editing stays invalidated.
        delayed=ctx.new_page();delayed.add_init_script('''(()=>{const Native=Worker;window.Worker=class extends Native{set onmessage(handler){super.onmessage=event=>{if(event.data.type==='result')window.releaseHandoffResult=()=>handler(event);else handler(event);};}};})();''')
        delayed.goto(base+'/json-compare/#json-patch');expect(delayed.locator('#jpatch-apply')).to_be_enabled();delayed.locator('#jpatch-apply').click();delayed.locator('#jpatch-schema').click();delayed.locator('#jschema-run').click()
        delayed.wait_for_function('typeof window.releaseHandoffResult==="function"');delayed.locator('#jpatch-input').fill('[{"op":"test","path":"/id","value":"001"}]');delayed.evaluate('window.releaseHandoffResult()')
        expect(delayed.locator('#jschema-report')).to_have_text('');expect(delayed.locator('#patch-schema-instance')).to_have_value('');delayed.close()
        # Pending source/schema files cannot produce a verdict from an old staged result.
        page.evaluate('''()=>{const native=File.prototype.arrayBuffer;File.prototype.arrayBuffer=async function(){if(this.name==='slow.json')await new Promise(resolve=>window.releaseResultRead=resolve);const value=await native.call(this);window.resultReadDone=true;return value;};}''')
        page.locator('#compare-left').fill('{"count":2}');page.locator('#jmp-input').fill('{}');page.locator('#jmp-apply').click();page.locator('#jmp-schema').click()
        page.locator('#compare-left-file').set_input_files({'name':'slow.json','mimeType':'application/json','buffer':b'{"count":0}'})
        expect(page.locator('#jschema-run')).to_be_disabled();expect(page.locator('#jmp-schema')).to_be_disabled();expect(page.locator('#patch-schema-instance')).to_have_value('')
        page.evaluate('window.releaseResultRead()');page.wait_for_function('window.resultReadDone');expect(page.locator('#jschema-report')).to_have_text('')
        assert page.url.endswith('#merge-patch') and set(page.evaluate('Object.keys(localStorage)'))<={'parsecove.theme.v1'}
        # Same new controls and result states in both themes and small/large viewports.
        scan=(ROOT/'tests/theme_contrast.js').read_text()
        for width in [320,390,768,1440]:
            for theme in ['light','dark']:
                page.set_viewport_size({'width':width,'height':1000});page.goto(base+'/json-compare/#merge-patch');expect(page.locator('#jmp-apply')).to_be_enabled();page.locator(f'[data-site-theme="{theme}"]').click()
                page.locator('#jmp-input').fill('null');page.locator('#jmp-apply').click();page.locator('#jmp-schema').click();page.locator('#jschema-input').fill('{"type":"object"}');check(page,False)
                assert page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),(width,theme)
                contrast=page.evaluate(scan);assert not contrast['failures'],(width,theme,contrast['failures']);contrasts.append(contrast['checks']);layouts.append([width,theme])
                if width in [390,1440]:page.locator('#patch-schema-validation').screenshot(path=str(OUT/f'handoff-{theme}-{width}.png'))
        ctx.close()
        nojs=browser.new_context(java_script_enabled=False,reduced_motion='reduce');nojs.route('**/*',guard);static=nojs.new_page();static.goto(base+'/json-compare/');static.locator('#patch-schema-validation>summary').click();expect(static.locator('#jschema-run')).to_be_disabled();expect(static.locator('#jpatch-schema')).to_be_disabled();nojs.close();browser.close()
finally:
    server.shutdown();server.server_close()
assert not errors and not external and not mutations,(errors,external,mutations)
r={'repair_adoption_and_schema_verdict':True,'complete_result_not_truncated_preview':True,'sources_retained_and_examples_separate':True,'task_switch_retention_and_origin_invalidation':True,'root_absence_vs_null_and_output_cap':True,'worker_and_file_race_guards':True,'local_only_no_input_persistence':True,'responsive_theme_layouts':len(layouts),'contrast_checks':sum(contrasts),'page_errors':errors,'external_requests':external,'input_uploads':mutations}
(OUT/'handoff-browser.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
