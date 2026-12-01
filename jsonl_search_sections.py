"""Literal full-record source search for the existing indexed JSONL workflow."""
from pathlib import Path
import html,json
CASE=json.loads(Path(__file__).with_name('jsonl-search-case.json').read_text())

def write_jsonl_search_case(dist):
    (Path(dist)/'assets/jsonl-search-case.js').write_text('export const JSONL_SEARCH_CASE='+json.dumps(CASE,ensure_ascii=False,separators=(',',':'))+';\n')

def add_indexed_search(body):
    marker='<div class="jsonl-file-browser"><div class="jsonl-file-controls">';assert body.count(marker)==1
    search='''<section class="jsonl-file-search" id="jf-search-area" aria-labelledby="jf-search-title"><h2 id="jf-search-title">Search complete source records</h2><label for="jf-search">Literal source text — up to 256 characters</label><input id="jf-search" maxlength="256" autocomplete="off" placeholder="Find text beyond the source preview" disabled><label class="jf-search-case"><input type="checkbox" id="jf-search-case" disabled> Match case</label><div class="actions"><button class="button primary" id="jf-search-run" disabled>Search complete file</button><button class="button" id="jf-search-clear" disabled>Clear text search</button><a class="button ghost" id="jf-search-choose" href="#jf-file" data-workspace-jump="input">Choose a local file</a></div><p class="hint">Search reads each complete source record, including invalid JSON with valid UTF-8. It matches literal text, not regex or decoded JSON values. JSON escape spelling matters. Case-insensitive matching uses JavaScript lowercase without Unicode normalization. No match spans two records.</p><p id="jf-search-status" class="hint" role="status" tabindex="-1">Inspect a file to search its complete UTF-8 records.</p><p id="jf-search-error" class="error" role="alert" tabindex="-1" hidden></p><div class="workspace-example-loader"><button class="button" id="jf-search-example" disabled>Load search example</button><span>Replaces the indexed file with a public five-record example, then searches for Alpha.</span></div><p class="hint">Invalid UTF-8 and records over 1 MB are counted as not searched. Search and status filters change browsing only; data exports and error reports cover the complete file. Cancel operation stops a search without showing partial matches.</p></section>'''
    rules='<p class="hint">Search reads each complete source record, including invalid JSON with valid UTF-8. It matches literal text, not regex or decoded JSON values. JSON escape spelling matters. Case-insensitive matching uses JavaScript lowercase without Unicode normalization. No match spans two records.</p>'
    limits='<p class="hint">Invalid UTF-8 and records over 1 MB are counted as not searched. Search and status filters change browsing only; data exports and error reports cover the complete file. Cancel operation stops a search without showing partial matches.</p>'
    assert rules in search and limits in search
    search=search.replace(rules,'<p class="hint">Literal source text; case-insensitive by default. Search changes the browsing view. Data exports still cover the complete file.</p>',1)
    search=search.replace(limits,'<details class="jf-search-help"><summary>Matching rules, limits and export scope</summary>'+rules+limits+'</details>',1)
    body=body.replace(marker,'<div class="jsonl-file-browser">'+search+'<div class="jsonl-file-controls">',1)
    marker='<p id="jf-record-note" class="hint"></p>';assert body.count(marker)==1
    match='<div id="jf-search-match" class="jf-search-match" hidden><h3>Source snippet around the first match</h3><p id="jf-search-match-note" class="hint"></p><pre class="topic-code"><code id="jf-search-snippet"></code></pre></div>'
    body=body.replace(marker,marker+match,1)
    old='Indexed mode provides status filters and record jumps; use editable text mode for full-source text search and edits.'
    assert old in body
    body=body.replace(old,'Indexed mode provides full-record literal source search, status filters and original record jumps. Use editable text mode to change the source.',1)
    old='Jump uses the original record number and resets the status filter to All.';assert old in body
    body=body.replace(old,'Jump uses the original record number and clears text search plus the status filter.',1)
    old='No partial or filtered-only data export is generated.';assert old in body
    return body.replace(old,'No partial or search-filtered data export is generated.',1)

def search_worked_case(extra_section,copy):
    def block(title,id,value):return '<div><h3>'+title+'</h3>'+copy(id,'Copy '+title.lower())+'<pre class="topic-code" id="'+id+'"><code>'+html.escape(value)+'</code></pre></div>'
    intro='<div class="workspace-example-loader"><button class="button" data-workspace-example="indexed-search" disabled>Load and search this example</button><span>Replaces the indexed file with this public example. Editable text stays separate.</span></div>'
    return extra_section('jsonl-search-example','Find text while retaining invalid-record diagnostics','Search for Alpha with Match case off. Original records 1, 2 and 3 match, including record 3 with invalid JSON. Enable Match case to match records 1 and 3.',intro+'<div class="topic-example-grid">'+block('Complete JSONL source','jf-search-case-input',CASE['input'])+block('Expected complete-file and search counts','jf-search-case-expected',json.dumps(CASE['expected'],indent=2))+'</div><p>Record 4 spells A as a JSON Unicode escape. Source-text search does not decode that escape, so Alpha does not match it. Search the literal escape spelling to find it instead. The source snippet uses original UTF-16 positions within a record; the file reader separately reports UTF-8 byte ranges.</p><p>Show Errors only to see original record 3. The complete-file error count remains 1 and data exports stay blocked even if the search hides that record. Jump to record 5 clears search and status filters. Copy original record retains the complete source, not the clipped match snippet. Read <a href="/guides/csv-json-jsonl/#indexed-jsonl-files">the indexed-file guide</a> for file, record and export limits.</p>')
