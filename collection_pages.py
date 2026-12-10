"""Scoped tool collections with task selection, comparisons and checked examples."""
from pathlib import Path
import html
import json
from encoding_collection import encoding_workflows

HUBS = [
    {'slug':'data-format-tools','label':'Data & text tools','group':'Data & text',
     'title':'Data & Text Tools — JSON, YAML, CSV & Regex',
     'heading':'Data formats, text patterns & test IDs',
     'description':'Choose browser-local JSON, YAML and CSV tools, inspect JSONL, test regex, clean repeated lines or generate UUIDs. Compare input rules and worked examples.',
     'guides':['guides/compare-json-files','guides/yaml-vs-json','guides/json-double-encoding','guides/json-parse-errors','guides/csv-json-jsonl','guides/javascript-regex-capture-groups'],
     'tasks':[
         {'id':'infer-schema','label':'Generate JSON Schema from JSON samples','tool':'json-to-json-schema','reason':'Infer types from a JSON document or explicit JSONL samples, inspecting all supported array items.','rule':'Required fields are opt-in. Every sample is checked against the inferred draft; examples do not establish a complete business contract.'},
         {'id':'query-json','label':'Query and extract JSON values with JSONPath','tool':'json-minify','anchor':'jsonpath','reason':'Filter arrays, follow nested keys or search recursively; inspect matching source values and their locations.','rule':'A documented query subset with no functions, regex or unions. Tree nodes can copy an exact JSONPath; loading it does not run the query.'},
         {'id':'format','label':'Format, minify or validate a JSON document','tool':'json-minify','reason':'Change the layout of one JSON document while retaining original number tokens and string escapes.','rule':'Strict JSON; duplicate keys and malformed Unicode are rejected. This is syntax checking, not JSON Schema validation.'},
         {'id':'source-path','label':'Inspect an exact JSON source path','tool':'json-minify','anchor':'json-tree-case','reason':'Open the complete escaped-path case, then choose Load and inspect this example to find its original source token.','rule':'The public case replaces the input only when explicitly loaded. The tree copies numeric spellings without converting them through JavaScript Number.'},
         {'id':'yaml','label':'Convert YAML and JSON configuration','tool':'yaml-to-json','reason':'Convert supported YAML 1.2 core values to JSON, or JSON back to YAML.','rule':'Comments and source layout are not retained. Unsupported tags, duplicate keys and unsafe numeric integers are rejected.'},
         {'id':'csv','label':'Turn CSV rows into JSON or JSON Lines','tool':'csv-to-json','reason':'Choose object records or array rows, keep cells as strings by default, then download JSON or JSONL.','rule':'JSONL is an output option. The reverse CSV mode accepts one JSON array, not JSONL records.'},
         {'id':'order-items','label':'Turn a nested order array into CSV rows','tool':'csv-to-json','anchor':'json-csv-expand-case','reason':'Start with the complete order-item case, then explicitly load its parent/item paths and array policies.','rule':'Only one array expands. Source record numbers and item indexes remain explicit; empty and missing arrays follow the selected policies.'},
         {'id':'jsonl','label':'View JSONL records and locate invalid source lines','tool':'jsonl-viewer','reason':'Read JSON Lines by source line, search records and export JSONL, a JSON array or object-record CSV.','rule':'Blank lines, duplicate keys and invalid records are reported. All records must be valid for full export; number tokens stay exact.'},
         {'id':'indexed-jsonl','label':'Index a local JSONL file up to 50 MB','tool':'jsonl-viewer','anchor':'jsonl-file-workflow','reason':'Choose a local UTF-8 JSONL/NDJSON file and browse its indexed records without filling the editable text area.','rule':'Module workers are required. Limits include 100,000 physical lines and 1 MB per record; any invalid record blocks data exports.'},
         {'id':'search-jsonl','label':'Search complete records in a local JSONL file','tool':'jsonl-viewer','anchor':'jf-search-area','reason':'Search literal source text across complete UTF-8 records, including beyond the visible previews, then combine matches with a status filter.','rule':'Search does not decode JSON escapes or change data exports. Invalid UTF-8 and oversized records are disclosed as not searched; jumps retain original record numbers.'},
         {'id':'compare','label':'Compare values in two JSON documents','tool':'json-compare','reason':'Find added, removed and changed values by path, ignoring object display order.','rule':'Arrays compare by index by default; choose keyed or unordered matching explicitly. Numbers compare exactly. The bounded report is not an automatic patch.'},
         {'id':'keyed-review','label':'Compare reordered API records by ID','tool':'json-compare','anchor':'compare-keyed-case','reason':'Open the keyed API review case, then load both public documents and their explicit comparison rules.','rule':'Keyed matching uses one selected object array and a unique string/number item key. Report locations retain original left/right indexes.'},
         {'id':'string','label':'Decode one known JSON string layer','tool':'json-unescape','reason':'Unescape a complete quoted JSON string or escaped string content before inspecting its resulting value.','rule':'This handles a string layer, not a whole object. It does not recursively decode every field.'},
         {'id':'uuid','label':'Generate UUID v4/v7 for test records','tool':'uuid-generator','reason':'Create a bounded v4/v7 batch, validate UUID lists and decode standard v1/v6/v7 time fields.','rule':'Web Crypto supplies the random values. Case and output changes preserve the batch; a UUID does not provide an absolute uniqueness guarantee.'},
         {'id':'lines','label':'Remove repeated items from a plain-text line list','tool':'remove-duplicate-lines','reason':'Keep first or last matching physical lines in source order. Set case, surrounding-whitespace and blank-line rules explicitly.','rule':'Retained text is unchanged. Line comparison does not understand quoted CSV records, JSON value equality or equivalent URLs; review the source format before removing lines.'},
         {'id':'regex','label':'Test JavaScript regex matches, captures and replacement','tool':'regex-tester','reason':'Inspect a pattern against text, compare UTF-16 ranges and preview JavaScript replacement strings with explicit flags.','rule':'JavaScript syntax and browser support apply. Runs start at lastIndex 0, have a time limit and use bounded reports; regex matching does not parse JSON, CSV or HTML.'},
     ]},
    {'slug':'css-tools','label':'CSS tools','group':'CSS & layout',
     'title':'CSS Tools — Units, Fluid Typography & Color',
     'heading':'CSS units, fluid type & color',
     'description':'Choose PX/REM and HEX/RGBA converters or generate fluid font-size CSS. Compare root-size, viewport and alpha rules, with complete worked examples.',
     'guides':['guides/rem-vs-em','guides/css-clamp-fluid-typography'],
     'tasks':[
         {'id':'px','label':'Convert pixel measurements to rem','tool':'px-to-rem','reason':'Use the computed root font size to convert one pixel value or a list into rem.','rule':'Enter numeric values, not a whole stylesheet. The root size is explicit; 16px is an example rather than a universal value.'},
         {'id':'rem','label':'Convert rem values back to pixels','tool':'rem-to-px','reason':'Check what a rem value becomes at a chosen root size, including batch values.','rule':'A different root changes the pixel result. em, viewport units and percentages need different reference rules.'},
         {'id':'fluid','label':'Generate a fluid font-size rule','tool':'css-clamp-generator','reason':'Interpolate font sizes across two viewport widths, then copy a clamp() expression in px or rem.','rule':'rem output matches endpoint sizes at the reference root. Root changes can move the breakpoints; test real zoom in your layout.'},
         {'id':'rgb','label':'Read HEX channels or convert RGB back to HEX','tool':'hex-to-rgb','reason':'Inspect red, green, blue and an optional encoded alpha byte; reverse separate channel values to HEX.','rule':'An 8-digit CSS HEX value stores alpha last. Decimal alpha displayed from a byte is rounded.'},
         {'id':'alpha','label':'Add an explicit decimal opacity to HEX','tool':'hex-to-rgba','reason':'Choose opacity for a 3- or 6-digit HEX color and preview the RGBA color over light and dark backgrounds.','rule':'RGBA keeps your chosen decimal opacity. Its nearest 8-digit HEX alpha can differ slightly; an input alpha byte takes precedence.'},
     ]},
    {'slug':'encoding-tools','label':'Encoding & URL tools','group':'Encoding, URLs & images',
     'title':'Encoding Tools — Binary, Base64, HEX & URLs',
     'heading':'Encoding, byte inspection & Base64 images',
     'description':'Choose browser-local binary, Base64, HEX, URL and HTML encoding tools. Inspect UTF-8 bytes, query components and image representations with complete examples.',
     'guides':['guides/fix-invalid-base64','guides/save-base64-image','guides/url-encoding-query-parameters','guides/utf8-bytes-characters','guides/utf8-bom'],
     'tasks':[
         {'id':'text','label':'Encode text as Base64 or decode it back','tool':'base64','reason':'Convert UTF-8 text to Base64, or decode a standard or URL-safe Base64 string into readable text.','rule':'Decoded bytes must be valid UTF-8. Encoding represents bytes; it does not encrypt or authenticate them.'},
         {'id':'bytes','label':'Inspect Base64URL as text, HEX or original bytes','tool':'base64url-decode','reason':'Read the URL-safe Base64 alphabet, inspect its bytes as HEX, or download the original binary data.','rule':'Base64URL uses - and _ instead of + and /. It is different from URL percent encoding; binary bytes may not be valid text.'},
         {'id':'html','label':'Encode or decode HTML character references','tool':'html-encode-decode','reason':'Represent characters such as & and < in HTML, or decode character references with an explicit text or attribute context.','rule':'Choose the HTML context and decode one known layer. Results remain text; decoding is not an HTML sanitizer.'},
         {'id':'url','label':'Encode or decode URL percent escapes','tool':'url-encode-decode','reason':'Handle a URL component, a full URI or one form value using its matching percent-encoding rules.','rule':'A + means a space only in the form-value context. This tool does not split a URL into host, path and query fields.'},
         {'id':'url-parts','label':'Inspect URL components and repeated query parameters','tool':'url-parser','reason':'Split an HTTP or HTTPS URL into components and ordered query pairs. Resolve a relative reference with an explicit base URL.','rule':'This inspects structure rather than fetching a destination. Preserve repeated names and encoded fields; select how + is decoded, and inspect errors without replacing bad bytes.'},
         {'id':'hex','label':'Convert HEX bytes and UTF-8 text','tool':'hex-to-text','reason':'Decode hexadecimal bytes into UTF-8 text, encode text as HEX, or inspect and download the original bytes.','rule':'This is a byte representation, not a hexadecimal-number calculator. Invalid UTF-8 is reported rather than silently replaced.'},
         {'id':'binary','label':'Convert UTF-8 text and 8-bit binary bytes','tool':'text-to-binary','reason':'Encode text as complete binary bytes, or decode bit segments into UTF-8. Inspect the same bytes in binary, HEX and decimal.','rule':'Each separated segment must contain whole 8-bit bytes. Non-UTF-8 data remains available as original bytes; it is not converted into replacement text or treated as a binary integer.'},
         {'id':'image','label':'Preview or download a Base64 image','tool':'base64-to-image','reason':'Decode supported image bytes from raw Base64 or a data URL, inspect dimensions and download the original file.','rule':'PNG, JPEG, GIF and WebP are supported. Decoding does not convert the image format, compress it or improve its quality.'},
         {'id':'image-text','label':'Turn a local image into Base64 or a data URL','tool':'image-to-base64','reason':'Read a local PNG, JPEG, GIF or WebP and copy Base64, a data URL, or an HTML/CSS representation.','rule':'The original image bytes stay on your device. This represents an image as text; it does not extract the words in the image.'},
     ]},
]
FIXTURES=json.loads(Path(__file__).with_name('collection-fixtures.json').read_text())


