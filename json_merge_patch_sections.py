"""An explicit RFC 7396 workspace on the existing comparison route."""
from json_patch_review_sections import patch_review_section
from pathlib import Path
import json
from json_patch_repair_sections import block,disabled_copy

CASE=json.loads(Path(__file__).with_name('json-merge-patch-case.json').read_text())

def write_merge_patch_case(dist):
    (Path(dist)/'assets/json-merge-patch-case.js').write_text('export const CASE='+json.dumps(CASE,ensure_ascii=False,separators=(',',':'))+';\n')

def merge_patch_section(copy):
    return '''<section class="workbench-extension json-merge-patch-workbench" id="merge-patch" aria-labelledby="jmp-title">
<div class="bench-toolbar"><h2 id="jmp-title">Generate, apply and verify JSON Merge Patch</h2><span class="quiet">RFC 7396 · local processing</span></div>
<div class="input-panel">
<p>Preview object updates with JSON Merge Patch. Generate reads the complete left and right JSON documents, then applies the patch and verifies the result. Apply reads the left document and the Merge Patch field below. Both source inputs stay unchanged.</p>
<p><strong>Null deletes object members. Arrays replace in full.</strong> Root null replaces the document with JSON null. An empty object keeps an existing object, but replaces a scalar or array with an empty object.</p>
<div class="actions"><a href="#compare-left">View left input</a><a href="#compare-right">View right input</a><a href="#jmp-review">Review value changes</a><a href="#json-patch">Use JSON Patch for explicit null values</a></div>
<div class="actions"><button class="button primary" id="jmp-generate" disabled>Generate &amp; verify Merge Patch</button><button class="button" id="jmp-strict" disabled>Use ordered arrays and no ignored paths</button><button class="button" id="jmp-example" disabled>Load profile-update example</button><button class="button" id="jmp-null-example" disabled>Try null-value boundary</button></div>
<p id="jmp-rules" class="hint" role="status">JavaScript enables strict Merge Patch generation.</p>
<p class="hint">Example buttons replace both source inputs and select strict comparison rules. Generate replaces the Merge Patch field. The null-value example deliberately shows why that requested change requires JSON Patch.</p>
<label for="jmp-input">Merge Patch document — any JSON value, with RFC 7396 semantics</label><textarea id="jmp-input" class="mono data-editor" rows="8" spellcheck="false" disabled>{}</textarea>
<div class="actions"><button class="button primary" id="jmp-apply" disabled>Apply Merge Patch to left input</button></div>
<p id="jmp-status" class="hint" role="status">Run an action to preview the complete result.</p><p id="jmp-error" class="error" role="alert" tabindex="-1" hidden></p>
<details><summary>Merge behavior, generation boundaries and limits</summary>
<p class="hint">An object patch merges members recursively. Omitted members remain untouched. A null member deletes that member if present; it is ignored if absent. Every non-object patch, including an array or root null, replaces the target value as a whole. Arrays containing null or objects with null members retain those literal values because the complete array is replaced.</p>
<p class="hint">Generation cannot create an object member with a null value or change an existing non-null member to null. It reports the JSON Pointer location and publishes no partial result; use JSON Patch for that change. Existing null members can remain when omitted. Objects inside a replaced array can contain literal null members. Generation compares complete values with ordered arrays and no ignored paths. It does not promise minimal size or source-layout identity.</p>
<p class="hint">This is an explicit format choice. A JSON Patch operation array pasted here becomes a literal replacement array, not executable operations. Use the separate JSON Patch panel for RFC 6902. Object keys resembling paths are literal member names; Merge Patch has no array-index path syntax. No HTTP request, API or original file is changed.</p>
<p class="hint">Each input is limited to 1,000,000 UTF-16 code units, 80 nesting levels and 50,000 values/fields. Numeric tokens are limited to 4,096 characters. Evaluation has a 3,000,000-step work cap; results retain the depth/node limits and a 3,000,000-code-unit output cap. Generated patches must fit the input limits. Duplicate keys, invalid syntax and unpaired Unicode surrogates are rejected. Number tokens and string escapes are retained. Preview shows at most 20,000 code units; complete successful copies/downloads retain the full result. Reports contain request counts and policies without source document text. Reference: <a href="https://www.rfc-editor.org/rfc/rfc7396">RFC 7396</a>.</p>
</details></div>
<div class="result-panel">'''+patch_review_section('jmp')+'''<label for="jmp-output">Merge Patch result preview</label><textarea id="jmp-output" class="mono data-editor" rows="8" readonly></textarea><span id="jmp-result" hidden></span><span id="jmp-validated" hidden></span>
<div class="actions">'''+disabled_copy(copy,'jmp-validated','Copy validated Merge Patch')+disabled_copy(copy,'jmp-result','Copy complete result')+'''<button class="button" id="jmp-download" disabled>Download Merge Patch</button><button class="button" id="jmp-download-result" disabled>Download result JSON</button><button class="button" id="jmp-report" disabled>Download action report</button></div><p id="jmp-impact" class="hint" role="status"></p><p id="jmp-note" class="hint"></p></div>
<details class="worked-operation-case"><summary>Complete profile-update example and expected result</summary><p>The patch removes profile.legacy, adds profile.region and replaces the entire items array. The large ID and existing keep: null member remain unchanged because they are omitted. Replacing items with [1, 9, 2] is not an array insertion operation. The value review lists /profile/legacy as removed, /profile/region as added and /items as one array change.</p><div class="topic-example-grid">'''+block('Complete left document',CASE['left'])+block('Complete desired right document',CASE['right'])+block('Complete generated Merge Patch',CASE['patch'])+block('Complete expected result',CASE['expected'])+'''</div></details>
<details class="worked-operation-case"><summary>Why setting a field to null needs JSON Patch</summary><div class="topic-example-grid">'''+block('Starting document',CASE['nullLeft'])+block('Desired document',CASE['nullRight'])+block('Merge Patch that deletes status instead','{"status":null}')+block('Actual Merge Patch result','{}')+'''</div><p>The desired status: null value cannot be represented by one Merge Patch against this starting document. JSON Patch can express it as <code>[{"op":"replace","path":"/status","value":null}]</code>. A root Merge Patch of <code>null</code> is different again: its result is the complete JSON value <code>null</code>.</p></details>
</section>'''
