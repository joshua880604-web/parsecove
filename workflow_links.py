"""Contextual links between existing tools, worked cases and guide sections."""
from bom_links import BOM_FILE_URL,bom_file_link
import html

NEXT_STEPS={
 'json-minify':[
  ('/json-compare/#compare-keyed-case','Review reordered API records','Try the keyed review case, then choose the array and unique key for your own comparison.'),
  ('/csv-to-json/#json-csv-case','Export selected JSON fields as CSV','Review the complete field-selection case and its original numeric source tokens.'),
  ('/guides/json-parse-errors/#number-precision','Understand numeric precision','Layout processing retains number spellings; check what a downstream JSON parser may change.'),
 ],
 'json-compare':[
  ('/guides/compare-json-files/#explicit-review-rules','Choose comparison rules deliberately','Review ignored subtrees, duplicate counts and keyed array matching before interpreting equality.'),
  ('/json-minify/#json-tree-case','Inspect an exact source path','Use the source-tree case to find an escaped key and copy its original token.'),
  ('/csv-to-json/#json-csv-case','Export selected fields for review','Use a JSON array as input and choose explicit column paths for the CSV.'),
 ],
 'csv-to-json':[
  ('/jsonl-viewer/#topic-tool','Inspect the generated JSON Lines','Copy JSONL output into the editable viewer to inspect source lines and invalid records.'),
  ('/json-minify/#topic-tool','Validate a converted JSON document','Use JSON array output for a single-document formatter; keep JSONL in the record viewer.'),
  ('/guides/csv-json-jsonl/#conversion-loss','Check what conversion can lose','Review identifiers, number precision, null values and nested fields before using the exported data.'),
 ],
 'jsonl-viewer':[
  ('/csv-to-json/#json-csv-expand-case','Expand nested order items into CSV rows','Export a JSON array first, then review the one-array expansion case and the converter’s input limits.'),
  ('/json-compare/#topic-tool','Compare two JSON array exports','The comparison tool accepts one JSON document per side, up to 1,000,000 UTF-16 code units and 2 MB per file.'),
  ('/guides/csv-json-jsonl/#conversion-loss','Choose the right export representation','Check which distinctions survive JSONL, JSON arrays and CSV before passing the output to another tool.'),
 ],
 'url-encode-decode':[
  ('/url-parser/#topic-tool','Inspect a complete URL by field','Review repeated query pairs, missing equals signs and malformed escapes without fetching the destination.'),
  ('/guides/url-encoding-query-parameters/#nested-values','Understand an extra percent layer','Follow the complete inner and outer query example before deciding whether a value should be decoded again.'),
  ('/html-encode-decode/#topic-tool','Check an HTML character-reference layer','HTML entities and URL percent escapes use different rules. Decode only the layer your input actually contains.'),
 ],
 'regex-tester':[
  ('/guides/javascript-regex-capture-groups/#regex-substitution','Choose a JavaScript replacement token','Review numbered and named groups, literal dollars and global replacement against complete examples.'),
  ('/guides/javascript-regex-capture-groups/#regex-captures','Interpret unmatched groups and offsets','Distinguish null from empty captures and UTF-16 positions from character counts before using the report.'),
  ('/json-unescape/#topic-tool','Decode a known JSON string layer','A pattern stored in a JSON string needs string decoding before testing. Plain pattern text does not need that extra operation.'),
 ],
 'px-to-rem':[
  ('/rem-to-px/#find-root-size','Check the page’s computed root size','Read the root font size on the page you are building, then use that value for this conversion.'),
  ('/guides/rem-vs-em/#try-units','Compare rem with inherited em sizes','Change root, parent and child sizes in the guide to see which reference changes the result.'),
  ('/css-clamp-generator/#topic-tool','Build a fluid size from two endpoints','Use a clamp rule when the size should vary between chosen widths; a fixed PX-to-REM conversion does not interpolate.'),
 ],
 'rem-to-px':[
  ('#find-root-size','Check the page’s computed root size','Inspect the actual page’s root before interpreting a rem value as CSS pixels.'),
  ('/guides/rem-vs-em/#comparison','Distinguish rem, em and CSS pixels','Check the declaration’s reference before treating a length as root-relative.'),
  ('/css-clamp-generator/#topic-tool','Test a fluid font rule','Use explicit width endpoints and preview roots when one fixed-size conversion cannot describe the rule.'),
 ],
 'css-clamp-generator':[
  ('/guides/css-clamp-fluid-typography/#fluid-root','Check what a different root changes','Follow the same fixed CSS at another root; the rem bounds and intercept change without regenerating the expression.'),
  ('/guides/css-clamp-fluid-typography/#fluid-zoom','Test resizing in your finished layout','Check browser zoom, enlarged text, wrapping and controls. A scaled preview alone does not establish accessible resizing.'),
  ('#clamp-token-case','Review the complete container token case','Check named variables, cqw container setup and reference sizes before applying a generated batch.'),
 ],
 'base64':[
  ('/guides/fix-invalid-base64/#base64-byte-type','Separate Base64 validity from text decoding','Valid encoded bytes may represent binary data. A UTF-8 decoding error does not establish the original file type.'),
  ('/base64-to-image/#topic-tool','Preview a known image payload','Use complete standard Base64 or a Base64 data URL when the source is an image. The viewer checks its supported formats and browser preview.'),
  ('/json-minify/#topic-tool','Validate decoded JSON text','If the decoded text is documented to contain JSON, check the complete document separately. Base64 decoding does not validate JSON syntax.'),
 ],
 'base64url-decode':[
  ('/guides/utf8-bytes-characters/#byte-errors','Check why valid bytes produce no text','Review byte decoding and UTF-8 validation as separate steps. HEX output and the original-byte download remain available for binary input.'),
  ('/base64-to-image/#topic-tool','Preview known image bytes as standard Base64','Copy the Standard Base64 comparison when the bytes are known to be an image. This image viewer expects the standard alphabet or a Base64 data URL.'),
  ('/guides/fix-invalid-base64/#base64-padding','Review padding without guessing','A valid unpadded value and malformed explicit padding are different cases. Adding equals signs cannot reliably repair truncated data.'),
 ],
 'base64-to-image':[
  ('/guides/save-base64-image/#save-steps','Save the original decoded image','Check the detected format and dimensions, then download the original bytes. Decoding does not resize or convert the image format.'),
  ('/guides/save-base64-image/#image-errors','Diagnose an image that will not preview','Valid Base64 and an image signature do not prove that a complete file is intact. Review wrappers, declared types and supported formats.'),
  ('/image-to-base64/#topic-tool','Generate Base64 from a local image','Start from a local file when an API or document needs raw Base64, a data URL, an HTML image tag or CSS.'),
 ],
 'image-to-base64':[
  ('/base64-to-image/#topic-tool','Verify a generated image payload','Choose raw Base64 or Data URL output, then paste the complete value into the viewer. A complete HTML tag or CSS declaration is not its input format.'),
  ('/guides/save-base64-image/#embed-image','Use a complete HTML image example','Review a complete data URL in an image src attribute. Keep the wrapper required by the receiving HTML, CSS or API context.'),
  ('/guides/utf8-bytes-characters/#hex-vs-base64','Understand Base64 size overhead','Compare encoded character counts with the original byte count. Base64 changes the representation; it does not compress the image.'),
 ],
 'unix-timestamp-converter':[
  ('/guides/unix-timestamp-seconds-vs-milliseconds/#compare-epoch-units','Compare both unit interpretations','Use the same integer under explicit seconds and milliseconds assumptions. A plausible date or digit count does not prove the producer’s unit.'),
  ('/guides/unix-timestamp-seconds-vs-milliseconds/#timestamp-zone','Check the offset before changing the number','A UTC date and an offset date can describe the same instant. A timezone difference is separate from a unit mismatch.'),
  ('/guides/unix-timestamp-seconds-vs-milliseconds/#timestamp-code','Use the right unit in application code','JavaScript Date uses milliseconds, while Python datetime.fromtimestamp uses seconds. Preserve any millisecond remainder deliberately.'),
 ],
 'uuid-generator':[
  ('#uuid-inspector','Inspect a generated identifier','Use Inspect first generated UUID, or enter a known UUID in the inspector. Format validity does not establish existence, ownership or uniqueness.'),
  ('/unix-timestamp-converter/#topic-tool','Verify extracted Unix milliseconds','For v1, v6 or v7, use the inspector’s unixMilliseconds field and select Milliseconds in the converter. A full UUID or its nanosecond field is not a millisecond timestamp.'),
  ('/guides/unix-timestamp-seconds-vs-milliseconds/#timestamp-zone','Interpret the extracted time in context','UTC and local calendar displays can differ for the same instant. v4 has no standard timestamp, and an encoded time is not proof of actual creation time.'),
 ],
 'json-unescape':[
  ('/guides/json-double-encoding/#decode-deliberately','Decide whether another layer is intended','Decode again only when the producer’s contract identifies another JSON string layer. Real backslashes, paths and text values may need to remain unchanged.'),
  ('/json-minify/#topic-tool','Validate known JSON document text','When the decoded text is documented to contain a complete JSON document, validate that document separately. String decoding alone does not establish its shape or meaning.'),
  ('/guides/json-parse-errors/#parse-contract','Check the response type before parsing','Distinguish raw JSON text from an already parsed value, an empty body or an HTML response before applying another parser.'),
 ],
 'yaml-to-json':[
  ('/guides/yaml-vs-json/#conversion-loss','Keep the original source when presentation matters','Supported values can convert, while comments, source layout and alias identity do not survive as JSON. A reverse conversion cannot restore discarded presentation.'),
  ('/json-minify/#topic-tool','Inspect the converted JSON document','Use the JSON formatter and source tree with JSON output. The formatter can inspect generated JSON; it does not recover the original YAML comments or layout.'),
  ('/json-compare/#topic-tool','Compare two converted JSON documents','Convert each YAML document to JSON first, then choose explicit comparison rules. Paste JSON output into the comparison tool, rather than YAML source.'),
 ],
 'hex-to-text':[
  ('/guides/utf8-bytes-characters/#byte-errors','Separate byte parsing from text decoding','Complete HEX byte pairs can represent binary data or another character encoding. A UTF-8 failure does not make the HEX representation invalid.'),
  ('/guides/utf8-bytes-characters/#hex-vs-base64','Compare representations of the same bytes','Follow complete HEX, binary and Base64 examples. Changing the notation does not compress, decrypt or identify the original content.'),
  (BOM_FILE_URL,'Check an original file for a BOM','Open the local byte checker in a new tab. Download a separate copy only when the file begins with a UTF-8 BOM and passes the byte check; the original file stays unchanged.'),
 ],
 'text-to-binary':[
  ('/guides/utf8-bytes-characters/#byte-contract','Choose the right length unit','UTF-8 bytes, UTF-16 code units, Unicode code points and user-perceived characters are different counts. Review the unit needed by the receiving API or file format.'),
  ('/guides/utf8-bytes-characters/#byte-roundtrip','Follow a complete byte round trip','Compare the same known bytes in binary, HEX and Base64. The worked examples explain representation changes without guessing a new character encoding.'),
  ('/guides/utf8-bom/#bom-remove','Review a BOM removal policy','The binary decoder preserves a leading U+FEFF and control bytes. Remove a leading BOM only when the receiving contract requires it, retaining the original file.'),
 ],
 'remove-duplicate-lines':[
  ('/guides/csv-json-jsonl/#duplicate-text-lines','Review exact text-line cleanup','Compare the complete JSONL text case before relaxing case or whitespace matching. Equal text lines and equal parsed JSON values are different questions.'),
  ('/jsonl-viewer/#topic-tool','Validate cleaned JSONL records','When every physical line is one JSON value, inspect the complete cleaned text for invalid records. This line tool does not parse or validate JSON.'),
  ('/guides/csv-json-jsonl/#record-lines','Check CSV record boundaries first','Use the original CSV when quoted fields span physical lines. Removing repeated physical lines is not a format-aware CSV record deduplication.'),
 ],
 'html-encode-decode':[
  ('#html-entity-examples','Choose an HTML text or attribute context','Compare complete references and legacy forms without semicolons. Decoding returns text; it does not parse or render a complete HTML document.'),
  ('/guides/url-encoding-query-parameters/#html-context','Put a URL inside an HTML attribute','Encode the URL values for their URL context, then handle the HTML attribute layer. Percent escapes and HTML character references have different rules.'),
  ('/json-unescape/#topic-tool','Decode a known JSON string layer','Use the JSON string decoder only when the source is a JSON string representation. HTML entities such as &quot; are different from JSON backslash escapes.'),
 ],
 'url-parser':[
  ('/guides/url-encoding-query-parameters/#plus-and-space','Choose how the application treats a plus sign','Compare form-value decoding with a literal plus. The URL structure alone does not establish which query-value convention the receiving application expects.'),
  ('/guides/url-encoding-query-parameters/#nested-values','Inspect a nested URL value deliberately','Review inner and outer query layers before decoding again. Repeatedly decoding the whole URL can change the meaning of its separators.'),
  ('/html-encode-decode/#topic-tool','Decode an identified HTML attribute layer','If a copied URL contains HTML references such as &amp;, decode that known layer before parsing the URL. A complete HTML tag is not a URL-parser input.'),
 ],
 'hex-to-rgb':[
  ('/hex-to-rgba/#topic-tool','Keep a separately chosen RGBA opacity','Use HEX to RGBA when a 3- or 6-digit color needs an explicit opacity such as 0.5. Its primary RGBA result keeps that value while showing the nearest HEX alpha byte.'),
  ('/hex-to-rgba/#hex-alpha','Check alpha-last HEX and byte rounding','CSS 8-digit HEX uses RRGGBBAA. Alpha byte 80 is 128/255, so it is close to, but not exactly, 0.5.'),
  ('/hex-to-rgba/#alpha-vs-opacity','Compare color alpha with element opacity','Use the rendered examples to see why a translucent background can keep child text opaque while element opacity fades the whole element.'),
 ],
 'hex-to-rgba':[
  ('/hex-to-rgb/#topic-tool','Convert separate RGB channels back to HEX','Use the RGB input mode with individual numeric channels. That tool keeps its RGBA display aligned with the rounded HEX alpha byte.'),
  ('#hex-alpha','Review the nearest 8-digit HEX value','Keep a separately entered RGBA opacity distinct from its nearest 8-bit alpha. Read the complete conversion and rounding example before switching representations.'),
  ('#alpha-vs-opacity','Compare the two CSS applications','With a valid color, inspect the background-color and element-opacity examples. Check which painted content should become translucent in your layout.'),
 ],
}