def hub_for_group(group):
    return next((h for h in HUBS if h['group']==group),None)


def hub_for_tool(slug,groups):
    return next((hub_for_group(label) for label,slugs,_ in groups if slug in slugs),None)


def hub_tools(hub,tools,groups):
    lookup={t[0]:t for t in tools}
    slugs=next(slugs for label,slugs,_ in groups if label==hub['group'])
    return [lookup[s] for s in slugs]


def collection_link(hub):
    label=hub['label'] if hub['slug']=='css-tools' else hub['label'].lower()
    return f'<p class="collection-link">Choosing a different task? <a href="/{hub["slug"]}/">Compare all {html.escape(label)}</a>.</p>'


def guide_collection_link(slug):
    hub=next((h for h in HUBS if slug in h['guides']),None)
    if not hub:return ''
    label=hub['label'] if hub['slug']=='css-tools' else hub['label'].lower()
    fluid='<p>For responsive typography, use the <a href="/css-clamp-generator/">CSS clamp font-size generator</a> to set viewport endpoints and compare root-size behavior. The <a href="/guides/css-clamp-fluid-typography/">fluid typography guide</a> derives a complete rule and tests the same CSS at two roots.</p>' if slug=='guides/rem-vs-em' else ''
    if slug=='guides/json-parse-errors':fluid+='<p>Once the original documents validate, use the <a href="/guides/compare-json-files/">JSON diff guide</a> to review paths, types, field presence and exact numeric changes.</p>'
    return f'<aside class="hub-guide-callout"><h2>Choose your next tool</h2><p>Use the <a href="/{hub["slug"]}/">{html.escape(label)} collection</a> to compare supported inputs, important assumptions and worked handoffs.</p>{fluid}</aside>'


