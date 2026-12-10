"""Public page sharing, allowlisted examples and reproducible social artwork."""
from pathlib import Path
import hashlib
import html
import json
import re
import textwrap
from embed_pages import embed_settings, embed_panel
from decision_guides import FIXTURES as DECISION_FIXTURES

ORIGIN = 'https://parsecove.com'
CARDS = {}
PUBLIC_EXAMPLES = {
    'css-clamp-generator': [('guide-fluid','Fluid type: 16px to 24px')],
    'json-compare': [('guide-'+c['id'],c['label']) for c in DECISION_FIXTURES['compare']],
    'unix-timestamp-converter': [('seconds','Timestamp in seconds'),('milliseconds','Timestamp in milliseconds')],
    'base64': [('one-byte','One-byte Base64'),('unpadded','Valid unpadded Base64'),('bad-padding','Invalid padding'),('bad-character','Invalid alphabet character'),('url-safe','URL-safe alphabet'),('trailing-bits','Non-canonical trailing bits')],
    'base64url-decode': [('emoji','Unicode text'),('json','A public JSON record'),('binary','Binary bytes, not UTF-8')],
    'base64-to-image': [('png','Public PNG image'),('jpeg','Public JPEG image'),('webp','Public WebP image')],
    'image-to-base64': [('png','Public PNG image'),('jpeg','Public JPEG image'),('webp','Public WebP image')],
}
ART_EXAMPLES = {
    'guides/css-clamp-fluid-typography': ['400px: 16px  /  1200px: 24px', 'Derive the rule. Test root and viewport changes.'],
    'guides/compare-json-files': ['/status changed  /  /receipt added', 'Read paths, types and exact numeric values.'],
    'unix-timestamp-converter': ['1700000000 seconds', '2023-11-14 22:13:20 UTC'],
    'px-to-rem': ['24px / 16px root = 1.5rem', 'Set the root size. Keep the units clear.'],
    'rem-to-px': ['1.5rem x 16px root = 24px', 'One value or a complete spacing scale.'],
    'base64': ['Hello  /  SGVsbG8=', 'UTF-8 text and explicit alphabets.'],
    'base64url-decode': ['8J-YgA  /  F0 9F 98 80', 'Inspect text and original bytes.'],
    'base64-to-image': ['data:image/png;base64,...', 'Preview and download original image bytes.'],
    'image-to-base64': ['PNG, JPEG, GIF and WebP', 'Create a data URL on your device.'],
    'hex-to-rgb': ['#244CDA  /  rgb(36, 76, 218)', 'Read channels and embedded alpha.'],
    'hex-to-rgba': ['#244CDA + alpha 0.5', 'rgba(36, 76, 218, 0.5)'],
    'hex-to-text': ['48 65 6C 6C 6F  /  Hello', 'Inspect bytes before interpreting text.'],
    'text-to-binary': ['A  /  01000001', 'UTF-8 text as complete 8-bit byte groups.'],
    'json-unescape': [r'{\"id\":\"001\"}', 'Decode one identified JSON string layer.'],
    'yaml-to-json': ['id: "001"  /  {"id":"001"}', 'Keep supported values and explicit types.'],
    'csv-to-json': ['id,name  /  001,Ada', '{"id":"001","name":"Ada"}'],
    'json-minify': ['{ "id": "001" }  /  {"id":"001"}', 'Format, minify and validate one document.'],
    'json-to-json-schema': ['{"id":"001"}  ->  id: string', 'Infer from samples. Verify the draft.'],
    'json-compare': ['{"id":"001"}  /  {"id":"002"}', 'Compare values by their paths.'],
    'css-clamp-generator': ['clamp(1rem, 0.5rem + 2vw, 2rem)', 'Choose your root and viewport endpoints.'],
    'html-encode-decode': ['A&B  /  A&amp;B', 'Choose the HTML text or attribute context.'],
    'url-encode-decode': ['a b+c  /  a%20b%2Bc', 'Components, full URIs and form values.'],
    'uuid-generator': ['xxxxxxxx-xxxx-4xxx-[8|9|a|b]xxx-xxxxxxxxxxxx', 'Generate v4/v7. Validate formats and decode time fields.'],
    'jsonl-viewer': ['{"id":"001"}', 'Inspect records. Export JSON or object-record CSV.'],
    'url-parser': ['https://example.com/path?q=tea#section', 'Inspect components and query parameters.'],
    'remove-duplicate-lines': ['Ada / Lin / Ada  ->  Ada / Lin', 'Choose explicit text comparison rules.'],
    'regex-tester': [r'id=(?<id>\d+)', 'Inspect captures and replacement output.'],
    'guides/utf8-bom': ['EF BB BF 41  /  41', 'Inspect a signature. Preserve the payload.'],
    'guides/utf8-bytes-characters': ['A / 41 / 01000001 / QQ==', 'Characters, bytes and representations.'],
    'guides/javascript-regex-capture-groups': [r'id=(?<id>\d+)  /  user-$<id>', 'Complete matches, captures and replacement.'],
    'guides/rem-vs-em': ['Root 16px: 1.5rem = 24px', 'Inherited size changes em.'],
    'guides/save-base64-image': ['data:image/png;base64,...', 'Save the original image bytes.'],
    'guides/unix-timestamp-seconds-vs-milliseconds': ['1700000000 s  /  1700000000000 ms', 'One instant. Two explicit units.'],
    'guides/fix-invalid-base64': ['Zg== is valid  /  Zg= has invalid padding', 'Check bytes before decoding as UTF-8.'],
    'guides/yaml-vs-json': ['id: "001"  /  {"id":"001"}', 'Compare types, comments and conversion.'],
    'guides/json-double-encoding': [r'"{\"id\":\"001\"}"', 'Identify the source type and one string layer.'],
    'guides/json-parse-errors': ['{"id":001} invalid  /  {"id":"001"} valid', 'Keep exact IDs as strings.'],
    'guides/csv-json-jsonl': ['id,name  /  001,Ada', '{"id":"001","name":"Ada"}'],
    'guides/url-encoding-query-parameters': ['a b+c  /  a+b%2Bc', 'A form value can preserve a literal plus.'],
    'data-format-tools': ['id: "001"  /  {"id":"001"}', 'Choose formats and explicit type rules.'],
    'css-tools': ['24px / 16px root = 1.5rem', '#244CDA + alpha 0.5'],
    'encoding-tools': ['A&B  /  A%26B  /  QSZC', 'Text, URI components and encoded bytes.'],
}