NEXT_INTROS={
 'url-encode-decode':'Choose whether to inspect URL structure, decode an identified text layer or review query construction. Opening a link does not transfer your current input or result.',
 'regex-tester':'Use the pattern, flags, capture values and replacement report to choose the next check. Links contain no current test text, pattern or result.',
 'px-to-rem':'Check the root and intended sizing behavior before applying the converted value. These links open explanations and tools without carrying your current values.',
 'rem-to-px':'The result is a CSS-pixel length at the root you entered. Review the page’s actual references before using it. Links do not transfer your current values.',
 'css-clamp-generator':'Keep the generated CSS fixed while checking its assumptions. Review root changes, real resizing or container tokens; links do not transfer your settings or output.',
 'base64':'Choose the next step from the known content type, rather than from the encoded string alone. Links open tools and explanations without transferring your current input or result.',
 'base64url-decode':'Use the output representation required by the next step. Links do not transfer encoded values, decoded bytes or text.',
 'base64-to-image':'Check the image’s actual format before saving or reusing it. Links contain only public page addresses and section names, without your image or input.',
 'image-to-base64':'Match the output wrapper to the receiving application. Links do not carry your file or generated Base64; copy only the representation you intend to use.',
 'unix-timestamp-converter':'Confirm the source unit and timezone contract before using the result in another application. Links open explanations without carrying your input or converted date.',
 'uuid-generator':'Review the identifier’s documented fields before interpreting a time or using the output. Links do not transfer generated IDs, inspected values or custom time settings.',
 'json-unescape':'The result is text from one identified string layer. Choose another operation only when its input contract applies. Links do not carry your source or decoded text.',
 'yaml-to-json':'Match the next operation to the current output format. These links do not transfer your source document, file or generated result.',
 'hex-to-text':'Choose the next check from the known source encoding and receiving format. Links do not transfer HEX input, decoded text or original bytes.',
 'text-to-binary':'Keep the complete result and byte download separate from the bounded previews. Links open explanations and public examples without transferring your input or output.',
 'remove-duplicate-lines':'Review the comparison and newline policy before using the cleaned list as structured data. These links do not transfer your list or removed-line report.',
 'html-encode-decode':'Choose the operation for the identified input layer and destination context. Links do not transfer your source or decoded text.',
 'url-parser':'Use the encoded and decoded fields to choose the next check. Links do not transfer the inspected URL, query values or exported details.',
 'hex-to-rgb':'Use the converted channels with their alpha assumptions stated. Links open tools and examples without transferring your current color or opacity.',
 'hex-to-rgba':'Keep the chosen opacity and nearest HEX representation distinct when applying the result. Links do not transfer your current color or CSS.',
}

