import {inspectJsonl,recordText,filterRecords,createJsonlExport} from './jsonl-core.js';
import {decodeFile,LIMITS} from './data-common.js';
import {initJsonlFileUI} from './jsonl-file-ui.js';
import {bindWorkspace,revealWorkspace} from './workspace-navigation.js';

const SAMPLES={
 basic:{mode:'jsonl',text:'{"id":9007199254740993,"message":"hello\\nworld","tags":["a","b"]}\n{"id":"002","active":true}\nnull\n'},
 mixed:{mode:'jsonl',text:'{"event":"open"}\n[1,"x"]\n"hello\\nworld"\n9007199254740993\ntrue\nnull\n'},
 broken:{mode:'jsonl',text:'{"ok":true}\n{"id":}\n\n{"ok":false}\n'},
 precision:{mode:'jsonl',text:'{"big":9007199254740993,"huge":1e+500,"tiny":1e-500,"minus":-0,"letter":"\\u0041"}\n'},
 array:{mode:'array',text:'[\n  {"id":"001","message":"one\\ntwo"},\n  {"id":"002","active":true},\n  null\n]'},
 csv:{mode:'jsonl',format:'csv',columns:'flatten',ending:'lf',text:'{"id":"001","user":{"name":"Ada"},"amount":9007199254740993}\n{"id":"002","user":{"name":"Lin, Mei"},"active":true}\n'},
};