def sample(title,identifier,value,copy):
    return '<div class="hub-sample"><div class="hub-sample-head"><h3>'+html.escape(title)+'</h3>'+copy(identifier,'Copy example')+'</div><pre><code id="'+identifier+'">'+html.escape(value)+'</code></pre></div>'


def task_href(task):
    return '/'+task['tool']+'/'+('#'+task['anchor'] if task.get('anchor') else '')

def picker(hub,lookup):
    tasks=[dict(task,title=lookup[task['tool']][1],href=task_href(task)) for task in hub['tasks']]
    first=tasks[0]
    payload=json.dumps(tasks,ensure_ascii=True).replace('<','\\u003c')
    return '<section class="hub-picker" id="choose-tool" aria-labelledby="hub-picker-title"><div><span class="eyebrow">START WITH YOUR TASK</span><h2 id="hub-picker-title">Which tool fits?</h2><label for="collection-task">What do you need to do?</label><select id="collection-task" disabled>'+''.join('<option value="'+t['id']+'">'+html.escape(t['label'])+'</option>' for t in tasks)+'</select><p class="hint">Compare the inputs and limits below before opening a tool.</p><noscript><p class="hint">Use the table for direct tool links. JavaScript enables the task selector.</p></noscript></div><div class="hub-recommendation" aria-live="polite"><span class="eyebrow">SUGGESTED TOOL</span><h3 id="collection-choice-title">'+html.escape(first['title'])+'</h3><p id="collection-choice-reason">'+html.escape(first['reason'])+'</p><p class="hub-rule" id="collection-choice-rule">'+html.escape(first['rule'])+'</p><a class="button primary" id="collection-choice-link" href="'+first['href']+'">Open '+html.escape(first['title'])+'</a></div></section><script id="collection-task-data" type="application/json">'+payload+'</script>'