NEXT_HEADINGS={
 'px-to-rem':'Check the converted size in context',
 'rem-to-px':'Check the converted size in context',
 'css-clamp-generator':'Check the rule before using it',
 'base64':'Choose the next step for the decoded content',
 'base64url-decode':'Choose the next step for the bytes',
 'base64-to-image':'Save or reuse the decoded image',
 'image-to-base64':'Use or verify the encoded image',
 'unix-timestamp-converter':'Check the instant before using the result',
 'uuid-generator':'Validate the identifier and its time fields',
 'json-unescape':'Choose the next step for the decoded text',
 'yaml-to-json':'Review the values after conversion',
 'hex-to-text':'Check what the decoded bytes represent',
 'text-to-binary':'Use the bytes with an explicit encoding',
 'remove-duplicate-lines':'Check the cleaned list in its data format',
 'html-encode-decode':'Choose the next text or URL layer',
 'url-parser':'Check the query interpretation',
 'hex-to-rgb':'Apply the color with explicit alpha rules',
 'hex-to-rgba':'Choose how to apply the transparent color',
}

ERROR_HELP={
 'json-minify':[
  ('json-error','Check JSON syntax and numeric handling','Use the reported source location to check the input. Review syntax and downstream numeric behavior separately.',[
   ('/guides/json-parse-errors/#syntax-cases','Review syntax and duplicate-key cases'),('/guides/json-parse-errors/#number-precision','Check numeric precision')]),
 ],
 'json-compare':[
  ('compare-error','Check both documents and the selected rules','Both complete inputs must validate, including ignored subtrees. Keyed matching also requires valid unique item keys.',[
   ('/guides/json-parse-errors/#syntax-cases','Review JSON syntax cases'),('/guides/compare-json-files/#explicit-review-rules','Review array and ignored-path rules')]),
 ],
 'csv-to-json':[
  ('data-error','Check the active conversion direction','For CSV input, review column types and empty cells. For JSON input, review selected paths or the array policy.',[
   ('/guides/csv-json-jsonl/#column-contracts','CSV column types and empty cells'),('/guides/csv-json-jsonl/#json-export-paths','JSON field selection'),('/guides/csv-json-jsonl/#array-expansion','Array expansion policies')]),
  ('csv-columns-error','Check the CSV source before loading column rules','Load columns from the current CSV using its delimiter and header setting. Fix malformed records or header conflicts before choosing per-column types. Rules are tied to the current source positions and exact header names.',[
   ('/guides/csv-json-jsonl/#column-contracts','Review column types and header contracts'),('/csv-to-json/#csv-column-case','Follow the complete column-rules case')]),
  ('json-csv-rule-error','Check the JSON source before discovering columns','Column discovery requires a JSON array of object records. It reads the complete source using the selected top-level or flattened layout. Fix source errors before choosing field paths; discovering fields does not apply an export automatically.',[
   ('/guides/json-parse-errors/#syntax-cases','Check JSON source syntax'),('/guides/csv-json-jsonl/#json-export-paths','Review JSON field selection')]),
 ],
 'jsonl-viewer':[
  ('jsonl-error','Check text size, encoding and input mode','Editable text and indexed files have different limits. Choose the input representation deliberately.',[
   ('/guides/csv-json-jsonl/#indexed-jsonl-files','Editable and indexed file limits'),(BOM_FILE_URL,'Check a BOM at the start of the original file')]),
  ('jsonl-diagnostics','Locate the original invalid record','All records must validate before a data export. Status filters only change browsing.',[
   ('/guides/csv-json-jsonl/#locate-error','Locate a bad source line'),('/jsonl-viewer/#jsonl-file-example','Review the indexed error case'),(BOM_FILE_URL,'Check only a file-start BOM')]),
  ('jsonl-export-error','Review the export format and budgets','CSV exports require object records. A JSON array export must also fit the single-document limits.',[
   ('/guides/csv-json-jsonl/#conversion-loss','Choose an export representation'),('/jsonl-viewer/#jsonl-csv-example','Review the complete CSV export case')]),
  ('jf-error','Check indexed file support and limits','Indexed reading needs module workers and valid UTF-8 within file and record limits. Smaller inputs can use the editable workflow.',[
   ('/guides/csv-json-jsonl/#indexed-jsonl-files','Indexed file and record limits'),(BOM_FILE_URL,'Check the original file’s leading signature')]),
  ('jf-search-error','Check the source-text search request','Use 1–256 UTF-16 code units of literal, single-line Unicode text. Read the displayed error, then retry or clear text search. Search does not decode JSON escapes. All records is the default export; Current filtered view requires a completed search and explicit scope choice.',[
   ('/guides/csv-json-jsonl/#indexed-jsonl-files','Review source matching and export scope'),('/jsonl-viewer/#jsonl-search-example','Follow the complete source-search case')]),
 ],
 'url-encode-decode':[
  ('enc-error','Check the encoded value and its context','Start with the displayed error. Decoding requires complete percent escapes and valid UTF-8 bytes. Form-value mode treats + as a space; component mode retains a literal +.',[
   ('/guides/url-encoding-query-parameters/#plus-and-space','Review plus, space and percent rules'),('/url-parser/#topic-tool','Inspect the original URL by field')]),
 ],
 'regex-tester':[
  ('regex-error','Check pattern, flags and browser support','Enter the pattern body without /.../ delimiters. Invalid syntax, unsupported flags and execution deadlines are different failures. Local testing requires worker support.',[
   ('/guides/javascript-regex-capture-groups/#regex-flags','Choose the JavaScript flags'),('/guides/javascript-regex-capture-groups/#regex-checklist','Review execution and report limits')]),
 ],
 'px-to-rem':[
  ('px-error','Check the root size and number list','Enter plain numbers without px or rem suffixes, with no more than 1,000 values. The root must be greater than zero and no more than 10,000px. This converter does not parse CSS declarations.',[
   ('/rem-to-px/#find-root-size','Find the computed root font size'),('/guides/rem-vs-em/#comparison','Check which unit reference applies')]),
 ],
 'rem-to-px':[
  ('px-error','Check the root size and number list','Enter plain numbers without px or rem suffixes, with no more than 1,000 values. The root must be greater than zero and no more than 10,000px. This converter does not parse CSS declarations.',[
   ('#find-root-size','Find the computed root font size'),('/guides/rem-vs-em/#comparison','Check which unit reference applies')]),
 ],
 'css-clamp-generator':[
  ('clamp-error','Check the endpoints and reference root','Use the displayed error to locate the invalid setting. Width endpoints must be whole CSS pixels from 100 to 10,000, with the second width greater than the first. Font sizes can increase or decrease across that interval.',[
   ('/guides/css-clamp-fluid-typography/#fluid-formula','Review the endpoint calculation'),('/guides/css-clamp-fluid-typography/#fluid-troubleshoot','Diagnose a rule that looks wrong')]),
  ('clamp-tokens-error','Check every row before exporting the batch','Use one name,start,end row per token, with no header or quoted fields. Names must be unique. All rows and shared settings must validate before the complete set is exported.',[
   ('#clamp-token-case','Review the complete token input and CSS'),('/guides/css-clamp-fluid-typography/#container-token-workflow','Check the container setup')]),
 ],
 'base64':[
  ('b64-error','Check the encoding before interpreting the content','Start with the displayed error and selected alphabet. A wrapper, invalid character, malformed padding or unused trailing bit can fail Base64 validation. Valid binary bytes can still fail UTF-8 text decoding.',[
   ('/guides/fix-invalid-base64/#base64-error-examples','Try the complete diagnostic examples'),('/guides/fix-invalid-base64/#base64-byte-type','Distinguish bytes, text and images')]),
 ],
 'base64url-decode':[
  ('url-error','Check that this is one Base64URL value','Use the URL-safe alphabet with ASCII hyphen and underscore. Standard Base64 symbols, percent escapes, data URL headers and complete dot-separated tokens are different input formats.',[
   ('#base64url-padding','Review Base64URL validation rules'),('/guides/fix-invalid-base64/#base64-check-order','Check the input layer before decoding')]),
  ('url-note','Inspect the bytes before choosing text','Base64URL decoding succeeded. Choose Hex bytes to inspect the output or Download bytes to keep the original bytes. Text decoding requires a known character encoding; changing the filename does not identify the content.',[
   ('/guides/utf8-bytes-characters/#byte-errors','Review valid bytes and invalid UTF-8'),('#base64url-examples','Compare text and binary examples')]),
 ],
 'unix-timestamp-converter':[
  ('time-error','Check the active input mode and unit','Numeric modes require whole seconds or whole milliseconds. Date mode requires a real calendar date with Z or a numeric offset, and supports up to three fractional second digits. Batch mode accepts up to 2,000 non-empty lines.',[
   ('/guides/unix-timestamp-seconds-vs-milliseconds/#timestamp-mistakes','Check unit and precision mistakes'),('/guides/unix-timestamp-seconds-vs-milliseconds/#timestamp-zone','Review timezone-explicit date input')]),
 ],
 'uuid-generator':[
  ('uuid-error','Check the selected generation settings','Start with the displayed error, selected version and batch count. Generation requires browser Web Crypto. Custom time applies to v7 and needs whole supported Unix milliseconds or an ISO date with an explicit timezone.',[
   ('#uuid-test-data','Review generated UUID test data'),('/guides/unix-timestamp-seconds-vs-milliseconds/#timestamp-zone','Review ISO offsets and Unix units')]),
  ('uuid-inspect-error','Check the UUID input representation','Use canonical 8-4-4-4-12 text, or enable compact/GUID/URN input for those forms. Put each UUID on its own line, up to 1,000 lines. Format validation does not authenticate an identifier.',[
   ('#uuid-inspector','Review inspector inputs and the RFC example'),('/guides/unix-timestamp-seconds-vs-milliseconds/#timestamp-units','Check an extracted timestamp’s unit')]),
 ],
 'json-unescape':[
  ('json-error','Check the string layer and input format','Complete string mode needs the outer double quotes; String content mode omits those quotes but still requires JSON escape syntax. A whole object or array belongs in a document validator. Removing all backslashes can change real text.',[
   ('/guides/json-double-encoding/#four-states','Identify the value and encoding layer'),('/guides/json-parse-errors/#syntax-cases','Review JSON syntax and escaping')]),
 ],
 'yaml-to-json':[
  ('data-error','Check the conversion direction and supported types','Start with the displayed source error. YAML input uses one YAML 1.2 core document. Duplicate keys, unsafe integers, non-string mapping keys and unsupported aliases or tags need a deliberate source decision. Reverse mode requires strict JSON.',[
   ('/guides/yaml-vs-json/#type-rules','Review YAML and JSON type rules'),('/guides/yaml-vs-json/#conversion-loss','Check aliases and conversion limits'),('/guides/json-parse-errors/#syntax-cases','Check strict JSON syntax')]),
 ],
 'hex-to-text':[
  ('hex-error','Check complete HEX byte groups','Use an even number of HEX digits in each whitespace-separated group, with optional 0x prefixes. Commas, incomplete bytes and invalid characters are rejected. In text-encoding mode, the input must be well-formed Unicode.',[
   ('#hex-text-reference','Compare complete and incomplete byte examples'),('/guides/utf8-bytes-characters/#byte-errors','Separate byte syntax from text interpretation')]),
  ('hex-note','Keep valid bytes when text decoding fails','The HEX bytes are valid, but their content is not valid UTF-8 text. Normalized HEX and Download bytes retain the source bytes. Check the original encoding or file type instead of deleting bytes or inserting guessed characters.',[
   ('/guides/utf8-bytes-characters/#byte-errors','Review invalid UTF-8 byte sequences'),('#hex-text-reference','Compare text and binary examples')]),
 ],
 'text-to-binary':[
  ('binary-error','Check byte boundaries before choosing a text encoding','Binary input uses 0/1 and ASCII whitespace; every separated segment must contain complete 8-bit bytes. If the byte table remains visible, byte parsing succeeded but UTF-8 text decoding failed; the original-byte download is still available.',[
   ('#binary-worked-examples','Review complete byte and UTF-8 examples'),('/guides/utf8-bytes-characters/#byte-errors','Check encoding separately from valid byte notation')]),
 ],
 'remove-duplicate-lines':[
  ('dedupe-error','Check the source text and processing limits','Use well-formed Unicode with no more than 1,000,000 UTF-16 code units and 100,000 physical lines. Retention, comparison and newline settings describe text-line processing; they do not parse CSV or JSON records.',[
   ('#dedupe-examples','Review retention and comparison examples'),('/guides/csv-json-jsonl/#record-lines','Check physical lines and structured records')]),
 ],
 'html-encode-decode':[
  ('enc-error','Check the text and selected HTML operation','Start with the displayed error and selected encoding style or decoding context. The input must be well-formed Unicode. Some control characters cannot round-trip through HTML references; unknown reference names normally remain text rather than causing a decoding error.',[
   ('#html-entity-examples','Compare HTML reference contexts'),('/guides/url-encoding-query-parameters/#html-context','Separate URL encoding from HTML escaping')]),
 ],
 'url-parser':[
  ('url-parser-error','Check the URL and any explicit base','Use an HTTP or HTTPS address. Relative references need an explicit HTTP/HTTPS base. Check the source’s intended URL spelling; this inspector rejects surrounding whitespace, line breaks and backslashes. Parsing does not fetch the destination.',[
   ('#url-parser-example','Review complete URL and relative-reference examples'),('/guides/url-encoding-query-parameters/#query-contract','Check URL structure and query construction')]),
  ('url-parser-query-issues','Keep the encoded fields while checking decoding errors','The URL structure parsed, but one or more query fields failed strict percent or UTF-8 decoding. Failed decoded fields are null in JSON; their encoded text and error remain available. Check the original source rather than replacing unknown bytes or guessing a value.',[
   ('/guides/url-encoding-query-parameters/#plus-and-space','Review plus, space and percent escapes'),('/url-encode-decode/#topic-tool','Check one complete encoded component')]),
 ],
 'hex-to-rgb':[
  ('color-error','Check HEX digits or the separate channel fields','Use 3, 4, 6 or 8 HEX digits, optionally prefixed with #. In RGB input mode, use whole channels from 0 to 255 and an optional decimal alpha from 0 to 1. CSS function strings and named colors are outside this input format.',[
   ('#color-reference','Review short HEX and alpha examples'),('/hex-to-rgba/#hex-alpha','Check 8-digit alpha placement and rounding')]),
 ],
 'hex-to-rgba':[
  ('rgba-error','Check the HEX color and opacity source','Use 3- or 6-digit HEX with a separate decimal opacity from 0 to 1, or 4- or 8-digit HEX with embedded alpha. Embedded alpha takes precedence and disables the separate opacity control. Paste numeric RGB channels in the reverse converter instead.',[
   ('#hex-alpha','Review complete HEX and opacity examples'),('/hex-to-rgb/#topic-tool','Use separate RGB input fields')]),
 ],
}

