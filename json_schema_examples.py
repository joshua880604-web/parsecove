"""Complete, independently asserted public examples for the existing schema workspace."""
from pathlib import Path
import html,json

EXAMPLES=json.loads(Path(__file__).with_name('json-schema-examples.json').read_text())['cases']

def write_schema_examples(dist):
    (Path(dist)/'assets/json-schema-examples.js').write_text('export const EXAMPLES='+json.dumps(EXAMPLES,ensure_ascii=False,separators=(',',':'))+';\n')

def schema_examples_section(result=False):
    escape=html.escape
    replacement='this separate validation input and schema; the left/right comparison inputs and patch results stay unchanged' if result else 'the main JSON input and schema'
    body='''<details class="schema-examples" id="jschema-examples"><summary>Try common JSON Schema checks</summary><p>Choose a public example to inspect its expected outcome. Selection only changes this example preview. Loading either version replaces '''+replacement+''' and runs a local check. No data is guessed, coerced or repaired.</p><label for="jschema-case-select">Public example</label><select id="jschema-case-select" aria-controls="jschema-case-panels" disabled>'''
    body+=''.join('<option value="'+escape(c['id'])+'">'+escape(c['title'])+'</option>' for c in EXAMPLES)
    body+='''</select><div class="actions"><button class="button" id="jschema-case-invalid" disabled>Load failing JSON + schema</button><button class="button" id="jschema-case-valid" disabled>Load passing JSON + schema</button></div><p class="hint" id="jschema-case-settings" role="status">JavaScript enables explicit example loading. Complete public examples remain readable below.</p><div id="jschema-case-panels">'''
    for c in EXAMPLES:
        e=c['expected'];formats='enabled' if c['options']['formats'] else 'disabled (format is annotation only)'
        body+='<article class="schema-example-case" data-schema-example-panel="'+escape(c['id'])+'" aria-labelledby="jschema-case-'+escape(c['id'])+'"><h3 id="jschema-case-'+escape(c['id'])+'" tabindex="-1">'+escape(c['title'])+'</h3><p>'+escape(c['description'])+'</p><p class="hint">'+escape(c['note'])+'</p><dl class="schema-example-expectations">'
        for label,value in [('Expected failing check',e['keyword']),('JSON issue path',e['instancePath'] or '(root — empty pointer)'),('Locate JSON target',e['instanceTarget'] or '(root — empty pointer)'),('Schema rule',e['schemaPath']),('Expected passing check','Valid against this schema with the displayed options'),('Example options','Auto dialect from $schema; string-format checks '+formats)]:
            body+='<div><dt>'+escape(label)+'</dt><dd>'+escape(value)+'</dd></div>'
        body+='</dl><p class="hint">These expectations describe the complete public examples below. Your current validation verdict appears in Validation result and source locations.</p><details class="schema-example-sources"><summary>Complete failing JSON, passing JSON and schema</summary><div class="topic-example-grid">'
        for title,key in [('Failing JSON','invalid'),('Passing JSON','valid'),('Complete JSON Schema','schema')]:
            body+='<div><h4>'+title+'</h4><pre class="topic-code"><code>'+escape(c[key])+'</code></pre></div>'
        body+='</div></details></article>'
    return body+'</div></details>'
