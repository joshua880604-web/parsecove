"""Task entry links, explicit example loading and local workspace navigation."""
import re

def actions(name):
    return '<div class="csv-settings-actions"><button class="button primary" data-csv-apply="'+name+'" disabled>Convert with these settings</button><a href="#data-input" data-csv-jump="input">View input</a><a href="#data-output-label" data-csv-jump="result">View result</a></div>'

def csv_workspace(body):
    marker='<section class="workbench data-workbench">';assert marker in body
    links='<nav class="csv-workflow-links" aria-label="CSV worked examples"><strong>Start with a worked example</strong><a href="#csv-column-case">CSV columns &amp; types</a><a href="#json-csv-case">JSON fields to CSV</a><a href="#json-csv-expand-case">Order items to CSV</a></nav>'
    body=body.replace(marker,links+marker,1)
    marker='<span class="quiet">Local files &amp; pasted text</span>'
    if marker not in body:marker='<span class="quiet">Local files & pasted text</span>'
    assert marker in body
    body=body.replace(marker,'<nav class="csv-workspace-jumps" aria-label="CSV workspace sections"><a href="#data-input" data-csv-jump="input">Input</a><a href="#csv-data-types" data-csv-jump="settings">Settings</a><a href="#data-output-label" data-csv-jump="result">Result</a></nav>',1)
    for prefix,name in [('Paths are relative to each object record;','selection'),('For primitive items or an entire item value,','expansion')]:
        marker='<p class="hint">'+prefix;assert marker in body
        body=body.replace(marker,actions(name)+marker,1)
    marker='<p class="hint">In nested modes, target names use';assert marker in body
    body=body.replace(marker,actions('columns')+marker,1)
    # Preserve every explanation in native disclosure controls; inputs and policy choices stay visible.
    paragraphs=[
        ('Paths are relative to each object record;','Pointer syntax and selected-column limits'),
        ('For primitive items or an entire item value,','Parent and item pointer syntax'),
        ('Every source record still validates.','Validation and expansion limits'),
        ('Flattening walks object fields','Layout rules and export limits'),
    ]
    for prefix,title in paragraphs:
        pattern=r'<p class="hint">'+re.escape(prefix)+r'.*?</p>'
        body,count=re.subn(pattern,lambda match:'<details class="csv-settings-help"><summary>'+title+'</summary>'+match[0]+'</details>',body,count=1,flags=re.S)
        assert count==1,prefix
    for section,button in [('csv-column-case','csv-column-example'),('json-csv-case','json-csv-example'),('json-csv-expand-case','json-csv-expand-example')]:
        start=body.index('id="'+section+'"');end=body.index('</h2>',start)+len('</h2>')
        load='<div class="csv-example-loader"><button class="button" data-load-csv-example="'+button+'" disabled>Load this example in the tool</button><span>Replaces the input and settings with this public example.</span></div>'
        body=body[:end]+load+body[end:]
    body=body.replace('id="data-error" role="alert"','id="data-error" role="alert" tabindex="-1"',1)
    body=body.replace('id="data-output-label" for=','id="data-output-label" tabindex="-1" for=',1)
    return body