def comparison(hub,lookup):
    rows=''.join('<tr><th scope="row"><a href="'+task_href(t)+'">'+html.escape(lookup[t['tool']][1])+'</a></th><td>'+html.escape(t['reason'])+'</td><td>'+html.escape(t['rule'])+'</td></tr>' for t in hub['tasks'])
    return '<section class="hub-section" id="compare-tools"><h2>Compare tools and input rules</h2><p>Match your input to the right operation. Check the type and format a tool accepts, and what its output preserves.</p><p class="table-scroll-hint">Scroll horizontally to compare all columns.</p><div class="table-wrap hub-comparison" tabindex="0" role="region" aria-label="Tool comparison"><table><thead><tr><th scope="col">Tool</th><th scope="col">Use it for</th><th scope="col">Keep in mind</th></tr></thead><tbody>'+rows+'</tbody></table></div></section>'


def data_workflows(copy):
    f=FIXTURES
    body='<section class="hub-section" id="workflows"><h2>Follow a complete data workflow</h2><p>Copy a known example, choose its explicit mode in the linked tool, and inspect the result before the next step. These pages do not transfer your pasted input through URLs.</p>'
    body+='<article class="hub-workflow" id="yaml-workflow"><h3>Configuration: YAML, then a compact JSON document</h3><p>Paste the YAML into <a href="/yaml-to-json/">YAML to JSON</a> with 2-space output. Quoting the owner ID keeps its leading zeros. Copy the JSON result into <a href="/json-minify/">JSON minify</a> to change layout, or use <a href="/json-compare/">JSON compare</a> to check it against another JSON version.</p><div class="code-grid">'+sample('Input YAML','hub-yaml-input',f['yaml']['input'],copy)+sample('After conversion and minification','hub-yaml-result',f['yaml']['compact'],copy)+'</div><p class="hint">YAML conversion preserves the supported values rather than comments or original layout. Layout-only JSON processing preserves original numeric tokens; cross-format conversion uses the stricter numeric limits documented by its converter.</p></article>'
    body+='<article class="hub-workflow" id="jsonl-workflow"><h3>Records: CSV to JSON Lines</h3><p>In <a href="/csv-to-json/">CSV to JSON</a>, keep First row contains headers enabled, leave type inference off and choose JSON Lines as the output format. The quoted CSV cell below contains a real line break.</p><div class="code-grid">'+sample('Input CSV','hub-csv-input',f['csv']['input'],copy)+sample('One JSONL record, with final LF','hub-jsonl-result',f['csv']['jsonl'],copy)+'</div><p>The embedded newline becomes <code>\\n</code> inside the JSON string. Each output record ends with LF. JSONL has no surrounding array or commas between records. For JSON compare or JSON-to-CSV input, select a JSON array instead: neither accepts a multi-record JSONL document. <a href="/csv-to-json/#csv-to-jsonl">Read the JSONL output rules</a>, then use the <a href="/jsonl-viewer/">JSONL viewer</a> to inspect records and locate invalid source lines.</p></article>'
    body+='<article class="hub-workflow" id="string-workflow"><h3>String layers: decode once, then inspect the document</h3><p>Select Complete JSON string in <a href="/json-unescape/">JSON unescape</a> and paste the quoted value below. This known example contains a document inside one string layer. Decode it once, then use <a href="/json-minify/">JSON validate or format</a> on the resulting document.</p><div class="code-grid">'+sample('Complete JSON string','hub-string-input',f['string']['input'],copy)+sample('After one known string layer','hub-string-result',f['string']['document'],copy)+'</div><p>Do not delete every backslash or repeatedly parse until a value stops changing. A string field can intentionally remain a string. The <a href="/guides/json-double-encoding/">encoding-layer guide</a> shows how to distinguish those cases.</p></article></section>'
    return body


