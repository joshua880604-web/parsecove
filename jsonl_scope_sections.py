"""Explicit indexed JSONL export scope; editable mode keeps its original contract."""
def scope_guide(body):
    replacements={
        'Any invalid row blocks data export, while a separate diagnostic JSONL report keeps the original numbers and byte offsets.':'Any invalid row blocks whole-file data export. An explicit Current filtered view export checks every selected record instead; choose Valid records deliberately if excluding errors. The complete-file totals and separate diagnostic report still retain all source errors and original byte offsets.',
        'Data exports and error reports still cover the complete file.':'All records remains the default export scope. Choose Current filtered view explicitly to export the completed search and status selection; paging never narrows that selection. Review selected/error/excluded counts, then download the selection manifest for original record ranges. Zero matches produce an empty result, never the whole file. Error reports always cover the complete file.',
    }
    for old,new in replacements.items():body=body.replace(old,new)
    return body

def add_export_scope(body):
    marker='<div><label for="jf-format">';assert body.count(marker)==1
    control='<div><label for="jf-scope">Data export scope</label><select id="jf-scope" disabled><option value="all">All records — complete file</option><option value="view">Current filtered view — all matching pages</option></select></div>'
    body=body.replace(marker,control+marker,1)
    marker='<fieldset id="jf-csv-options"';assert body.count(marker)==1
    body=body.replace(marker,'<p id="jf-scope-note" class="hint" role="status">All records is the default. Inspect a file to review scope counts.</p>'+marker,1)
    marker='<button class="button" id="jf-download" disabled>Download complete result</button>';assert body.count(marker)==1
    body=body.replace(marker,'<div class="actions">'+marker+'<button class="button" id="jf-manifest" disabled>Download selection manifest</button></div><p class="hint">The manifest records scope, search, counts and inclusive original record ranges in output order. It is a local download and may contain your search text. Current filtered view includes every matching page, not just the rows visible on screen. Invalid selected records block data export; records excluded by a completed search or an explicit status choice remain counted.</p>',1)
    replacements={
        'Export the complete file or its diagnostics':'Choose a data export scope',
        'Any invalid record blocks data exports.':'Any invalid record blocks All records export. Current filtered view checks every selected record; selected errors block data export, with no silent skipping.',
        'Header order follows first occurrence in the complete file.':'Header order follows first occurrence in the selected export scope.',
        'No partial or search-filtered data export is generated.':'All records is the default; a complete search and explicit Current filtered view scope enable a selected export. No partial result is downloaded on failure.',
        'Search changes the browsing view. Data exports still cover the complete file.':'Search changes the browsing view. All records is the default export scope; choose Current filtered view explicitly to export matching records.',
        'Search and status filters change browsing only; data exports and error reports cover the complete file.':'Search and status filters define the view; Current filtered view can export that complete selection. All records is still the default. Error reports always cover the complete file.',
        'JSONL/JSON/CSV data exports remain blocked.':'All-record JSONL/JSON/CSV export remains blocked. Choose Valid records and Current filtered view deliberately to export records 1 and 4; their source ranges remain in the selection manifest.',
        'The complete-file error count remains 1 and data exports stay blocked even if the search hides that record.':'The complete-file error count remains 1 and All records export stays blocked. To export the two valid Alpha matches, choose Valid records and Current filtered view; original records 1 and 2 are selected and record 3 remains in the complete-file diagnostics.',
    }
    for old,new in replacements.items():
        assert old in body,old
        body=body.replace(old,new)
    return body
