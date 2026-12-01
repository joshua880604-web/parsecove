import {createJsonlFileClient} from './jsonl-file-client.js';
import {FILE_LIMITS} from './jsonl-file-core.js';
import {JSONL_FILE_CASE} from './jsonl-file-case.js';

export function initJsonlFileUI({$,$$,text,showError,download}){
 let client=null,summary=null,currentPage=null,detail=null,artifact=null,revision=0,navRevision=0,busy=null;
 const panel=$('#jsonl-file-workflow'),field=$('#jf-file'),format=$('#jf-format');
 function active(){return !panel.hidden;}
 function open(fileMode=true){panel.hidden=!fileMode;$('#jsonl-text-workflow').hidden=fileMode;for(const button of $$('[data-jsonl-workflow]')){const selected=(button.dataset.jsonlWorkflow==='file')===fileMode;button.setAttribute('aria-pressed',String(selected));button.classList.toggle('selected',selected);}}
 function clearOutput(){artifact=null;$('#jf-output').value='';$('#jf-download').disabled=true;text('#jf-export-note','Exports include every record; status filters do not select an export subset.');}
 function controls(){
  const ready=!!summary&&!busy;$('#jf-cancel').disabled=!busy;$('#jf-export').disabled=!ready||!!summary.errors;$('#jf-errors-download').disabled=!ready||!summary.errors;
  for(const id of ['filter','page-size','jump','go'])$('#jf-'+id).disabled=!ready||!summary.total;
  $('#jf-prev').disabled=!ready||!currentPage||currentPage.page===0;$('#jf-next').disabled=!ready||!currentPage||currentPage.page+1>=currentPage.pages;
  $('#jf-csv-options').hidden=format.value!=='csv';
 }
 function reset(message='Choose an indexed JSONL file to begin.'){
  revision++;navRevision++;client?.close();client=null;summary=null;currentPage=null;detail=null;busy=null;clearOutput();
  $('#jf-rows').replaceChildren();$('#jf-record').value='';text('#jf-record-copy','');$('[data-copy="jf-record-copy"]').disabled=true;$('#jf-record-view').disabled=true;
  for(const id of ['total','valid','errors'])text('#jf-'+id,'—');text('#jf-status',message);text('#jf-record-note','');text('#jf-selected','Select a record');text('#jf-page-label','No pages');text('#jf-file-note','');$('#jf-progress').hidden=true;text('#jf-progress-label','');
  showError('#jf-error',null);$('#jf-filter').value='all';$('#jf-jump').value='1';controls();
 }
 function progress(data,ticket){if(ticket!==revision)return;const percent=data.totalBytes?Math.floor(data.bytes/data.totalBytes*100):100;$('#jf-progress').hidden=false;$('#jf-progress').value=percent;text('#jf-progress-label',`${data.phase} · ${percent}% · ${data.records.toLocaleString()} records processed`);}
 function showDetail(value){
  detail=value;$('#jf-record').value='';text('#jf-record-copy','');$('[data-copy="jf-record-copy"]').disabled=true;$('#jf-record-view').disabled=!value||!!value.error;
  if(!value){text('#jf-selected','No record selected');text('#jf-record-note','');return;}
  text('#jf-selected',`Record ${value.number} · source line ${value.line} · ${value.error?'invalid':value.type}`);
  const source=$('#jf-record-view').value==='source'&&value.raw!==null;
  let display=source?value.raw:value.display;if(display.length>FILE_LIMITS.recordPreview)display=display.slice(0,FILE_LIMITS.recordPreview).replace(/[\uD800-\uDBFF]$/,'')+'\n… Display truncated; Copy original record retains complete source.';
  $('#jf-record').value=display;
  if(value.raw!==null){text('#jf-record-copy',value.raw);$('[data-copy="jf-record-copy"]').disabled=!value.raw.length;}
  text('#jf-record-note',`Bytes ${value.start}–${value.end} (end exclusive, LF excluded). ${value.error?(value.error.column?'Column '+value.error.column+': ':'')+value.error.message:'Display changes layout only; Copy original record retains its source text.'}${value.clipped?' The formatted display is truncated.':''}`);
  for(const button of $$('#jf-rows button'))button.setAttribute('aria-pressed',String(Number(button.dataset.record)===value.number));
 }
 async function page(number=0,jump=null){
  if(!client||!summary)return;const version=revision,ticket=++navRevision;showError('#jf-error',null);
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
   $('#jf-jump').max=String(data.total);await page();
  }catch(error){if(ticket===revision){client?.close();client=null;$('#jf-progress').hidden=true;text('#jf-progress-label','Inspection stopped.');showError('#jf-error',error);text('#jf-status','No complete inspection. The file was not exported.');}}
  finally{if(ticket===revision){busy=null;controls();}}
 }
 async function exportFile(errorsOnly=false){
  if(!client||!summary||busy)return;clearOutput();showError('#jf-error',null);const ticket=revision;busy='export';controls();
  const options={columns:$('#jf-csv-columns').value,delimiter:$('#jf-csv-delimiter').value==='tab'?'\t':$('#jf-csv-delimiter').value,newline:$('#jf-csv-ending').value==='crlf'?'\r\n':'\n',protect:$('#jf-csv-protect').checked};
  try{
   const value=await client.request('export',{format:errorsOnly?'errors':format.value,options},data=>progress(data,ticket));if(ticket!==revision)return;artifact=value;$('#jf-output').value=value.preview;$('#jf-download').disabled=false;
   $('#jf-progress').value=100;text('#jf-progress-label',`Export complete · ${value.bytes.toLocaleString()} UTF-8 bytes`);text('#jf-export-note',`${value.bytes.toLocaleString()} UTF-8 bytes. ${value.previewOnly?'Only the first 20,000 characters are displayed; Download saves the complete result.':'The complete output is displayed.'} ${value.note}`);
  }catch(error){if(ticket===revision){$('#jf-progress').hidden=true;text('#jf-progress-label','Export failed. No partial output was created.');showError('#jf-error',error);}}
  finally{if(ticket===revision){busy=null;controls();}}
 }
 for(const button of $$('[data-jsonl-workflow]')){button.disabled=false;button.onclick=()=>open(button.dataset.jsonlWorkflow==='file');}
 $('#jsonl-show-file').disabled=false;$('#jsonl-show-file').onclick=()=>{open();panel.scrollIntoView({block:'start'});};
 $('#jf-example').disabled=false;$('#jf-example').onclick=()=>load(new File([JSONL_FILE_CASE.input],'parsecove-jsonl-errors.jsonl',{type:'application/x-ndjson'}));
 field.disabled=false;field.onchange=()=>{const file=field.files[0];if(file)load(file);field.value='';};
 $('#jf-clear').disabled=false;$('#jf-clear').onclick=()=>reset('File released. Choose another file or return to editable text mode.');
 $('#jf-cancel').onclick=()=>{if(busy==='scan'){reset('Inspection cancelled. No partial result is available.');return;}if(busy==='export'){revision++;navRevision++;client.cancel();busy=null;clearOutput();$('#jf-progress').hidden=true;text('#jf-progress-label','Export cancelled.');text('#jf-export-note','Export cancelled. The complete file index remains available.');controls();}};
 $('#jf-filter').onchange=()=>page();$('#jf-page-size').onchange=()=>page();$('#jf-prev').onclick=()=>page(currentPage.page-1);$('#jf-next').onclick=()=>page(currentPage.page+1);
 $('#jf-go').onclick=()=>{const number=Number($('#jf-jump').value);if(!/^\d+$/.test($('#jf-jump').value)||!Number.isSafeInteger(number)||number<1||number>summary.total){showError('#jf-error',Error('Choose a record number from 1 to '+summary.total+'.'));return;}$('#jf-filter').value='all';page(Math.floor((number-1)/Number($('#jf-page-size').value)),number);};
 $('#jf-record-view').onchange=()=>showDetail(detail);$('#jf-export').onclick=()=>exportFile();$('#jf-errors-download').onclick=()=>exportFile(true);
 for(const id of ['format','csv-columns','csv-delimiter','csv-ending','csv-protect']){const element=$('#jf-'+id);element.disabled=false;element.onchange=()=>{if(busy==='export'){$('#jf-cancel').click();}clearOutput();controls();};}
 $('#jf-download').onclick=()=>{if(artifact){const extension=artifact.format==='array'?'json':artifact.format==='csv'?'csv':'jsonl';download(artifact.blob,artifact.format==='errors'?'parsecove-jsonl-diagnostics.jsonl':'parsecove-records.'+extension,artifact.blob.type);}};
 window.addEventListener('pagehide',()=>reset('File reader closed because the page was left. Reopen your file to continue.'));
 reset();const direct=['#jsonl-file-workflow','#jf-export-title'].includes(location.hash);open(direct);if(direct)requestAnimationFrame(()=>panel.scrollIntoView({block:'start'}));
 return {active,showText(){open(false);},showCsv(){open();format.value='csv';clearOutput();controls();$('#jf-export-title').scrollIntoView({block:'start'});}};
}