def escaped(value):return html.escape(value,quote=True)

def workflow_anchor(href,label):
 return bom_file_link(label) if href==BOM_FILE_URL else '<a href="'+escaped(href)+'">'+escaped(label)+'</a>'

def enrich_workflow_links(slug,body):
 if slug not in NEXT_STEPS:return body
 for identifier,title,note,links in ERROR_HELP.get(slug,[]):
  marker='id="'+identifier+'"';assert body.count(marker)==1,(slug,identifier)
  start=body.index(marker);end=body.index('</p>',start)+len('</p>')
  heading=identifier+'-help-title'
  help='<aside class="workflow-error-help" aria-labelledby="'+heading+'"><h3 id="'+heading+'">'+escaped(title)+'</h3><p>'+escaped(note)+'</p><ul>'+''.join('<li>'+workflow_anchor(href,label)+'</li>' for href,label in links)+'</ul></aside>'
  body=body[:end]+help+body[end:]
 cards=''.join('<li>'+workflow_anchor(href,title)+'<p>'+escaped(note)+'</p></li>' for href,title,note in NEXT_STEPS[slug])
 intro=NEXT_INTROS.get(slug,'Copy the result you want to use, open the next tool and paste it there. Worked-case links open public examples you can choose to load.')
 title=NEXT_HEADINGS.get(slug,'Choose the next step for your data')
 section='<section class="workflow-next" id="workflow-next" aria-labelledby="workflow-next-title"><span class="eyebrow">CONTINUE WITH YOUR RESULT</span><h2 id="workflow-next-title">'+escaped(title)+'</h2><p>'+escaped(intro)+'</p><ul>'+cards+'</ul></section>'
 marker='<section class="learn">';assert body.count(marker)==1,slug
 return body.replace(marker,section+marker,1)

