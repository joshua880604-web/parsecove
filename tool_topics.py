"""Render topic sections on the existing tool page, without another canonical URL."""
import html,json
from tool_topic_content import TOPICS,CASES
from tool_topic_peers import PEERS,REVIEWED
from tool_topic_positioning import CHOOSE

def text(value):return html.escape(str(value),quote=True)
def display(value):return value if isinstance(value,str) else json.dumps(value,ensure_ascii=False,indent=2)
def block(label,key,value,copyable=True,copy_label=None):
    button=f'<button class="button small" data-copy="{key}">{text(copy_label or "Copy "+label.lower())}</button>' if copyable else ''
    return f'<div class="topic-example"><div class="result-head"><h3>{text(label)}</h3>{button}</div><pre id="{key}" class="topic-code" tabindex="0"><code>{text(display(value))}</code></pre></div>'

def topic_sections(slug):
    p=TOPICS[slug];c=CASES[slug]
    nav='<nav class="topic-nav" aria-label="On this tool page"><strong>On this page</strong>'+''.join(f'<a href="#{key}">{label}</a>' for key,label in [('topic-overview','Overview'),('topic-tool','Use the tool'),('topic-case','Worked case'),('topic-value','When it helps'),('topic-compare','Compare options'),('topic-how-to','Tutorial'),('topic-faq','FAQ')])+'</nav>'
    settings=c.get('settings',{})
    labels={'mode':'Mode','variant':'Alphabet','root':'Root font size (px)','precision':'Decimal places','output':'Output format','opacity':'Opacity','kind':'Input form','headers':'First row contains headers','infer':'Infer JSON types','delimiter':'Delimiter','keep':'Keep occurrence','ignoreCase':'Ignore case','trimComparison':'Trim comparison keys','removeBlank':'Remove blank lines','pattern':'Pattern body','flags':'Flags','replacement':'Replacement template','style':'Encoding style','operation':'Operation','context':'Encoding context','plusAsSpace':'Decode + as space','grouping':'Byte separator'}
    def setting(key,value):
        if isinstance(value,bool):value='on' if value else 'off'
        elif key=='delimiter' and value==',':value='comma'
        elif key=='kind' and value=='literal':value='complete JSON string literal'
        elif key=='variant' and value=='url':value='URL-safe'
        elif key=='context' and value=='component':value='one URL component'
        elif key=='grouping' and value=='space':value='space'
        return f'{labels.get(key,key)}: {value}'
    setting_line='<p class="topic-settings"><strong>Case settings:</strong> '+text(' · '.join(setting(key,value) for key,value in settings.items()))+'</p>' if settings else ''
    input_label='Input settings' if isinstance(c['input'],dict) else 'Left JSON' if 'second' in c else 'Input'
    image_source=''
    if c.get('asset'):
        image_source=f'<p><a class="button" href="{text(c["asset"])}" download>Download the public example PNG</a></p><figure class="topic-image"><img src="{text(c["asset"])}" width="320" height="180" loading="lazy" alt="Public PNG used for the worked image conversion case"><figcaption>The same bundled PNG is used by this worked case.</figcaption></figure>'
    input_block=block(input_label,'topic-case-input',c['input'],c['kind']!='image-encode','Copy settings' if isinstance(c['input'],dict) else None)
    if 'second' in c:input_block+=block('Right JSON','topic-case-second',c['second'])
    result_label='Reference format — fresh UUIDs will differ' if c['kind']=='uuid' else 'Expected summary' if isinstance(c['expected'],dict) else 'Expected result'
    guide=f'<p class="topic-follow"><a href="{text(p["guide"][0])}">{text(p["guide"][1])}</a></p>' if p.get('guide') else ''
    case='<section class="topic-section" id="topic-case"><span class="eyebrow">A COMPLETE WORKED CASE</span><h2>'+text(p['title'])+'</h2><p>'+text(p['context'])+'</p>'+setting_line+image_source+'<div class="topic-example-grid">'+input_block+block(result_label,'topic-case-result',c['expected'],copy_label='Copy reference' if c['kind']=='uuid' else 'Copy result')+'</div><p>'+text(p['interpretation'])+'</p>'+guide+'</section>'
    value='<section class="topic-section" id="topic-value"><h2>When this tool helps — and where its scope ends</h2><div class="topic-value-grid">'+''.join('<article><h3>'+text(title)+'</h3><p>'+text(body)+'</p></article>' for title,body in p['uses'])+'</div></section>'
    rows='<tr class="topic-own-option"><th scope="row"><a href="#topic-tool">ParseCove</a><span class="topic-own-label">This tool</span></th><td>'+text(p['own'])+'</td><td>'+text(CHOOSE[slug])+'<div class="topic-compare-actions"><a href="#topic-tool">Use this tool</a><a href="#topic-case">Verify the worked case</a></div></td></tr>'
    for key in p['peers']:
        name,url,description,choice=PEERS[key]
        rows+=f'<tr><th scope="row"><a href="{text(url)}" rel="noopener">{text(name)}</a></th><td>{text(description)}</td><td>{text(choice)}</td></tr>'
    compare='<section class="topic-section topic-compare" id="topic-compare"><h2>Compare tools and workflows for this task</h2><p>Choose by the input, interpretation rules and output you need. A similar tool name does not establish identical behavior.</p><p class="topic-table-hint">Scroll horizontally to compare the workflow options.</p><div class="table-wrap" tabindex="0" role="region" aria-label="Tool and workflow comparison"><table><caption>Documented alternatives and the situations they address</caption><thead><tr><th scope="col">Option</th><th scope="col">Workflow</th><th scope="col">When to consider it</th></tr></thead><tbody>'+rows+'</tbody></table></div><p class="topic-source-note">Alternative descriptions reviewed against the linked first-party pages on <time datetime="'+REVIEWED+'">1 December 2026</time>. They are descriptive comparisons, not an independent speed, privacy or accuracy benchmark. Check each provider’s current options and limits.</p></section>'
    return nav+case+value+compare

def enrich_tool_topic(slug,body):
    if slug not in TOPICS:return body
    p=TOPICS[slug]
    # These are shared, known build templates. Fail if their structure changes,
    # rather than silently appending duplicate headings or breaking controls.
    for marker in ['<div class="page-heading">','<section class="workbench','<section class="learn">','<div class="formula">','<div class="faq">']:
        assert marker in body,(slug,marker)
    assert body.count('<section class="learn">')==body.count('<div class="faq">')==1,slug
    body=body.replace('<div class="page-heading">','<div class="page-heading" id="topic-overview">',1)
    body=body.replace('<section class="workbench','<section id="topic-tool" class="workbench',1)
    body=body.replace('<div class="formula">','<ol class="topic-steps">'+''.join('<li>'+text(step)+'</li>' for step in p['steps'])+'</ol><div class="formula">',1)
    body=body.replace('<div class="faq">','<div class="faq" id="topic-faq">',1)
    if p.get('faq'):
        q,a=p['faq'];faq='<details class="topic-added-faq"><summary>'+text(q)+'</summary><p>'+text(a)+'</p></details>'
        start=body.index('<div class="faq" id="topic-faq">');end=body.index('</div></section>',start)
        body=body[:end]+faq+body[end:]
    body=body.replace('<section class="learn">',topic_sections(slug)+'<section class="learn" id="topic-how-to">',1)
    return body