def css_workflows(copy):
    f=FIXTURES
    body='<section class="hub-section" id="workflows"><h2>Check the assumptions in a CSS workflow</h2><article class="hub-workflow" id="units-workflow"><h3>A pixel measurement with a known root size</h3><p>For a computed root font size of 16px, enter 24 in <a href="/px-to-rem/">PX to REM</a>: <code>24 ÷ 16 = 1.5rem</code>. The <a href="/rem-to-px/">reverse converter</a> returns 24px with the same root. At a 20px root, 1.5rem becomes 30px.</p>'+sample('CSS using the converted size','hub-unit-css',f['units']['css'],copy)+'<p>This example assumes a root size; it is not a recommendation to force every user’s root to 16px. Check the computed root in your project and respect font preferences. A child’s font size is not the reference for rem. See <a href="/guides/rem-vs-em/">REM vs EM</a> for inherited and nested examples.</p></article>'
    body+='<article class="hub-workflow" id="alpha-workflow"><h3>A HEX color with decimal opacity</h3><p>Enter <code>#244cda</code> and opacity <code>0.5</code> in <a href="/hex-to-rgba/">HEX to RGBA</a>. Its channels are 36, 76 and 218, and the RGBA result keeps the chosen opacity.</p>'+sample('CSS with color alpha','hub-alpha-css',f['alpha']['css'],copy)+'<div class="hub-fact-pair"><p><strong>Chosen RGBA opacity</strong><code>0.5</code></p><p><strong>Nearest 8-digit HEX</strong><code>#244CDA80</code></p></div><p>The nearest alpha byte is 128, so reading that HEX value back gives <code>128 / 255 ≈ 0.501961</code>. It is close to 0.5, not exactly equal. Use <a href="/hex-to-rgb/">HEX to RGB</a> to inspect an encoded alpha byte or reverse separate channel values into HEX.</p><p>Color alpha changes that color, while the CSS opacity property affects the rendered element and its children. <a href="/hex-to-rgba/#alpha-vs-opacity">Compare both effects on the same child content</a> using the current color and opacity. The converters do not measure contrast or certify accessible combinations. For inherited font-size behavior, use the linked unit guide rather than interpreting color alpha as a layout setting.</p></article></section>'
    return body


