"""Three progressively enhanced tasks around the existing shared JSON inputs."""
def compare_task_sections(body):
    marker='<section class="workbench compare-workbench">'
    nav='''<nav class="compare-task-nav" aria-label="Choose JSON task" id="compare-tasks"><a id="compare-tab-compare" href="#comparison-task" data-compare-task="compare"><strong>Compare</strong><span>Review differences with explicit rules</span></a><a id="compare-tab-patch" href="#json-patch" data-compare-task="patch"><strong>JSON Patch</strong><span>Generate or apply explicit operations</span></a><a id="compare-tab-merge" href="#merge-patch" data-compare-task="merge"><strong>Merge Patch</strong><span>Preview recursive object updates</span></a></nav><p class="hint compare-task-note" id="compare-task-note" role="status">Choose a task. Both documents and the comparison rules are shared; switching tasks keeps their current contents and results.</p>'''
    assert body.count(marker)==1
    body=body.replace(marker,nav+marker,1)
    # Keep inputs, file reads, swapping, clearing and rules outside task-specific results.
    common='<div class="compare-shared-actions actions"><button class="button" id="compare-swap">Swap documents</button><button class="button ghost" id="compare-clear">Clear both</button></div>'
    old='<button class="button" id="compare-swap">Swap documents</button><button class="button ghost" id="compare-clear">Clear both</button>'
    assert body.count(old)==1;body=body.replace(old,'',1)
    start=body.index('<fieldset class="compare-rule-options"');end=body.index('</fieldset>',start)+len('</fieldset>')
    rules=body[start:end]
    body=body[:start]+common+'<details class="compare-shared-rules" id="compare-shared-rules" open><summary>Shared comparison rules</summary>'+rules+'</details>'+body[end:]
    start=body.index('<div class="compare-actions">');end=body.index('</section></section>',start)+len('</section>')
    body=body[:start]+'<div id="comparison-task" data-compare-panel="compare" aria-labelledby="compare-tab-compare">'+body[start:end]+'</div>'+body[end:]
    body=body.replace('id="json-patch" aria-labelledby=', 'id="json-patch" data-compare-panel="patch" aria-labelledby=',1)
    body=body.replace('id="merge-patch" aria-labelledby=', 'id="merge-patch" data-compare-panel="merge" aria-labelledby=',1)
    return body