def cover_svg(card):
    title = textwrap.wrap(card['title'], 34, break_long_words=False, break_on_hyphens=False)
    if len(title) > 4:
        raise ValueError('Social title needs a shorter layout: '+card['title'])
    title_nodes = ''.join(f'<text x="72" y="{180+i*60}" font-size="56" font-weight="700">{html.escape(line)}</text>' for i,line in enumerate(title))
    samples = ''.join(f'<text x="96" y="{465+i*38}" font-family="DejaVu Sans Mono,monospace" font-size="23">{html.escape(line)}</text>' for i,line in enumerate(card['examples']))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630" viewBox="0 0 1200 630"><rect width="1200" height="630" fill="#f5f7fc"/><rect x="1088" width="112" height="630" fill="#edf1ff"/><g font-family="Arial,sans-serif" fill="#19263c"><rect x="72" y="42" width="54" height="54" rx="13" fill="#244cda"/><text x="83" y="82" fill="#fff" font-size="44" font-weight="700">p</text><circle cx="114" cy="80" r="4" fill="#baff70"/><text x="144" y="79" font-size="30" font-weight="700">ParseCove</text><text x="1128" y="76" text-anchor="end" font-size="17" letter-spacing="1.5" fill="#52637c">{html.escape(card['category'].upper())}</text>{title_nodes}<text x="74" y="408" font-size="16" letter-spacing="1.6" fill="#52637c">PUBLIC EXAMPLE</text><rect x="72" y="427" width="1056" height="109" rx="14" fill="#fff" stroke="#dfe5ef"/>{samples}<text x="74" y="589" font-size="22" fill="#52637c">{html.escape(card['display_url'])}</text><text x="1128" y="589" text-anchor="end" font-size="16" letter-spacing="1" fill="#244cda">MADE FOR DEVELOPERS</text></g></svg>'''


