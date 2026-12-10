"""Search terms for real tool capabilities; no additional pages or search endpoints."""
import html

def task_search_links(icon):
    return '<a data-search="jsonpath json path tester query extract extraction filter arrays nested fields recursive search source locations json task" href="/json-minify/#jsonpath">'+icon('code')+'<span>JSONPath query &amp; extract</span><small>JSON task</small></a>'

ALIASES={
 'csv-to-json':'order items orders nested arrays array rows expand explode flatten json json to csv csv to json csv to jsonl column selection mapping types empty cells spreadsheet export',
 'json-minify':'json tree folding source pointer path search keys values formatter validator minifier jsonpath query extract filter matched values repair comments trailing commas markdown fence preview json schema validator draft7 2020-12 required properties types validation',
 'json-compare':'json diff ignore order fields keyed array matching source paths original values json patch generator apply test rfc6902 json merge patch generator apply rfc7396 null arrays',
 'json-to-json-schema':'json schema generator generate schema from json jsonl samples infer schema required nullable arrays draft7 2020-12',
 'jsonl-viewer':'jsonl ndjson json lines large file 50 mb indexed records jsonl to csv search source text literal matches filtered selection export',
 'url-encode-decode':'urlencode urldecode urlencoded percent encoding decoding spaces plus query parameter component encodeURIComponent decodeURIComponent form value',
 'regex-tester':'regex regexp javascript typescript js checker test tester regular expression capture capturing groups named numbered replace replacement substitution',
}
def search_attr(tool):
    slug,title,category,description,_=tool
    return html.escape(' '.join([slug,title,category,description,ALIASES.get(slug,'')]).lower(),quote=True)