GUIDE_TOC={
 'guides/csv-json-jsonl':('#conversion-loss',[
  ('indexed-jsonl-files','Large JSONL files'),('nested-header-mapping','Nested CSV headers'),('json-export-paths','JSON fields to CSV'),('array-expansion','Array items to rows'),('column-contracts','Column types & empty cells')]),
 'guides/compare-json-files':('#decision-faq',[('explicit-review-rules','Array & ignored-path rules')]),
 'guides/json-parse-errors':('#workflow-faq',[('regex-pattern-escaping','Regex string escaping')]),
 'guides/css-clamp-fluid-typography':('#decision-faq',[('container-token-workflow','Container tokens')]),
 'guides/save-base64-image':('#image-errors',[('embed-image','Use in HTML')]),
}

# These introductions answer the task before the longer technical walkthrough.
# Links contain only public routes/fragments and never carry entered values.
GUIDE_ENTRIES={
 'guides/utf8-bom':{
  'answer':'A UTF-8 BOM is the optional leading byte sequence <code>EF BB BF</code>. UTF-8 with BOM and UTF-8 without BOM use the same payload encoding; the signature adds three bytes. Remove it only when the receiving format requires that policy, preserving the original file and any embedded <code>U+FEFF</code>.',
  'links':[('#bom-file-checker','Check a file for a BOM'),('/hex-to-text/#topic-tool','Inspect HEX bytes'),('#bom-remove','See BOM removal code'),('#bom-data-formats','Check CSV and JSONL rules')],
 },
 'guides/json-double-encoding':{
  'answer':'Double-encoded JSON is a JSON string containing another JSON document. One parse returns a string; a second parse is appropriate only when that string is documented to contain JSON. Backslashes alone do not prove double encoding. Inspect the value type and decode one identified layer.',
  'links':[('/json-unescape/#topic-tool','Open JSON unescape'),('/guides/json-parse-errors/#parse-contract','Check JSON parsing errors')],
 },
 'guides/fix-invalid-base64':{
  'answer':'An invalid Base64 string can fail because of its wrapper, alphabet, length, padding or unused bits. Check the Base64 bytes first, then UTF-8. This checker accepts valid unpadded input but rejects malformed padding; valid bytes may still represent binary data instead of text.',
  'links':[('/base64/#topic-tool','Open Base64 decoder'),('#base64-error-examples','Try diagnosis examples')],
 },
 'guides/url-encoding-query-parameters':{
  'answer':'Encode each query parameter value before combining it with a URL. Component encoding turns a space into <code>%20</code> and a literal plus into <code>%2B</code>. Form-value encoding uses <code>+</code> for a space. Full URI mode preserves structural separators and does not replace encoding individual values.',
  'links':[('/url-encode-decode/#topic-tool','Open URL encode / decode'),('/url-parser/#topic-tool','Inspect URL query pairs')],
 },
 'guides/javascript-regex-capture-groups':{
  'answer':'Capturing groups retain parts of a match for inspection or replacement. JavaScript replacement templates use <code>$1</code> for a numbered group and <code>$&lt;name&gt;</code> for a named group. Use <code>g</code> to replace every match. Pattern text, a JavaScript string and a JSON string are separate representations.',
  'links':[('/regex-tester/#topic-tool','Open JavaScript regex tester'),('#regex-substitution','Compare replacement tokens')],
 },
 'guides/rem-vs-em':{
  'answer':'For ordinary elements, <code>rem</code> uses the root font size. An <code>em</code> value in <code>font-size</code> uses the inherited font size; in padding it uses the element’s own font size. Thus <code>1.5rem</code> equals <code>24px</code> only at a <code>16px</code> root. These are CSS pixels, not physical screen pixels.',
  'links':[('#try-units','Try root and parent sizes'),('/px-to-rem/#topic-tool','Convert PX to REM'),('/rem-to-px/#find-root-size','Find your page’s root size')],
 },
 'guides/css-clamp-fluid-typography':{
  'answer':'A CSS <code>clamp(minimum, preferred, maximum)</code> rule limits a preferred size to chosen bounds. Derive the preferred value from two font sizes and two widths. A rule mixing <code>rem</code> and <code>vw</code> matches those endpoints at the stated reference root; changing the root can move the fluid interval. Test real text resizing in the finished layout.',
  'links':[('/css-clamp-generator/#topic-tool','Open CSS clamp generator'),('#fluid-lab','Test the fixed example'),('#fluid-zoom','Check real text resizing')],
 },
 'guides/save-base64-image':{
  'answer':'To save a Base64 image, decode the complete payload, preview the detected image format and download the original file bytes. The viewer accepts raw standard Base64 or a Base64 data URL for PNG, JPEG, GIF and WebP, up to 10 MB. Changing a filename or media-type header does not convert the image format.',
  'links':[('/base64-to-image/#topic-tool','Open Base64 image viewer'),('#complete-sample','Try the complete PNG example'),('#image-errors','Diagnose a failed preview')],
 },
 'guides/utf8-bytes-characters':{
  'answer':'UTF-8 represents Unicode text as bytes; ASCII characters use the same single bytes in both encodings. A character count depends on whether you count UTF-16 units, code points or user-perceived characters. HEX and Base64 represent bytes, so valid encoded data may still be invalid UTF-8. Compare exact bytes before interpreting them as text.',
  'links':[('#advanced-guide-lab','Compare complete byte examples'),('/base64url-decode/#topic-tool','Inspect Base64URL bytes'),('#hex-vs-base64','Compare HEX and Base64 sizes')],
 },
 'guides/unix-timestamp-seconds-vs-milliseconds':{
  'answer':'Multiply epoch seconds by <code>1,000</code> to obtain epoch milliseconds. For example, <code>1700000000</code> seconds and <code>1700000000000</code> milliseconds describe the same instant. Ten or thirteen digits are clues, not unit definitions. Choose the producer’s documented unit; changing the display timezone changes the calendar representation, not the instant.',
  'links':[('/unix-timestamp-converter/#topic-tool','Open Unix timestamp converter'),('#compare-epoch-units','Compare seconds and milliseconds'),('#timestamp-zone','Check UTC and offsets')],
 },
 'guides/yaml-vs-json':{
  'answer':'YAML and JSON can represent the same supported data values with different notation. This converter uses YAML 1.2 core rules: <code>true</code> is a boolean, while <code>yes</code> remains a string. JSON has no comments or anchor notation. Conversion preserves supported values, not the original source layout; application-schema validation is a separate check.',
  'links':[('/yaml-to-json/#topic-tool','Open YAML ↔ JSON converter'),('#format-lab','Try complete type examples'),('#conversion-loss','Review what conversion loses')],
 },
 'guides/json-parse-errors':{
  'answer':'Before using <code>JSON.parse</code>, confirm that the value is JSON text and has not already been parsed. An empty body, an HTML response and invalid JSON syntax need different fixes. Inspect the original source at the reported location instead of deleting backslashes blindly. Valid JSON can still lose exact large-integer values in a Number-based parser.',
  'links':[('/json-minify/#topic-tool','Validate JSON source'),('/json-minify/#json-schema','Check a JSON data contract'),('/json-minify/#json-repair','Preview limited syntax fixes'),('#workflow-lab','Try complete parsing examples'),('#number-precision','Check numeric precision')],
 },
 'guides/csv-json-jsonl':{
  'answer':'Choose CSV cell types before conversion so identifiers such as <code>001</code> remain strings. A JSON array is one document; JSONL puts one complete value on each record line. Quoted CSV fields may contain line breaks, so a physical line is not always a CSV record. Check nulls, missing fields and nested values before assuming a round trip preserves their meaning.',
  'links':[('/csv-to-json/#topic-tool','Open CSV ↔ JSON converter'),('/jsonl-viewer/#jsonl-file-workflow','Inspect a local JSONL file'),('#conversion-loss','Check round-trip limits')],
 },
 'guides/compare-json-files':{
  'answer':'Compare JSON values under explicit rules. Whitespace and object-member order can change the source text without changing its values; array order, missing fields and value types can change the result. Choose ordered, unordered or keyed array matching deliberately, and record any ignored paths. Equality under selected rules does not establish that an API change is compatible with its consumers.',
  'links':[('/json-compare/#topic-tool','Open JSON comparison'),('/json-compare/#json-patch','Generate or apply JSON Patch'),('/json-compare/#merge-patch','Generate or apply Merge Patch'),('/json-compare/#json-patch-vs-merge-patch','Compare Patch and Merge Patch'),('#comparison-lab','Read a complete comparison report'),('#explicit-review-rules','Choose array and ignored-path rules')],
 },
}