def page_share_data(slug, title, description, kind, category):
    base = kind == 'page'
    key = 'parsecove' if base else slug.replace('/', '-')
    route = '/' if slug == 'home' else '/'+slug+'/'
    card = {'key':key, 'title':'Small tools. Clear headspace.' if base else title,
            'category':'Developer toolbox' if base else category,
            'display_url':'parsecove.com' if base else 'parsecove.com'+route,
            'examples':['Data formats. Encoding. CSS. Time.', 'Fast, free and local.'] if base else ART_EXAMPLES.get(slug, ['Worked examples. Clear assumptions.', 'Use the connected tools to check your values.'])}
    CARDS[key] = card
    path = '/assets/share/cards/'+key+'.png'
    return {'kind':kind,'title':title,'description':description,'url':ORIGIN+route,
            'cover':path,'cover_alt':card['title']+' — ParseCove. Public developer example.',
            'examples':[{'value':value,'label':label} for value,label in PUBLIC_EXAMPLES.get(slug,[])],
            'embed':embed_settings(slug) if kind=='tool' else None}


def share_meta(data):
    image = ORIGIN+data['cover']
    values = [('property','og:image',image),('property','og:image:secure_url',image),
              ('property','og:image:type','image/png'),('property','og:image:width','1200'),
              ('property','og:image:height','630'),('property','og:image:alt',data['cover_alt']),
              ('name','twitter:card','summary_large_image'),('name','twitter:title',data['title']+' | ParseCove'),
              ('name','twitter:description',data['description']),('name','twitter:image',image),
              ('name','twitter:image:alt',data['cover_alt'])]
    return ''.join(f'<meta {attribute}="{name}" content="{html.escape(value,quote=True)}">' for attribute,name,value in values)


def share_heading(body, data):
    label = 'Share guide' if data['kind']=='guide' else 'Share tool'
    embed_link = '<a class="button embed-shortcut" href="#embed-calculator">Embed</a>' if data['embed'] else ''
    icon = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 10.5 6.8-4M8.6 13.5l6.8 4"/></svg>'
    return re.sub(r'(<h1(?:\s[^>]*)?>[\s\S]*?</h1>)', lambda m: '<div class="page-title-row">'+m[1]+'<button type="button" class="button share-trigger" aria-haspopup="dialog" aria-controls="share-dialog" disabled>'+icon+label+'</button>'+embed_link+'</div><noscript><p class="hint">Copy this page’s address to share it. Your inputs are not part of the link.</p></noscript>', body, count=1)


