import {createJsonlFileClient} from './jsonl-file-client.js';
import {FILE_LIMITS} from './jsonl-file-core.js';
import {JSONL_FILE_CASE} from './jsonl-file-case.js';
import {JSONL_SEARCH_CASE} from './jsonl-search-case.js';

export function initJsonlFileUI({$,$$,text,showError,download}){
 let client=null,summary=null,currentPage=null,detail=null,artifact=null,revision=0,navRevision=0,busy=null,appliedSearch=null,searchDirty=false;
 const panel=$('#jsonl-file-workflow'),field=$('#jf-file'),format=$('#jf-format'),scope=$('#jf-scope');
 function active(){return !panel.hidden;}
 function open(fileMode=true){panel.hidden=!fileMode;$('#jsonl-text-workflow').hidden=fileMode;for(const button of $$('[data-jsonl-workflow]')){const selected=(button.dataset.jsonlWorkflow==='file')===fileMode;button.setAttribute('aria-pressed',String(selected));button.classList.toggle('selected',selected);}}
 function clearOutput(){artifact=null;$('#jf-output').value='';$('#jf-download').disabled=true;$('#jf-manifest').disabled=true;text('#jf-export-note','Choose an export scope, then create its complete result. All records is the default; error reports always cover the complete file.');}
 function controls(){
  const ready=!!summary&&!busy,view=scope.value==='view',selection=view?(!searchDirty?currentPage?.selection:null):summary?{selectedRecords:summary.total,selectedErrors:summary.errors,sourceErrors:summary.errors,excludedRecords:0}:null;
  $('#jf-cancel').disabled=!busy;$('#jf-export').disabled=!ready||!selection||!!selection.selectedErrors;$('#jf-errors-download').disabled=!ready||!summary.errors;
  scope.disabled=!ready;
  text('#jf-scope-note',selection?`${view?'Current filtered view':'All records'}: ${selection.selectedRecords.toLocaleString()} of ${summary.total.toLocaleString()} records · ${selection.selectedErrors.toLocaleString()} selected errors · ${selection.excludedRecords.toLocaleString()} excluded. Complete-file errors: ${summary.errors.toLocaleString()}.${view&&appliedSearch?` Search did not examine ${appliedSearch.invalidUtf8} invalid UTF-8 and ${appliedSearch.oversized} oversized records.`:''}${selection.selectedErrors?' Data export is blocked for this scope.':''}`:view?'Apply a complete search or clear it before exporting the current view.':'Inspect a file to choose an export scope.');
  for(const id of ['filter','page-size'])$('#jf-'+id).disabled=!ready||searchDirty||!summary.total;
  for(const id of ['jump','go'])$('#jf-'+id).disabled=!ready||!summary.total;
  for(const id of ['search','search-case'])$('#jf-'+id).disabled=!summary||busy==='scan'||busy==='export';
  $('#jf-search-run').disabled=!ready;
  $('#jf-search-clear').disabled=!summary||busy==='scan'||busy==='export'||(!searchDirty&&!appliedSearch&&!$('#jf-search').value);
  $('#jf-prev').disabled=!ready||searchDirty||!currentPage||currentPage.page===0;$('#jf-next').disabled=!ready||searchDirty||!currentPage||currentPage.page+1>=currentPage.pages;
  $('#jf-csv-options').hidden=format.value!=='csv';
 }
 function reset(message='Choose an indexed JSONL file to begin.'){
  revision++;navRevision++;client?.close();client=null;summary=null;currentPage=null;detail=null;busy=null;appliedSearch=null;searchDirty=false;scope.value='all';clearOutput();
  $('#jf-rows').replaceChildren();$('#jf-record').value='';text('#jf-record-copy','');$('[data-copy="jf-record-copy"]').disabled=true;$('#jf-record-view').disabled=true;
  for(const id of ['total','valid','errors'])text('#jf-'+id,'—');text('#jf-status',message);text('#jf-record-note','');text('#jf-selected','Select a record');text('#jf-page-label','No pages');text('#jf-file-note','');$('#jf-progress').hidden=true;text('#jf-progress-label','');
  showError('#jf-error',null);showError('#jf-search-error',null);$('#jf-filter').value='all';$('#jf-jump').value='1';$('#jf-search').value='';$('#jf-search-case').checked=false;$('#jf-search-match').hidden=true;text('#jf-search-snippet','');text('#jf-search-status','No source-text filter. Inspect a file, then search its complete UTF-8 records.');controls();
 }
 function progress(data,ticket){if(ticket!==revision)return;const percent=data.totalBytes?Math.floor(data.bytes/data.totalBytes*100):100;$('#jf-progress').hidden=false;$('#jf-progress').value=percent;text('#jf-progress-label',`${data.phase} · ${percent}% · ${data.records.toLocaleString()} records processed`);}
 function showDetail(value){
  detail=value;$('#jf-record').value='';text('#jf-record-copy','');$('[data-copy="jf-record-copy"]').disabled=true;$('#jf-record-view').disabled=!value||!!value.error;$('#jf-search-match').hidden=true;text('#jf-search-snippet','');
  if(!value){text('#jf-selected','No record selected');text('#jf-record-note','');return;}
  text('#jf-selected',`Record ${value.number} · source line ${value.line} · ${value.error?'invalid':value.type}`);
  const source=$('#jf-record-view').value==='source'&&value.raw!==null;
  let display=source?value.raw:value.display;if(display.length>FILE_LIMITS.recordPreview)display=display.slice(0,FILE_LIMITS.recordPreview).replace(/[\uD800-\uDBFF]$/,'')+'\n… Display truncated; Copy original record retains complete source.';
  $('#jf-record').value=display;
  if(value.raw!==null){text('#jf-record-copy',value.raw);$('[data-copy="jf-record-copy"]').disabled=!value.raw.length;}
  text('#jf-record-note',`Bytes ${value.start}–${value.end} (end exclusive, LF excluded). ${value.error?(value.error.column?'Column '+value.error.column+': ':'')+value.error.message:'Display changes layout only; Copy original record retains its source text.'}${value.clipped?' The formatted display is truncated.':''}`);
  if(value.match){const m=value.match;$('#jf-search-match').hidden=false;text('#jf-search-match-note',`First source match: UTF-16 offsets ${m.start}–${m.end} in this record (end exclusive). Snippet starts at offset ${m.snippetStart}${m.before||m.after?'; surrounding source is omitted':''}. Copy original record retains the complete source.`);text('#jf-search-snippet',m.snippet);}
  for(const button of $$('#jf-rows button'))button.setAttribute('aria-pressed',String(Number(button.dataset.record)===value.number));
 }
 async function page(number=0,jump=null){
  if(!client||!summary||searchDirty)return;const version=revision,ticket=++navRevision;currentPage=null;controls();showError('#jf-error',null);
  try{
   const data=await client.request('page',{filter:$('#jf-filter').value,page:number,size:Number($('#jf-page-size').value),jump});if(version!==revision||ticket!==navRevision)return;currentPage=data;$('#jf-rows').replaceChildren();
   for(const record of data.rows){
    const row=document.createElement('tr');if(record.error)row.className='jsonl-invalid-row';
    const first=document.createElement('td'),button=document.createElement('button');button.className='jsonl-row-button';button.textContent=String(record.number);button.dataset.record=String(record.number);button.setAttribute('aria-label',`View indexed record ${record.number}${record.error?', invalid':''}`);
    button.onclick=async()=>{const version=revision,selected=++navRevision;try{const value=await client.request('detail',{number:record.number});if(version===revision&&selected===navRevision)showDetail(value);}catch(error){if(version===revision&&selected===navRevision)showError('#jf-error',error);}};
    first.append(button);row.append(first);for(const value of [record.line,record.error?'Error':record.type,record.preview||'(blank line)']){const cell=document.createElement('td');cell.textContent=String(value);row.append(cell);}$('#jf-rows').append(row);
   }
   text('#jf-page-label',data.pages?`Page ${data.page+1} of ${data.pages} · ${data.matches.toLocaleString()} matches`:'No matching records');showDetail(data.detail);controls();
  }catch(error){if(version===revision&&ticket===navRevision)showError('#jf-error',error);}
 }
 async function load(file){
  reset('Starting background file inspection…');open();const ticket=revision;busy='scan';controls();text('#jf-file-note',`${file.name} · ${file.size.toLocaleString()} bytes · kept on this device`);
  try{
   if(file.size>FILE_LIMITS.bytes)throw Error('File exceeds 50 MB (50,000,000 bytes).');
   client=createJsonlFileClient();const data=await client.request('open',{file},value=>progress(value,ticket));if(ticket!==revision)return;summary=data;
   for(const id of ['total','valid','errors'])text('#jf-'+id,data[id].toLocaleString());$('#jf-progress').value=100;text('#jf-progress-label',`Inspection complete · 100% · ${data.total.toLocaleString()} records`);
   text('#jf-status',`${data.total.toLocaleString()} records inspected · ${data.valid.toLocaleString()} valid · ${data.errors.toLocaleString()} errors. ${data.errors?'Whole-dataset export is blocked; download diagnostics or repair the source.':'All records validated. Browsing is indexed; the file is not placed in the text editor.'}`);
   $('#jf-jump').max=String(data.total);await page();return data;
  }catch(error){if(ticket===revision){client?.close();client=null;$('#jf-progress').hidden=true;text('#jf-progress-label','Inspection stopped.');showError('#jf-error',error);text('#jf-status','No complete inspection. The file was not exported.');}}
  finally{if(ticket===revision){busy=null;controls();}}
 }
 function clearBrowsing(){navRevision++;currentPage=null;if(artifact?.scope==='view')clearOutput();$('#jf-rows').replaceChildren();showDetail(null);text('#jf-page-label','No current search view');}
 function cancelSearch(message='Search cancelled. No partial matches are shown. Search again or Clear text search.'){
  revision++;client?.cancel();busy=null;appliedSearch=null;searchDirty=true;clearBrowsing();$('#jf-progress').hidden=true;text('#jf-progress-label','Source-text search stopped.');text('#jf-search-status',message);controls();
 }
 function searchChanged(){
  if(!summary)return;
  if(busy==='export'&&scope.value==='view')$('#jf-cancel').click();
  if(busy==='search')cancelSearch('Search changed. Run Search or Clear text search before browsing.');
  else{appliedSearch=null;searchDirty=true;clearBrowsing();text('#jf-search-status','Search changed. Run Search or Clear text search before browsing. Complete-file totals and exports are unchanged.');controls();}
  showError('#jf-search-error',null);
 }
 async function clearSearch(jump=null){
  if(!client||!summary||busy==='scan'||busy==='export')return;
  if(busy==='search')cancelSearch();
  const ticket=++revision;busy='search';appliedSearch=null;searchDirty=true;clearBrowsing();$('#jf-search').value='';showError('#jf-search-error',null);controls();
  try{
   await client.request('clear-search');if(ticket!==revision)return;
   searchDirty=false;text('#jf-search-status','No source-text filter. All-record exports cover the complete file; choose Current filtered view to export the displayed selection.');
   if(jump!==null)$('#jf-filter').value='all';await page(jump===null?0:Math.floor((jump-1)/Number($('#jf-page-size').value)),jump);
  }catch(error){if(ticket===revision)showError('#jf-search-error',error);}
  finally{if(ticket===revision){busy=null;controls();}}
 }
 async function search(){
  if(!client||!summary||busy)return;
  const query=$('#jf-search').value;if(!query){await clearSearch();return;}
  const ticket=++revision;busy='search';searchDirty=true;appliedSearch=null;clearBrowsing();showError('#jf-search-error',null);text('#jf-search-status','Searching the complete file. No partial matches are shown.');controls();
  try{
   const found=await client.request('search',{query,caseSensitive:$('#jf-search-case').checked},data=>progress(data,ticket));if(ticket!==revision)return;
   appliedSearch=found;searchDirty=false;$('#jf-progress').value=100;text('#jf-progress-label','Source-text search complete · 100%');
   text('#jf-search-status',`${found.matched.toLocaleString()} of ${found.total.toLocaleString()} source records match ${JSON.stringify(found.query)} · ${found.caseSensitive?'case-sensitive':'case-insensitive'}. Records searched: ${found.searched.toLocaleString()}. Not searched: ${found.invalidUtf8.toLocaleString()} invalid UTF-8 / ${found.oversized.toLocaleString()} over 1 MB. All records is still the default export scope; choose Current filtered view explicitly.`);await page();
  }catch(error){if(ticket===revision){$('#jf-progress').hidden=true;text('#jf-progress-label','Search stopped.');text('#jf-search-status','No complete search result. Search again or Clear text search.');showError('#jf-search-error',error);}}
  finally{if(ticket===revision){busy=null;controls();}}
 }
 async function exportFile(errorsOnly=false){
  if(!client||!summary||busy||(!errorsOnly&&scope.value==='view'&&(searchDirty||!currentPage)))return;clearOutput();showError('#jf-error',null);const ticket=revision;busy='export';controls();
  const options={columns:$('#jf-csv-columns').value,delimiter:$('#jf-csv-delimiter').value==='tab'?'\t':$('#jf-csv-delimiter').value,newline:$('#jf-csv-ending').value==='crlf'?'\r\n':'\n',protect:$('#jf-csv-protect').checked};
  try{
   const value=await client.request('export',{format:errorsOnly?'errors':format.value,options,scope:scope.value,filter:$('#jf-filter').value,expectedSearch:appliedSearch?{query:appliedSearch.query,caseSensitive:appliedSearch.caseSensitive}:null},data=>progress(data,ticket));if(ticket!==revision)return;artifact=value;$('#jf-output').value=value.preview;$('#jf-download').disabled=false;$('#jf-manifest').disabled=false;
   $('#jf-progress').value=100;text('#jf-progress-label',`Export complete · ${value.bytes.toLocaleString()} UTF-8 bytes`);text('#jf-export-note',`${value.bytes.toLocaleString()} UTF-8 bytes. ${value.previewOnly?'Only the first 20,000 characters are displayed; Download saves the complete result.':'The complete output is displayed.'} ${value.note}`);
  }catch(error){if(ticket===revision){$('#jf-progress').hidden=true;text('#jf-progress-label','Export failed. No partial output was created.');showError('#jf-error',error);}}
  finally{if(ticket===revision){busy=null;controls();}}
 }
 for(const button of $$('[data-jsonl-workflow]')){button.disabled=false;button.onclick=()=>open(button.dataset.jsonlWorkflow==='file');}
 $('#jsonl-show-file').disabled=false;$('#jsonl-show-file').onclick=()=>{open();panel.scrollIntoView({block:'start'});};
 $('#jf-example').disabled=false;$('#jf-example').onclick=()=>load(new File([JSONL_FILE_CASE.input],'parsecove-jsonl-errors.jsonl',{type:'application/x-ndjson'}));
 $('#jf-search-example').disabled=false;$('#jf-search-example').onclick=async()=>{const data=await load(new File([JSONL_SEARCH_CASE.input],'parsecove-jsonl-search.jsonl',{type:'application/x-ndjson'}));if(!data||summary!==data)return;$('#jf-search').value=JSONL_SEARCH_CASE.query;$('#jf-search-case').checked=JSONL_SEARCH_CASE.caseSensitive;await search();};
 $('#jf-search').oninput=searchChanged;$('#jf-search-case').onchange=searchChanged;$('#jf-search-run').onclick=search;$('#jf-search-clear').onclick=()=>clearSearch();
 $('#jf-search').onkeydown=event=>{if(event.key==='Enter'&&!event.isComposing){event.preventDefault();search();}};
 field.disabled=false;field.onchange=()=>{const file=field.files[0];if(file)load(file);field.value='';};
 $('#jf-clear').disabled=false;$('#jf-clear').onclick=()=>reset('File released. Choose another file or return to editable text mode.');
 $('#jf-cancel').onclick=()=>{if(busy==='scan'){reset('Inspection cancelled. No partial result is available.');return;}if(busy==='search'){cancelSearch();return;}if(busy==='export'){revision++;navRevision++;client.cancel();busy=null;clearOutput();$('#jf-progress').hidden=true;text('#jf-progress-label','Export cancelled.');text('#jf-export-note','Export cancelled. The complete file index remains available.');controls();}};
 $('#jf-filter').onchange=()=>{if(busy==='export'&&scope.value==='view')$('#jf-cancel').click();if(artifact?.scope==='view')clearOutput();page();};$('#jf-page-size').onchange=()=>page();$('#jf-prev').onclick=()=>page(currentPage.page-1);$('#jf-next').onclick=()=>page(currentPage.page+1);
 $('#jf-go').onclick=()=>{const number=Number($('#jf-jump').value);if(!/^\d+$/.test($('#jf-jump').value)||!Number.isSafeInteger(number)||number<1||number>summary.total){showError('#jf-error',Error('Choose a record number from 1 to '+summary.total+'.'));return;}clearSearch(number);};
 $('#jf-record-view').onchange=()=>showDetail(detail);$('#jf-export').onclick=()=>exportFile();$('#jf-errors-download').onclick=()=>exportFile(true);
 for(const id of ['format','csv-columns','csv-delimiter','csv-ending','csv-protect']){const element=$('#jf-'+id);element.disabled=false;element.onchange=()=>{if(busy==='export'){$('#jf-cancel').click();}clearOutput();controls();};}
 scope.onchange=()=>{if(busy==='export')$('#jf-cancel').click();clearOutput();controls();};
 $('#jf-manifest').onclick=()=>{if(artifact)download(JSON.stringify(artifact.manifest,null,2)+'\n','parsecove-jsonl-selection.json','application/json;charset=utf-8');};
 $('#jf-download').onclick=()=>{if(artifact){const extension=artifact.format==='array'?'json':artifact.format==='csv'?'csv':'jsonl';download(artifact.blob,artifact.format==='errors'?'parsecove-jsonl-diagnostics.jsonl':`parsecove-${artifact.scope==='view'?'selected-records':'records'}.${extension}`,artifact.blob.type);}};
 window.addEventListener('pagehide',()=>reset('File reader closed because the page was left. Reopen your file to continue.'));
 reset();const direct=['#jsonl-file-workflow','#jf-export-title','#jf-search-area'].includes(location.hash);open(direct);if(direct)requestAnimationFrame(()=>$(location.hash).scrollIntoView({block:'start'}));
 return {active,showText(){open(false);},showCsv(){open();format.value='csv';clearOutput();controls();$('#jf-export-title').scrollIntoView({block:'start'});}};
}