def collection_pages(tools,guides,groups,card,copy,faq):
    lookup={t[0]:t for t in tools};guide_lookup={g['slug']:g for g in guides};pages=[]
    for hub in HUBS:
        members=hub_tools(hub,tools,groups)
        body='<header class="page-heading hub-heading"><span class="eyebrow">TOOL COLLECTION</span><h1>'+html.escape(hub['heading'])+'</h1><p>'+html.escape(hub['description'])+'</p><div class="hub-meta"><span>'+str(len(members))+' tools</span><span>Free · browser-local</span><span>No account required</span></div><nav class="hub-jumps" aria-label="Collection sections"><a href="#choose-tool">Choose a tool</a><a href="#compare-tools">Compare capabilities</a><a href="#workflows">Worked examples</a></nav></header>'
        body+=picker(hub,lookup)+comparison(hub,lookup)
        body+='<section class="hub-section" id="collection-tools"><div class="section-heading"><h2>Tools in this collection</h2><span>'+str(len(members))+' focused tools</span></div><div class="tools-grid hub-tool-grid">'+''.join(card(t) for t in members)+'</div></section>'
        workflow_renderers={
            'data-format-tools':lambda:data_workflows(copy),
            'css-tools':lambda:css_workflows(copy),
            'encoding-tools':lambda:encoding_workflows(FIXTURES['encoding'],copy,sample),
        }
        body+=workflow_renderers[hub['slug']]()
        body+='<section class="hub-section"><h2>Read the connected guides</h2><div class="hub-guide-grid">'
        for slug in hub['guides']:
            guide=guide_lookup[slug]
            body+='<a class="hub-guide-card" href="/'+slug+'/"><span class="eyebrow">WORKED GUIDE</span><h3>'+html.escape(guide['heading'])+'</h3><p>'+html.escape(guide['description'])+'</p><span>Read the guide</span></a>'
        body+='</div></section><section class="hub-section hub-faq"><h2>Before choosing a tool</h2>'
        questions=[
            ('Are these separate tools or one universal converter?','These are separate, focused tools. The selector recommends an existing tool; it does not convert your input here. Follow its input shape, options and size limits before moving a result into another step.'),
            ('What does browser-local processing mean?','The tools process your pasted values and selected files in your browser. Normal website loading still creates network requests. Input is not sent to a conversion service or put into navigation URLs. Copy and downloads happen only when you choose them.'),
        ]
        if hub['slug']=='data-format-tools':questions.append(('Can every JSON tool use the same numbers and input shape?','No. JSON layout and comparison preserve exact number tokens or decimal values; cross-format conversion applies its documented safe-number policy. JSON string decoding expects a known string layer, and JSONL output is not the same as one JSON array document.'))
        elif hub['slug']=='css-tools':questions.append(('Does this cover every CSS unit, color space or generator?','This collection covers the linked PX/REM, fluid font-size and HEX/RGB/RGBA workflows. It does not offer arbitrary unit conversion, whole-stylesheet transformation, contrast testing, grid or gradient generation.'))
        else:questions.append(('What if I need image conversion, OCR or an encrypted value?','Choose these tools for the specific representations in the table. Base64 image tools preserve supported image bytes rather than changing formats or reading words from pictures. Base64 decoding does not decrypt a value or verify a token.'))
        body+=''.join(faq(q,a) for q,a in questions)+'</section><p class="hub-back"><a href="/">Browse the full toolbox</a></p>'
        pages.append((hub['slug'],hub['title'],hub['description'],body))
    return pages