def share_dialog(data):
    payload = json.dumps(data, ensure_ascii=True).replace('<', r'\u003c')
    tabs=[('share','Share','share-panel')]
    if data['embed']:tabs.append(('embed','Embed','share-embed-panel'))
    tabs.extend([('cite','Cite','share-cite-panel'),('export','Export','share-export-panel')])
    tab_markup=''.join(f'<button type="button" role="tab" id="share-tab-{key}" aria-selected="{str(key=="share").lower()}" aria-controls="{panel}" tabindex="{0 if key=="share" else -1}">{label}</button>' for key,label,panel in tabs)
    examples=''.join('<option value="'+e['value']+'">'+html.escape(e['label'])+'</option>' for e in data['examples'])
    embedded=embed_panel() if data['embed'] else ''
    return f'''<dialog id="share-dialog" class="share-dialog" aria-labelledby="share-heading" aria-describedby="share-privacy">
<div class="share-dialog-top"><div class="share-dialog-head"><div><h2 id="share-heading">Share this {data['kind']}</h2><p id="share-page-title">{html.escape(data['title'])}</p></div><button type="button" id="share-close" class="icon-button" aria-label="Close sharing">×</button></div><div class="share-tabs" role="tablist" aria-label="Sharing options">{tab_markup}</div></div>
<div class="share-dialog-content"><section id="share-panel" role="tabpanel" aria-labelledby="share-tab-share"><p id="share-privacy" class="share-privacy"><strong>Your inputs stay private.</strong> Share this page or a fixed public example. Current inputs and results are never included.</p><div id="share-example-field" hidden><label for="share-example">Page or public example</label><select id="share-example"><option value="">Page only</option>{examples}</select></div><div class="share-link-box"><label for="share-url">Share link</label><textarea id="share-url" class="mono" rows="2" readonly spellcheck="false"></textarea><div class="share-actions"><button type="button" class="button primary" id="share-copy-link">Copy link</button><button type="button" class="button" id="share-native" hidden>Share with device</button></div></div><p class="share-section-label">Send a link</p><div class="share-destinations" role="group" aria-label="Share destinations"><a data-share-destination="x" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer" aria-label="Share on X (opens a new tab)">X</a><a data-share-destination="linkedin" target="_blank" rel="noopener noreferrer" referrerpolicy="no-referrer" aria-label="Share on LinkedIn (opens a new tab)">LinkedIn</a><a data-share-destination="email" aria-label="Open an email draft">Email</a></div><p class="share-note">Review the draft in your chosen app before sending.</p><details class="share-preview"><summary>Public share image</summary><img src="{data['cover']}" alt="{html.escape(data['cover_alt'],quote=True)}" width="1200" height="630" loading="lazy"><p>A fixed public example, without your input or results. <a href="{data['cover']}" download>Download PNG</a></p></details></section>
{embedded}<section id="share-cite-panel" role="tabpanel" aria-labelledby="share-tab-cite" hidden><p id="cite-intro" class="share-panel-intro">Link to this page from a README, documentation or an article. References always use the main page, without your inputs or results.</p><label for="share-cite-format">Reference format</label><select id="share-cite-format"><option value="markdown">Markdown</option><option value="html">HTML link</option><option value="text">Plain text</option></select><label id="share-cite-label" for="share-markdown">Markdown link</label><textarea id="share-markdown" class="mono" rows="4" readonly spellcheck="false"></textarea><button type="button" class="button primary" id="share-copy-markdown">Copy Markdown</button><p class="share-note">A source link you can edit to match your publication's style.</p></section><section id="share-export-panel" role="tabpanel" aria-labelledby="share-tab-export" hidden><p id="export-intro" class="share-panel-intro">Save a page summary and source reference for your README, documentation or article. These public resources do not include your inputs or results.</p><label for="share-export-format">Text file format</label><select id="share-export-format"><option value="markdown">Markdown (.md)</option><option value="text">Plain text (.txt)</option></select><label for="share-export-text">File preview</label><textarea id="share-export-text" class="mono" rows="5" readonly spellcheck="false"></textarea><p id="share-export-filename" class="share-export-filename"></p><div class="share-actions"><button type="button" class="button primary" id="share-export-download">Download .md</button><button type="button" class="button" id="share-export-copy">Copy text</button></div><div class="share-export-cover"><img src="{data['cover']}" alt="{html.escape(data['cover_alt'],quote=True)}" width="1200" height="630" loading="lazy"><div><h3>Public cover image</h3><p>1200 × 630 PNG with a fixed public example.</p><a class="button" id="share-export-cover" href="{data['cover']}" download>Download PNG</a></div></div><p class="share-note">Files use this page's main link, regardless of the public example chosen in Share.</p></section></div>
<p id="share-status" class="share-status" role="status" aria-live="polite" aria-atomic="true"></p></dialog><script type="application/json" id="share-page-data">{payload}</script>'''


def write_cover_sources(dist):
    root = Path(dist)/'assets/share'
    (root/'sources').mkdir(parents=True, exist_ok=True)
    rows = []
    for key,card in sorted(CARDS.items()):
        svg = cover_svg(card)
        (root/'sources'/f'{key}.svg').write_text(svg)
        rows.append({**card, 'source':'sources/'+key+'.svg','png':'cards/'+key+'.png',
                     'source_sha256':hashlib.sha256(svg.encode()).hexdigest(),'width':1200,'height':630})
    (root/'cards-manifest.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
