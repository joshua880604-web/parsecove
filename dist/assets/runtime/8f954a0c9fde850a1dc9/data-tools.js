import {decodeFile,LIMITS} from './data-common.js';
import {CASES} from './comparison-mapping-cases.js';
import {CSV_COLUMN_CASE} from './csv-column-case.js';
import {createCsvColumnControls} from './csv-columns-ui.js';
import {parseCsvSelection} from './json-csv-selection.js';
import {JSON_CSV_CASE} from './json-csv-case.js';
import {parseExpansionFields} from './json-csv-expand-config.js';
import {JSON_CSV_EXPAND_CASE} from './json-csv-expand-case.js';
import {initCsvWorkspace} from './csv-workspace-ui.js';
export async function initDataTool(page,{$,$$,text,showError,modes,download}){
 const yaml=page==='yaml-to-json';
 const core=yaml?await import('./yaml-core.js'):await import('./csv-core.js');
 let mode='forward',result=null,revision=0;
 const input=$('#data-input'),output=$('#data-output');
 let source=input.value;
 const copyButton=$('[data-copy="data-copy"]');
 const columns=yaml?null:createCsvColumnControls({$,inspect:core.inspectCsvColumns,getSource:()=>source,getOptions:()=>({delimiter:delimiter(),headers:$('#data-headers').checked,skipEmpty:$('#data-skip').checked}),invalidate:()=>changed()});
 function reset(){result=null;output.value='';text('#data-copy','');text('#data-status','Convert to see a new result.');showError('#data-error',null);$('#data-download').disabled=true;copyButton.disabled=true;if(!yaml){$('#json-csv-expansion-result').hidden=true;text('#json-csv-expansion-result','');showError('#json-csv-rule-error',null);text('#json-csv-rule-status','Convert to validate the current JSON column rules against every source record.');$('#data-mapping-preview').hidden=true;$('#data-mapping-rows').replaceChildren();}}
 function changed(){revision++;reset();if($('#data-file-note').textContent==='Reading file locally…')text('#data-file-note','File read cancelled by a newer change.');}
 function delimiter(){const v=$('#data-delimiter')?.value;return v==='tab'?'\t':v;}
 function expansionRules(){return parseExpansionFields({path:$('#json-csv-array-path').value,empty:$('#json-csv-empty-array').value,absent:$('#json-csv-absent-array').value,parentPaths:$('#json-csv-parent-paths').value,parentHeaders:$('#json-csv-parent-headers').value,itemPaths:$('#json-csv-item-paths').value,itemHeaders:$('#json-csv-item-headers').value});}
 function run(){
  reset();
  try{
   const opts={indent:Number($('#data-indent').value)};
   if(!yaml)Object.assign(opts,{format:$('#data-csv-format').value,delimiter:delimiter(),headers:$('#data-headers').checked,headerMode:$('#data-headers').checked?$('#data-header-mode').value:'flat',infer:$('#data-infer').checked,skipEmpty:$('#data-skip').checked,nested:$('#data-nested').checked,protect:$('#data-protect').checked,newline:$('#data-newline').value==='lf'?'\n':'\r\n',columnConfig:columns.getConfig(),emptyPolicy:$('#csv-empty-policy').value,objectMode:$('#json-csv-mode').value,selection:mode==='reverse'&&$('#json-csv-mode').value==='selected'?parseCsvSelection($('#json-csv-paths').value,$('#json-csv-headers').value):null,expansion:mode==='reverse'&&$('#json-csv-mode').value==='expand'?expansionRules():null});
   result=yaml?(mode==='forward'?core.yamlToJson(source,opts):core.jsonToYaml(source,opts)):(mode==='forward'?core.csvToJson(source,opts):core.jsonToCsv(source,opts));
   output.value=result.output;text('#data-copy',result.output);text('#data-status',result.note);copyButton.disabled=!result.output.length;$('#data-download').disabled=false;
   if(!yaml&&mode==='reverse'){text('#json-csv-rule-status',`Current export: ${$('#json-csv-mode').selectedOptions[0].textContent}. All source records validated; ${result.expansion?'one explicitly selected array expanded.':'no record filters or row expansion applied.'}`);if(result.expansion){const e=result.expansion;$('#json-csv-expansion-result').hidden=false;text('#json-csv-expansion-result',`${e.sourceRecords} parents → ${e.outputRows} CSV rows: ${e.actualItems} actual items, ${e.keptBlankRows} blank item rows kept, ${e.skippedParents} parents skipped. ${e.emptyArrays} empty / ${e.missingArrays} missing / ${e.nullArrays} null arrays.${e.unverifiedItemPaths.length?' No actual items were available to verify the selected item paths.':''}`);}}
   if(!yaml&&result.mapping){$('#data-mapping-preview').hidden=false;for(const mapping of result.mapping){const row=document.createElement('tr');for(const value of [mapping.column,mapping.header,mapping.path]){const cell=document.createElement('td');cell.textContent=String(value);row.append(cell);}$('#data-mapping-rows').append(row);}}
  }catch(e){showError('#data-error',e);}
 }
 function labels(){
  const jsonl=!yaml&&mode==='forward'&&$('#data-csv-format').value==='jsonl';
  const target=mode==='forward'?(jsonl?'JSONL':'JSON'):yaml?'YAML':'CSV';
  text('#data-input-label',`${mode==='reverse'?'JSON':yaml?'YAML':'CSV'} input`);text('#data-output-label',`${target} RESULT`);text('#data-convert',`Convert to ${target}`);text('#data-download',`Download ${target}`);
  text('#data-indent-label',yaml&&mode==='reverse'?'YAML indentation':'JSON indentation');
  const compact=$('#data-indent option[value="0"]');compact.disabled=yaml&&mode==='reverse';if(compact.disabled&&$('#data-indent').value==='0')$('#data-indent').value='2';
  if(!yaml){$('#data-header-mode').disabled=mode!=='forward'||!$('#data-headers').checked;$('#data-delimiter option[value="auto"]').textContent=mode==='forward'?'Auto (CSV input)':'Comma (default)';$('#data-indent').parentElement.hidden=mode==='reverse'||jsonl;text('#data-headers-label',mode==='forward'?'First row contains headers':'Include object headers');$$('.data-forward').forEach(el=>el.hidden=mode!=='forward');$$('.data-reverse').forEach(el=>el.hidden=mode!=='reverse');$('#json-csv-selection').hidden=$('#json-csv-mode').value!=='selected';$('#json-csv-expansion').hidden=$('#json-csv-mode').value!=='expand';$('#data-nested-option').hidden=mode!=='reverse'||$('#json-csv-mode').value!=='top';}
 }
 function resetJsonColumns(){if(!yaml){$('#json-csv-array-path').value='/items';$('#json-csv-empty-array').value='keep';$('#json-csv-absent-array').value='error';$('#json-csv-parent-paths').value='/id';$('#json-csv-parent-headers').value='';$('#json-csv-item-paths').value='/sku\n/qty';$('#json-csv-item-headers').value='';$('#json-csv-mode').value='top';$('#json-csv-paths').value='';$('#json-csv-headers').value='';showError('#json-csv-rule-error',null);text('#json-csv-rule-status','Top-level object keys use first occurrence in the source. Equal-width array rows have no generated header.');}}
 modes('#data-modes',next=>{const previous=result?.format==='jsonl'?JSON.stringify(result.data):result?.output;mode=next;columns?.clear();resetJsonColumns();changed();if(previous!==undefined){source=previous;input.value=previous;}labels();});
 function selectMode(next){if(mode!==next)$(`#data-modes [data-mode="${next}"]`).click();}
 input.addEventListener('input',()=>{source=input.value;changed();text('#data-file-note','');});
 $$('.data-options select,.data-options input').forEach(el=>el.addEventListener('change',()=>{changed();labels();}));
 $('#data-convert').onclick=()=>{changed();run();};
 $('#data-clear').onclick=()=>{columns?.clear();changed();source='';input.value='';$('#data-file').value='';text('#data-file-note','');input.focus();};
 $('#data-download').onclick=()=>{if(!result)return;const ext=mode==='forward'?(result.format==='jsonl'?'jsonl':'json'):yaml?'yaml':'csv';download(result.output,`parsecove-result.${ext}`,ext==='json'?'application/json;charset=utf-8':ext==='jsonl'?'application/x-ndjson;charset=utf-8':ext==='csv'?'text/csv;charset=utf-8':'text/yaml;charset=utf-8');};
 const examples=yaml?{
  basic:['forward','app: ParseCove\nready: true\nports:\n  - 3000\n  - 8080\nowner:\n  name: Ada\n  id: "001"'],
  types:['forward','enabled: true\nanswer: yes\nid: "001"\ndate: 2026-11-27\nmissing: null'],
  aliases:['forward','primary: &colors\n  - blue\n  - green\nsecondary: *colors'],
  json:['reverse','{"app":"ParseCove","ready":true,"owner":{"name":"Ada","id":"001"}}'],
 }:{
  basic:['forward','id,name,active\n001,Ada,true\n002,"Lin, Mei",false'],
  quoted:['forward','name,note\n"Lin, Mei","A \"\"quoted\"\" word"\nAda,"Line one\nLine two"'],
  tab:['forward','id\tname\tactive\n001\tAda\ttrue\n002\tLin\tfalse'],
  json:['reverse','[{"id":"001","name":"Ada","active":true},{"id":"002","name":"Lin, Mei","active":false}]'],
 };
 $$('[data-data-example]').forEach(button=>button.onclick=()=>{const [next,value]=examples[button.dataset.dataExample];selectMode(next);columns?.clear();resetJsonColumns();changed();source=value;input.value=value;text('#data-file-note','');if(!yaml){$('#csv-empty-policy').value='string';$('#data-header-mode').value='flat';$('#data-delimiter').value=button.dataset.dataExample==='tab'?'tab':'auto';}labels();run();});
 if(!yaml){
  function columnExample(value){selectMode('forward');columns.clear();changed();source=value;input.value=source;$('#data-headers').checked=true;$('#data-infer').checked=false;$('#data-skip').checked=false;$('#csv-empty-policy').value='string';$('#data-header-mode').value='slash';$('#data-delimiter').value=',';$('#data-csv-format').value='json';$('#data-indent').value='2';text('#data-file-note','');labels();}
  $('#csv-mapping-example').onclick=()=>{columnExample(CASES.csv.input);run();};
  $('#csv-column-example').onclick=()=>{columnExample(CSV_COLUMN_CASE.input);columns.load(CSV_COLUMN_CASE.columns.map(column=>({...column})));run();};
  $('#csv-column-example').disabled=false;
  for(const id of ['json-csv-mode','json-csv-paths','json-csv-headers'])$('#'+id).addEventListener(id==='json-csv-mode'?'change':'input',()=>{changed();showError('#json-csv-rule-error',null);text('#json-csv-rule-status','Rules changed. Convert again to validate every source record and generate the current CSV.');labels();});
  for(const kind of ['top','flat'])$('#json-csv-discover-'+kind).onclick=()=>{
   changed();showError('#json-csv-rule-error',null);
   try{const discovered=core.inspectJsonCsv(source,{objectMode:kind==='top'?'top':'flatten'});if(!discovered.columns.length)throw Error('No source columns to discover. Enter object records first.');
    const paths=discovered.columns.map(item=>JSON.stringify(item.path)).join('\n'),headers=discovered.columns.map(item=>JSON.stringify(item.header.trim()?item.header:item.path)).join('\n');parseCsvSelection(paths,headers);
    $('#json-csv-paths').value=paths;$('#json-csv-headers').value=headers;$('#json-csv-mode').value='selected';labels();text('#json-csv-rule-status',`${discovered.columns.length} columns discovered across ${discovered.rows} records. Review or edit the lists, then Convert to CSV.`);
   }catch(e){showError('#json-csv-rule-error',e);}
  };
  $('#json-csv-example').onclick=()=>{selectMode('reverse');columns.clear();changed();source=JSON_CSV_CASE.input;input.value=source;$('#data-headers').checked=true;$('#json-csv-mode').value='selected';$('#json-csv-paths').value=JSON_CSV_CASE.pointers;$('#json-csv-headers').value=JSON_CSV_CASE.headers;$('#data-delimiter').value=',';$('#data-newline').value='lf';$('#data-protect').checked=true;text('#data-file-note','');showError('#json-csv-rule-error',null);labels();run();};
  for(const id of ['json-csv-array-path','json-csv-empty-array','json-csv-absent-array','json-csv-parent-paths','json-csv-parent-headers','json-csv-item-paths','json-csv-item-headers'])$('#'+id).addEventListener(id.endsWith('-array')?'change':'input',()=>{changed();labels();});
  $('#json-csv-expand-example').onclick=()=>{selectMode('reverse');columns.clear();changed();source=JSON_CSV_EXPAND_CASE.input;input.value=source;$('#data-headers').checked=true;$('#json-csv-mode').value='expand';for(const [id,key] of [['json-csv-array-path','path'],['json-csv-empty-array','empty'],['json-csv-absent-array','absent'],['json-csv-parent-paths','parentPaths'],['json-csv-parent-headers','parentHeaders'],['json-csv-item-paths','itemPaths'],['json-csv-item-headers','itemHeaders']])$('#'+id).value=JSON_CSV_EXPAND_CASE[key];$('#data-delimiter').value=',';$('#data-newline').value='lf';$('#data-protect').checked=true;text('#data-file-note','');labels();run();};
  $('#json-csv-options').disabled=false;$('#json-csv-example').disabled=false;$('#json-csv-expand-example').disabled=false;
 }
 $('#data-file').onchange=async()=>{
  const file=$('#data-file').files[0];if(!file)return;changed();const ticket=revision;text('#data-file-note','Reading file locally…');
  try{
   if(file.size>LIMITS.file)throw Error('File exceeds 2 MB (2,000,000 bytes).');
   const value=decodeFile(await file.arrayBuffer());if(ticket!==revision)return;
   const extension=file.name.split('.').at(-1).toLowerCase();
   selectMode(extension==='json'?'reverse':(yaml?['yaml','yml']:['csv','tsv']).includes(extension)?'forward':mode);
   if(!yaml&&['csv','tsv'].includes(extension))$('#data-delimiter').value=extension==='tsv'?'tab':'auto';
   source=value;input.value=value;revision++;text('#data-file-note',`${file.name} · ${file.size.toLocaleString()} bytes · read locally`);run();
  }catch(e){if(ticket===revision){text('#data-file-note','');showError('#data-error',e);}}
  finally{if($('#data-file').files[0]===file)$('#data-file').value='';}
 };
 if(!yaml){$('#csv-mapping-example').disabled=false;initCsvWorkspace({$,$$,getMode:()=>mode,convert:()=>$('#data-convert').click(),hasResult:()=>result!==null});}labels();run();
}