def enrich_guide_entry(slug,body):
 if slug not in GUIDE_ENTRIES:return body
 entry=GUIDE_ENTRIES[slug]
 marker='<p class="guide-deck">';assert body.count(marker)==1,slug
 start=body.index(marker);end=body.index('</p>',start)+len('</p>')
 body=body[:start]+marker+entry['answer']+'</p>'+body[end:]
 actions='<nav class="guide-entry-actions" aria-label="Tools and relevant guide sections">'+''.join('<a'+(' class="button primary"' if i==0 else '')+' href="'+escaped(href)+'">'+escaped(label)+'</a>' for i,(href,label) in enumerate(entry['links']))+'</nav>'
 marker='<p class="guide-byline">';assert body.count(marker)==1,slug
 return body.replace(marker,actions+marker,1)

def enrich_guide_navigation(slug,body):
 body=enrich_guide_entry(slug,body)
 if slug not in GUIDE_TOC:return body
 before,links=GUIDE_TOC[slug];start=body.index('<nav class="guide-toc"');end=body.index('</nav>',start)
 nav=body[start:end]
 for identifier,_ in links:assert 'id="'+identifier+'"' in body and 'href="#'+identifier+'"' not in nav,(slug,identifier)
 marker='<a href="'+before+'"';assert marker in nav,(slug,before)
 additions=''.join('<a href="#'+identifier+'">'+escaped(label)+'</a>' for identifier,label in links)
 return body[:start]+nav.replace(marker,additions+marker,1)+body[end:]
