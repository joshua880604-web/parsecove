"""Task-specific recommendations; complete tool discovery remains in the main directory."""
RELATED={
 'unix-timestamp-converter':['guides/unix-timestamp-seconds-vs-milliseconds','json-unescape','base64url-decode'],
 'px-to-rem':['rem-to-px','css-clamp-generator','guides/rem-vs-em','hex-to-rgb'],
 'rem-to-px':['px-to-rem','css-clamp-generator','guides/rem-vs-em','hex-to-rgb'],
 'css-clamp-generator':['px-to-rem','rem-to-px','guides/rem-vs-em'],
 'base64':['base64url-decode','hex-to-text','base64-to-image','guides/fix-invalid-base64'],
 'base64url-decode':['base64','url-encode-decode','hex-to-text','guides/fix-invalid-base64'],
 'base64-to-image':['image-to-base64','guides/save-base64-image','guides/fix-invalid-base64','base64'],
 'image-to-base64':['base64-to-image','guides/save-base64-image','base64'],
 'hex-to-rgb':['hex-to-rgba','px-to-rem','rem-to-px'],
 'hex-to-rgba':['hex-to-rgb','px-to-rem','rem-to-px'],
 'json-unescape':['guides/json-double-encoding','guides/json-parse-errors','json-minify','html-encode-decode'],
 'json-minify':['json-compare','json-unescape','jsonl-viewer','guides/json-parse-errors'],
 'json-compare':['json-minify','guides/json-parse-errors','yaml-to-json','csv-to-json'],
 'hex-to-text':['base64url-decode','base64','guides/fix-invalid-base64','url-encode-decode'],
 'yaml-to-json':['guides/yaml-vs-json','csv-to-json','json-minify'],
 'csv-to-json':['yaml-to-json','jsonl-viewer','json-minify','guides/csv-json-jsonl'],
 'jsonl-viewer':['csv-to-json','json-minify','json-compare','guides/csv-json-jsonl'],
 'html-encode-decode':['url-encode-decode','json-unescape','base64','guides/url-encoding-query-parameters'],
 'url-encode-decode':['html-encode-decode','base64url-decode','json-unescape','guides/url-encoding-query-parameters'],
 'uuid-generator':['csv-to-json','json-minify','json-compare'],
}
TOOL_GROUPS=[
 ('Data formats',['yaml-to-json','csv-to-json','jsonl-viewer','json-minify','json-compare','json-unescape','uuid-generator'],'Work with configuration, records, escaped strings and test IDs.'),
 ('Encoding & images',['base64','base64url-decode','html-encode-decode','url-encode-decode','hex-to-text','base64-to-image','image-to-base64'],'Inspect text, encoding contexts, bytes and image representations.'),
 ('CSS & layout',['px-to-rem','rem-to-px','css-clamp-generator','hex-to-rgb','hex-to-rgba'],'Choose units, fluid type, color channels and opacity for your page.'),
 ('Time & dates',['unix-timestamp-converter'],'Check timestamp units and convert explicit dates.'),
]
