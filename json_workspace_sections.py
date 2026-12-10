"""Task links and explicit public-case entry points on existing JSON tool routes."""
def navigation(body,marker,label,links):
    assert body.count(marker)==1,marker
    items=''.join('<a href="#'+target+'"'+(' data-workspace-jump="'+key+'"' if key else '')+'>'+text+'</a>' for target,key,text in links)
    return body.replace(marker,'<nav class="workspace-task-links" aria-label="'+label+'">'+items+'</nav>'+marker,1)

def case_loader(body,section,key,note,label='Load this example in the tool'):
    start=body.index('id="'+section+'"');end=body.index('</h2>',start)+len('</h2>')
    markup='<div class="workspace-example-loader"><button type="button" class="button" data-workspace-example="'+key+'" disabled>'+label+'</button><span>'+note+'</span></div>'
    return body[:end]+markup+body[end:]

def minify_workspace(body):
    body=navigation(body,'<section class="workbench json-workbench">','JSON document workspace',[
        ('json-input','input','Input'),('jsonpath','jsonpath','Query &amp; extract (JSONPath)'),('json-output-label','result','Result'),('jm-explorer','tree','Source tree'),('json-schema','','Schema validation'),('json-repair','','Repair preview'),('json-tree-case','','Exact-path worked example')])
    body=case_loader(body,'json-tree-case','tree','Replaces the JSON input with this public example and selects its exact source path.','Load and inspect this example')
    body=body.replace('id="json-output-label" for=','id="json-output-label" tabindex="-1" for=',1)
    return body.replace('id="json-error" class=','id="json-error" tabindex="-1" class=',1)

def compare_workspace(body):
    body=navigation(body,'<section class="workbench compare-workbench">','JSON comparison workspace',[
        ('compare-left','left','Left input'),('compare-right','right','Right input'),('compare-array-mode','rules','Rules'),('diff-title','result','Result'),('compare-explorers','trees','Source trees'),('json-patch','','JSON Patch'),('merge-patch','','Merge Patch'),('json-schema','','Result schema check'),('compare-keyed-case','','Keyed review example')])
    marker='<p class="hint">Unordered mode applies to all arrays';assert marker in body
    actions='<div class="workspace-settings-actions"><button type="button" class="button primary" data-workspace-action="compare" disabled>Compare with these rules</button><a href="#compare-left" data-workspace-jump="left">View inputs</a><a href="#diff-title" data-workspace-jump="result">View result</a></div>'
    body=body.replace(marker,actions+marker,1)
    body=case_loader(body,'compare-keyed-case','keyed','Replaces both JSON inputs and comparison rules with this public example.')
    body=body.replace('id="diff-title">','id="diff-title" tabindex="-1">',1)
    return body.replace('id="compare-error" class=','id="compare-error" tabindex="-1" class=',1)

def jsonl_workspace(body):
    marker='<span class="quiet">No input uploads</span>';assert body.count(marker)==1
    jumps='<nav class="workspace-jumps" aria-label="Current JSONL workspace"><a href="#jsonl-input" data-workspace-jump="input">Input</a><a href="#jsonl-search" data-workspace-jump="browse">Browse</a><a href="#jsonl-output-format" data-workspace-jump="export">Export</a></nav>'
    body=body.replace(marker,jumps,1)
    marker='<a href="#jsonl-csv-example">See the complete CSV case</a>';assert marker in body
    body=body.replace(marker,marker+'<a href="#jsonl-file-example">See the indexed error case</a>',1)
    body=case_loader(body,'jsonl-csv-example','jsonl-csv','Replaces the editable input and export settings. Review them, then choose Create export.')
    body=case_loader(body,'jsonl-file-example','indexed','Replaces the currently indexed file with this public four-record error case. Editable text stays separate.','Load this indexed error example')
    # The same export actions follow the CSV choices in every data format.
    actions='<div class="actions"><button class="button primary" id="jf-export" disabled>Create data export</button><button class="button" id="jf-errors-download" disabled>Create error report</button></div>'
    assert body.count(actions)==1
    body=body.replace(actions,'',1)
    marker='</fieldset><label for="jf-output">';assert body.count(marker)==1
    body=body.replace(marker,'</fieldset>'+actions+'<label for="jf-output">',1)
    body=body.replace('id="jsonl-summary" role=','id="jsonl-summary" tabindex="-1" role=',1)
    return body.replace('id="jf-status" role=','id="jf-status" tabindex="-1" role=',1)