export function initJsonlTool({$,$$,text,showError,download}){
 let fileWorkflow=null;
 const input=$('#jsonl-input'),mode=$('#jsonl-input-mode'),fileField=$('#jsonl-file');
 let result=null,matches=[],pageIndex=0,selected=-1,revision=0,fileSource=null,analysisSource='',exported=null,exportRevision=0;
 const recordCopy=$('[data-copy="jsonl-record-copy"]'),allCopy=$('[data-copy="jsonl-output-copy"]');
 function clearExport(){exportRevision++;exported=null;$('#jsonl-output').value='';text('#jsonl-output-copy','');allCopy.disabled=true;$('#jsonl-download').disabled=true;showError('#jsonl-export-error',null);text('#jsonl-export-status','Inspect the current input, then create an export.');const format=$('#jsonl-output-format').value;text('#jsonl-download',format==='array'?'Download JSON':format==='csv'?'Download CSV':'Download JSONL');$('#jsonl-csv-options').hidden=format!=='csv';}
 function clearDetail(){selected=-1;$('#jsonl-record').value='';text('#jsonl-record-copy','');text('#jsonl-record-note','');text('#jsonl-selected-label','Select a record');recordCopy.disabled=true;$('#jsonl-locate').disabled=true;$('#jsonl-record-view').disabled=true;}
 function invalidate(){
  revision++;result=null;matches=[];pageIndex=0;analysisSource='';clearDetail();clearExport();showError('#jsonl-error',null);showError('#jsonl-search-error',null);
  $('#jsonl-rows').replaceChildren();for(const id of ['total','valid','errors'])text('#jsonl-'+id,'—');
  text('#jsonl-summary','Inspect the current input to see its records and errors.');$('#jsonl-diagnostics').hidden=true;
  $('#jsonl-search').value='';$('#jsonl-filter').value='all';$('#jsonl-no-matches').hidden=true;
  text('#jsonl-page-label','No pages');text('#jsonl-browse-caption','No current inspection.');
  for(const id of ['search','filter','page-size','prev','next','export'])$('#jsonl-'+id).disabled=true;
  $('#jsonl-inspect').disabled=false;
 }
 function detail(){
  const record=result?.records[selected];if(!record){clearDetail();return;}
  $('#jsonl-locate').disabled=false;$('#jsonl-record-view').disabled=!!record.error;
  let value;
  try{value=recordText(record,$('#jsonl-record-view').value);text('#jsonl-record-note',record.error?`Source line ${record.line}${record.error.column?', column '+record.error.column:''}: ${record.error.message}`:$('#jsonl-record-view').value==='source'?'Original source for this record, excluding its LF separator.':'Only layout is changed; numeric tokens and string escapes are preserved.');}
  catch(e){value=record.raw;text('#jsonl-record-note',`${e.message} Original source is shown instead.`);}
  $('#jsonl-record').value=value;text('#jsonl-record-copy',value);recordCopy.disabled=!value.length;
  text('#jsonl-selected-label',`Record ${record.number} · source line ${record.line} · ${record.error?'invalid':record.type}`);
 }
 function renderPage(){
  const size=Number($('#jsonl-page-size').value),pages=Math.ceil(matches.length/size);pageIndex=Math.max(0,Math.min(pageIndex,Math.max(0,pages-1)));
  const visible=matches.slice(pageIndex*size,(pageIndex+1)*size);if(!visible.includes(selected))selected=visible[0]??-1;
  $('#jsonl-rows').replaceChildren();
  for(const index of visible){
   const record=result.records[index],row=document.createElement('tr');if(record.error)row.className='jsonl-invalid-row';
   const first=document.createElement('td'),button=document.createElement('button');button.type='button';button.className='jsonl-row-button';button.textContent=String(record.number);button.dataset.jsonlRecord=String(index);button.setAttribute('aria-label',`View record ${record.number}, source line ${record.line}${record.error?', invalid':''}`);button.setAttribute('aria-pressed',String(index===selected));
   button.onclick=()=>{selected=index;$$('#jsonl-rows button').forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.jsonlRecord)===index)));detail();};first.append(button);row.append(first);
   const line=document.createElement('td');line.textContent=String(record.line);row.append(line);
   const type=document.createElement('td');type.textContent=record.error?'Error':record.type;if(record.error)type.className='jsonl-invalid-label';row.append(type);
   const preview=document.createElement('td'),code=document.createElement('code');let sample=record.raw.replace(/[\r\n\t]/g,' ');code.textContent=sample?sample.slice(0,140).replace(/[\uD800-\uDBFF]$/,'')+(sample.length>140?'…':''):'(blank line)';preview.append(code);row.append(preview);$('#jsonl-rows').append(row);
  }
  $('#jsonl-no-matches').hidden=!!matches.length;text('#jsonl-no-matches',result.total?'No matching records. Change the search or status filter.':'This dataset contains no records.');
  text('#jsonl-page-label',pages?`Page ${pageIndex+1} of ${pages}`:'No pages');
  text('#jsonl-browse-caption',matches.length?`${pageIndex*size+1}–${pageIndex*size+visible.length} of ${matches.length.toLocaleString()} matches · ${result.total.toLocaleString()} total records`:`0 matches · ${result.total.toLocaleString()} total records`);
  $('#jsonl-prev').disabled=pageIndex===0||!pages;$('#jsonl-next').disabled=!pages||pageIndex+1>=pages;detail();
 }
 function filter(){
  if(!result)return;showError('#jsonl-search-error',null);pageIndex=0;selected=-1;
  try{matches=filterRecords(result,{query:$('#jsonl-search').value,status:$('#jsonl-filter').value});}catch(e){matches=[];showError('#jsonl-search-error',e);}renderPage();
 }
 function inspect(raw){
  invalidate();
  try{
   result=inspectJsonl(raw,{mode:mode.value});analysisSource=raw;
   for(const id of ['total','valid','errors'])text('#jsonl-'+id,result[id].toLocaleString());
   text('#jsonl-summary',result.total?`${result.total.toLocaleString()} records inspected · ${result.valid.toLocaleString()} valid · ${result.errors.toLocaleString()} errors.`:'Empty dataset · 0 records. JSON array export is []; JSONL export is an empty file.');
   $('#jsonl-diagnostics').hidden=!result.errors;
   if(result.errors){const first=result.records.find(r=>r.error);text('#jsonl-diagnostics',`${result.errors.toLocaleString()} invalid record${result.errors===1?'':'s'}. First error: source line ${first.line}. Select a row or show Errors only. Whole-dataset export is blocked.`);}
   for(const id of ['search','filter','page-size'])$('#jsonl-'+id).disabled=false;
   $('#jsonl-export').disabled=!!result.errors;
   text('#jsonl-export-status',result.errors?'Correct every invalid record before creating an export.':`Ready to export all ${result.total.toLocaleString()} records. Search and filters do not reduce the output.`);
   matches=filterRecords(result);selected=result.records.findIndex(r=>r.error);if(selected<0)selected=matches[0]??-1;
   pageIndex=selected<0?0:Math.floor(selected/Number($('#jsonl-page-size').value));renderPage();
  }catch(e){showError('#jsonl-error',e);text('#jsonl-summary','No current inspection. Correct the input or choose a smaller file.');}
 }
 function inputChanged(){fileSource=null;text('#jsonl-file-note','');fileField.value='';invalidate();}
 async function exportAll(){
  clearExport();if(!result)return;
  const ticket=exportRevision,dataset=result,format=$('#jsonl-output-format').value;
  const options={columns:$('#jsonl-csv-columns').value,delimiter:$('#jsonl-csv-delimiter').value==='tab'?'\t':$('#jsonl-csv-delimiter').value,newline:$('#jsonl-csv-ending').value==='crlf'?'\r\n':'\n',protect:$('#jsonl-csv-protect').checked};
  try{
   let value,note='';
   if(format==='csv'){const {createJsonlCsvExport}=await import('./jsonl-csv-core.js');if(ticket!==exportRevision||dataset!==result)return;const csv=createJsonlCsvExport(dataset,options);value=csv.output;note=csv.note;}
   else value=createJsonlExport(dataset,format);
   if(ticket!==exportRevision||dataset!==result)return;
   exported=value;$('#jsonl-output').value=exported;text('#jsonl-output-copy',exported);allCopy.disabled=!exported.length;$('#jsonl-download').disabled=false;text('#jsonl-export-status',`All ${dataset.total.toLocaleString()} records · ${new TextEncoder().encode(exported).length.toLocaleString()} UTF-8 bytes. ${note|| (format==='array'?'JSON array.':'LF-terminated JSONL.')} Filters do not change this output.`);
  }catch(e){if(ticket!==exportRevision||dataset!==result)return;showError('#jsonl-export-error',e);text('#jsonl-export-status','No export created. Review the error; the inspection remains available.');}
 }
 $$('.jsonl-workbench input,.jsonl-workbench select,.jsonl-workbench button,.jsonl-workbench textarea:not([readonly])').forEach(el=>el.disabled=false);
 input.oninput=inputChanged;
 mode.onchange=()=>{invalidate();text('#jsonl-file-note','');$('#jsonl-output-format').value=mode.value==='array'?'jsonl':'array';clearExport();};
 $('#jsonl-inspect').onclick=()=>inspect(fileSource??input.value);
 $('#jsonl-clear').onclick=()=>{inputChanged();input.value='';input.focus();};
 $('#jsonl-search').oninput=filter;$('#jsonl-filter').onchange=filter;$('#jsonl-page-size').onchange=filter;
 $('#jsonl-prev').onclick=()=>{pageIndex--;selected=-1;renderPage();};$('#jsonl-next').onclick=()=>{pageIndex++;selected=-1;renderPage();};
 $('#jsonl-record-view').onchange=detail;
 $('#jsonl-locate').onclick=()=>{const record=result?.records[selected];if(!record)return;const start=analysisSource.slice(0,record.offset).replace(/\r\n?/g,'\n').length,end=analysisSource.slice(0,record.offset+record.raw.length).replace(/\r\n?/g,'\n').length;input.focus();input.setSelectionRange(start,end);input.scrollTop=input.scrollHeight*start/Math.max(1,input.value.length);};
 $('#jsonl-output-format').onchange=clearExport;$('#jsonl-export').onclick=exportAll;
 $('#jsonl-show-csv').disabled=false;$('#jsonl-show-csv').onclick=()=>{if(fileWorkflow?.active()){fileWorkflow.showCsv();return;}$('#jsonl-output-format').value='csv';inspect(fileSource??input.value);if(result)$('#jsonl-csv-options').scrollIntoView({block:'start'});else input.focus();};
 for(const id of ['columns','delimiter','ending','protect'])$('#jsonl-csv-'+id).onchange=clearExport;
 $('#jsonl-download').onclick=()=>{if(exported!==null){const format=$('#jsonl-output-format').value;download(exported,format==='array'?'parsecove-records.json':format==='csv'?'parsecove-records.csv':'parsecove-records.jsonl',format==='array'?'application/json;charset=utf-8':format==='csv'?'text/csv;charset=utf-8':'text/plain;charset=utf-8');}};
 $$('[data-jsonl-example]').forEach(b=>b.onclick=()=>{const sample=SAMPLES[b.dataset.jsonlExample];fileSource=null;fileField.value='';text('#jsonl-file-note','');mode.value=sample.mode;$('#jsonl-output-format').value=sample.format||(sample.mode==='array'?'jsonl':'array');if(sample.format==='csv'){$('#jsonl-csv-columns').value=sample.columns;$('#jsonl-csv-ending').value=sample.ending;$('#jsonl-csv-delimiter').value=',';$('#jsonl-csv-protect').checked=true;}input.value=sample.text;inspect(sample.text);});
 fileField.onchange=async()=>{
  const file=fileField.files[0];if(!file)return;fileSource=null;input.value='';invalidate();const ticket=revision;$('#jsonl-inspect').disabled=true;text('#jsonl-file-note','Reading file locally…');
  try{if(file.size>LIMITS.file)throw Error('File exceeds 2 MB (2,000,000 bytes).');const bytes=await file.arrayBuffer();if(ticket!==revision)return;const raw=decodeFile(bytes);fileSource=raw;input.value=raw;text('#jsonl-file-note',`${file.name} · ${file.size.toLocaleString()} bytes · read locally`);inspect(raw);}
  catch(e){if(ticket===revision){showError('#jsonl-error',e);text('#jsonl-file-note','');text('#jsonl-summary','No current inspection. Check the local UTF-8 file.');}}
  finally{if(ticket===revision)$('#jsonl-inspect').disabled=false;if(fileField.files[0]===file)fileField.value='';}
 };
 inspect(input.value);
 fileWorkflow=initJsonlFileUI({$,$$,text,showError,download});
 bindWorkspace({$$,jumps:{input:()=>$(fileWorkflow.active()?'#jf-file':'#jsonl-input'),browse:()=>{const file=fileWorkflow.active(),control=$(file?'#jf-filter':'#jsonl-search');return control.disabled?$(file?'#jf-status':'#jsonl-summary'):control;},export:()=>$(fileWorkflow.active()?'#jf-format':'#jsonl-output-format')},examples:{
  'jsonl-csv':()=>{fileWorkflow.showText();$('[data-jsonl-example="csv"]').click();revealWorkspace($('#jsonl-output-format'));},
  indexed:()=>{$('#jf-example').click();revealWorkspace($('#jf-status'));},
  'indexed-search':()=>{$('#jf-search-example').click();revealWorkspace($('#jf-search-status'));}
 }});
}
