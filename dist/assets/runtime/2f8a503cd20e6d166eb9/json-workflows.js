import {createJsonSchemaUI} from './json-schema-ui.js';
import {createResultSchemaUI} from './json-result-schema-ui.js';
import {initCompareTasks} from './json-compare-tasks.js';
import {transformJson,compareJson} from './json-document.js';
import {decodeFile,LIMITS,outputText} from './data-common.js';
import {DECISION_DATA} from './decision-guide-data.js';
import {CASES} from './comparison-mapping-cases.js';
import {createJsonExplorer} from './json-explorer-ui.js';
import {createJsonPathUI} from './jsonpath-ui.js';
import {createJsonRepairUI} from './json-repair-ui.js';
import {createJsonPatchUI} from './json-patch-ui.js';
import {createJsonMergePatchUI} from './json-merge-patch-ui.js';
import {JSON_EXPLORER_CASE} from './json-explorer-case.js';
import {bindWorkspace,revealWorkspace} from './workspace-navigation.js';

const MINIFY_SAMPLE='{\n  "id": 9007199254740993,\n  "message": "keep  two spaces",\n  "values": [1e+30, true, null]\n}';
const COMPARE_SAMPLES={
 basic:['{\n  "id": "001",\n  "active": true,\n  "tags": ["red", "blue"],\n  "note": null\n}','{\n  "tags": ["blue", "red"],\n  "id": "001",\n  "active": false,\n  "note": null,\n  "region": "EU"\n}'],
 equal:['{"first":1,"second":{"ready":true,"name":"Ada"}}','{\n  "second": {"name":"\\u0041da","ready":true},\n  "first": 1.0\n}'],
 precision:['{"id":9007199254740992,"huge":1e500,"tiny":1e-500,"decimal":1}','{"id":9007199254740993,"huge":10e499,"tiny":10e-501,"decimal":1.0000000000000001}'],
 paths:['{"a/b":{"~key":1},"":true,"note":null,"type":1}','{"a/b":{"~key":2},"":false,"type":"1"}'],
};

export function initJsonWorkflow(page,{$,$$,text,showError,modes,download}){
 if(page==='json-minify')initMinify();else initCompare();
 function initMinify(){
  let mode='minify',result=null,revision=0;
  const input=$('#json-input'),output=$('#json-output'),copy=$('[data-copy="json-output"]');
  const pathQuery=createJsonPathUI({$,$$,text,showError,download,input,onDocument(document,raw){explorer.setDocument(document,raw);},onInspect(match){explorer.reveal(match.pointer);},onExample(value){changed();input.value=value;text('#json-file-note','');run();}});
  const repair=createJsonRepairUI({$,text,showError,download,input,onExample(value){changed();input.value=value;text('#json-file-note','');},onAdopt(value){adopt(value);},onCheckSchema(value){adopt(value);revealWorkspace($('#jschema-input'));schemaValidator.check();}});
  const schemaValidator=createJsonSchemaUI({$,text,showError,download,input,onExample(value){changed();input.value=value;text('#json-file-note','');run();}});
  const explorer=createJsonExplorer($('[data-json-explorer="jm"]'),{input,onQuery(expression){if(!pathQuery.stage(expression))return false;revealWorkspace($('#jp-query'));return true;},onLocate(range){$('#json-selection-note').hidden=false;text('#json-selection-note',`Selected original value at line ${range.line}, column ${range.column} (UTF-16 positions).`);}});
  function adopt(value){changed();input.value=value;text('#json-file-note','');run();}
  function reset(){schemaValidator.invalidate();explorer.clear();pathQuery.clear();repair.invalidate();$('#json-selection-note').hidden=true;result=null;output.value='';copy.disabled=true;$('#json-download').disabled=true;showError('#json-error',null);text('#json-status','Run the selected action to see a new result.');for(const id of ['#json-input-bytes','#json-output-bytes','#json-savings'])text(id,'—');}
  function changed(){revision++;$('#json-run').disabled=false;pathQuery.setBusy(false);repair.setBusy(false);schemaValidator.setBusy(false);reset();}
  function labels(){text('#json-run',mode==='minify'?'Minify JSON':mode==='format'?'Format JSON':'Validate JSON');text('#json-output-label',mode==='minify'?'MINIFIED JSON':mode==='format'?'FORMATTED JSON':'VALIDATED DOCUMENT');$('#json-indent-wrap').hidden=mode!=='format';}
  function run(){
   reset();
   try{
    const {document,...transformed}=transformJson(input.value,{mode,indent:Number($('#json-indent').value),includeDocument:true});
    result=transformed;explorer.setDocument(document,input.value);output.value=result.output;copy.disabled=false;$('#json-download').disabled=false;
    text('#json-status',mode==='validate'?'Valid JSON. The original layout is retained; an initial BOM is removed.':`${mode==='minify'?'Minified':'Formatted'} valid JSON. Number tokens, string escapes and field order are preserved.`);
    text('#json-input-bytes',`${result.inputBytes.toLocaleString()} B`);text('#json-output-bytes',`${result.outputBytes.toLocaleString()} B`);
    text('#json-savings',result.savedBytes===0?'Unchanged':`${Math.abs(result.savedPercent).toFixed(1)}% ${result.savedBytes>0?'smaller':'larger'}`);
   }catch(e){showError('#json-error',e);text('#json-status','No valid result. Correct the input and try again.');}
  }
  input.addEventListener('input',()=>{changed();text('#json-file-note','');});
  modes('#json-modes',next=>{mode=next;changed();labels();});
  $('#json-indent').onchange=changed;
  $('#json-run').onclick=()=>{changed();run();};
  $('#json-clear').onclick=()=>{changed();input.value='';$('#json-file').value='';text('#json-file-note','');input.focus();};
  $('#json-download').onclick=()=>{if(result)download(result.output,`parsecove-${mode}.json`,'application/json;charset=utf-8');};
  const examples={basic:MINIFY_SAMPLE,strings:'{ "message": "keep  two spaces", "line": "one\\ntwo", "slash": "a\\/b", "letter": "\\u0041" }',invalid:'{"a":1,"\\u0061":2}'};
  $$('[data-json-example]').forEach(button=>button.onclick=()=>{changed();input.value=examples[button.dataset.jsonExample];text('#json-file-note','');run();});
  $('#json-explorer-example').onclick=()=>{changed();input.value=JSON_EXPLORER_CASE.input;text('#json-file-note','');run();};
  $('#json-explorer-example').disabled=false;
  $('#json-file').onchange=async()=>{
   const file=$('#json-file').files[0];if(!file)return;changed();const ticket=revision;$('#json-run').disabled=true;pathQuery.setBusy(true);repair.setBusy(true);schemaValidator.setBusy(true);text('#json-file-note','Reading file locally…');
   try{
    if(file.size>LIMITS.file)throw Error('File exceeds 2 MB (2,000,000 bytes).');
    const value=decodeFile(await file.arrayBuffer());if(ticket!==revision)return;
    input.value=value;text('#json-file-note',`${file.name} · ${file.size.toLocaleString()} bytes · read locally`);run();
   }catch(e){if(ticket===revision){text('#json-file-note','');showError('#json-error',e);text('#json-status','No result. Check the local file.');}}
   finally{if(ticket===revision){$('#json-run').disabled=false;pathQuery.setBusy(false);repair.setBusy(false);schemaValidator.setBusy(false);}if($('#json-file').files[0]===file)$('#json-file').value='';}
  };
  bindWorkspace({$$,jumps:{input:()=>input,result:()=>$('#json-output-label'),tree:()=>$('[data-json-explorer="jm"] summary'),jsonpath:()=>$('#jp-query')},examples:{tree:()=>{
   $('#json-explorer-example').click();
   if(result){explorer.reveal(JSON_EXPLORER_CASE.pointer);revealWorkspace($('#jm-pointer'));}
   else revealWorkspace($('#json-error'));
  }}});
  function queryFragment(){if(location.hash==='#jsonpath')revealWorkspace($('#jp-query'));}
  window.addEventListener('hashchange',queryFragment);
  labels();run();queryFragment();
 }
 function initCompare(){
  let result=null;const tickets={left:0,right:0},pending={left:false,right:false};
  const copy=$('[data-copy="compare-report"]');
  const resultSchema=createResultSchemaUI({$,text,showError,download});
  const explorers=Object.fromEntries(['left','right'].map(side=>[side,createJsonExplorer($(`[data-json-explorer="jc-${side}"]`),{input:$(`#compare-${side}`),onLocate(range){$(`#compare-${side}-selection-note`).hidden=false;text(`#compare-${side}-selection-note`,`Selected original ${side} value at line ${range.line}, column ${range.column} (UTF-16 positions).`);}})]));
  const patch=createJsonPatchUI({$,text,showError,download,readRules:selectedRules,onSchema(value){resultSchema.stage(value,'patch');},onInvalidate(){resultSchema.invalidate('patch');},onStrict(){cancelAll();setRules();run();},onExample(left,right){cancelAll();setRules();$('#compare-left').value=left;$('#compare-right').value=right;for(const side of ['left','right'])text('#compare-'+side+'-file-note','');run();}});
  const mergePatch=createJsonMergePatchUI({$,text,showError,download,readRules:selectedRules,onSchema(value){resultSchema.stage(value,'merge');},onInvalidate(){resultSchema.invalidate('merge');},onStrict(){cancelAll();setRules();run();},onExample(left,right){cancelAll();setRules();$('#compare-left').value=left;$('#compare-right').value=right;for(const side of ['left','right'])text('#compare-'+side+'-file-note','');run();}});
  function reset(){patch.invalidate();mergePatch.invalidate();for(const side of ['left','right']){explorers[side].clear();$(`#compare-${side}-selection-note`).hidden=true;}result=null;$('#compare-rule-status').classList.remove('has-unmatched');text('#compare-report','');text('#compare-rule-status','Compare to record the current rules and any unmatched ignored paths.');$('#compare-rows').replaceChildren();$('#compare-table-wrap').hidden=true;$('#compare-scroll-hint').hidden=true;$('#compare-limit').hidden=true;copy.disabled=true;$('#compare-download').disabled=true;showError('#compare-error',null);text('#compare-summary','Compare the current documents to see their differences.');}
  function ruleLabels(){$('#compare-key-options').hidden=$('#compare-array-mode').value!=='keyed';}
  function setRules(options={}){$('#compare-array-mode').value=options.arrayMode||'ordered';$('#compare-array-path').value=options.arrayPath??'/items';$('#compare-array-key').value=options.arrayKey||'/id';$('#compare-ignore-paths').value=(options.ignorePaths||[]).join('\n');ruleLabels();}
  function selectedRules(){return {arrayMode:$('#compare-array-mode').value,arrayPath:$('#compare-array-path').value,arrayKey:$('#compare-array-key').value,ignorePaths:$('#compare-ignore-paths').value.split(/\r\n|\r|\n/).filter(path=>path.trim()!=='')};}
  function syncRun(){const disabled=pending.left||pending.right;patch.setBusy(disabled);mergePatch.setBusy(disabled);$('#compare-run').disabled=disabled;$('[data-workspace-action="compare"]').disabled=disabled;}
  function changed(side){tickets[side]++;pending[side]=false;reset();syncRun();}
  function cancelAll(){changed('left');changed('right');}
  function run(){
   if(pending.left||pending.right)return;reset();
   try{
    const {documents,...compared}=compareJson($('#compare-left').value,$('#compare-right').value,{...selectedRules(),includeDocuments:true});
    const report=outputText(JSON.stringify(compared,null,2));
    for(const side of ['left','right'])explorers[side].setDocument(documents[side],$(`#compare-${side}`).value);
    result=report;text('#compare-report',report);copy.disabled=false;$('#compare-download').disabled=false;
    const custom=compared.rules.arrayMode!=='ordered'||compared.rules.ignoredPaths.length>0;
    text('#compare-summary',compared.equal?(custom?'Equal under the selected comparison rules. Check the recorded rules; source text may differ.':compared.textIdentical?'Same JSON values and identical source text.':'Same JSON values. Source layout, object key order, string escapes or number spelling differ.'):`${compared.differences.length} ${compared.limited?'listed ':''}${compared.differences.length===1?'difference':'differences'} found.${compared.limited?' More differences exist.':''}`);
    const unmatched=compared.rules.ignoreMatches.filter(path=>!path.left&&!path.right).length;
    $('#compare-rule-status').classList.toggle('has-unmatched',unmatched>0);
    text('#compare-rule-status',`Array mode: ${compared.rules.arrayMode}${compared.rules.arrayMode==='keyed'?` · array ${compared.rules.arrayPath||'(root)'} · item key ${compared.rules.arrayKey}`:''}. ${compared.rules.ignoredPaths.length} ignored paths; ${unmatched} not found in either document. Exact rules and left/right presence are included in the report.`);
    $('#compare-limit').hidden=!compared.limited;
    for(const difference of compared.differences){
     const row=document.createElement('tr');
     const path=document.createElement('th');path.scope='row';const pointer=document.createElement('code');pointer.textContent=difference.path===''?'(root)':difference.path;path.append(pointer);row.append(path);
     if(difference.beforePath!==null&&difference.afterPath!==null&&difference.beforePath!==difference.afterPath){const directions=document.createElement('small');directions.className='compare-source-paths';directions.textContent=`Left: ${difference.beforePath||'(root)'} · Right: ${difference.afterPath||'(root)'}`;path.append(directions);}
     const change=document.createElement('td');const label=document.createElement('span');label.className=`diff-kind ${difference.change}`;label.textContent=difference.change;change.append(label);row.append(change);
     for(const [side,value,sourcePath] of [['left',difference.before,difference.beforePath],['right',difference.after,difference.afterPath]]){
      const cell=document.createElement('td'),type=document.createElement('span');type.className='diff-value-type';type.textContent=value?`${value.type}${value.truncated?' · preview':''}`:'missing';cell.append(type);
      const content=document.createElement('pre');content.textContent=value?value.json:'—';cell.append(content);
      if(sourcePath!==null){const locate=document.createElement('button');locate.type='button';locate.className='button small compare-locate';locate.dataset.locateSide=side;locate.dataset.locatePath=sourcePath;locate.textContent=`Locate ${side} source`;locate.onclick=()=>explorers[side].reveal(sourcePath,{locate:true});cell.append(locate);}
      row.append(cell);
     }
     $('#compare-rows').append(row);
    }
    $('#compare-table-wrap').hidden=!compared.differences.length;$('#compare-scroll-hint').hidden=!compared.differences.length;
   }catch(e){showError('#compare-error',e);text('#compare-summary','No comparison report. Correct the input and compare again.');}
  }
  for(const side of ['left','right']){
   $(`#compare-${side}`).addEventListener('input',()=>{changed(side);text(`#compare-${side}-file-note`,'');});
   const field=$(`#compare-${side}-file`);
   field.onchange=async()=>{
    const file=field.files[0];if(!file)return;changed(side);const ticket=tickets[side];pending[side]=true;syncRun();text(`#compare-${side}-file-note`,'Reading file locally…');
    try{
     if(file.size>LIMITS.file)throw Error('File exceeds 2 MB (2,000,000 bytes).');
     const value=decodeFile(await file.arrayBuffer());if(ticket!==tickets[side])return;
     $(`#compare-${side}`).value=value;text(`#compare-${side}-file-note`,`${file.name} · ${file.size.toLocaleString()} bytes · read locally`);pending[side]=false;
     if(!pending.left&&!pending.right)run();
    }catch(e){if(ticket===tickets[side]){$(`#compare-${side}`).value='';text(`#compare-${side}-file-note`,'');showError('#compare-error',Error(`${side==='left'?'Left':'Right'} file: ${e.message}`));}}
    finally{if(ticket===tickets[side]){pending[side]=false;syncRun();}if(field.files[0]===file)field.value='';}
   };
  }
  $('#compare-run').onclick=run;
  $('#compare-swap').onclick=()=>{cancelAll();const a=$('#compare-left').value;$('#compare-left').value=$('#compare-right').value;$('#compare-right').value=a;for(const side of ['left','right'])text(`#compare-${side}-file-note`,'');run();};
  $('#compare-clear').onclick=()=>{cancelAll();for(const side of ['left','right']){$(`#compare-${side}`).value='';$(`#compare-${side}-file`).value='';text(`#compare-${side}-file-note`,'');}$('#compare-left').focus();};
  $('#compare-download').onclick=()=>{if(result)download(result,'parsecove-json-comparison.json','application/json;charset=utf-8');};
  for(const id of ['compare-array-mode','compare-array-path','compare-array-key','compare-ignore-paths'])$('#'+id).addEventListener(id==='compare-array-mode'?'change':'input',()=>{reset();ruleLabels();});
  $$('[data-compare-example]').forEach(button=>button.onclick=()=>{cancelAll();setRules();const [a,b]=COMPARE_SAMPLES[button.dataset.compareExample];$('#compare-left').value=a;$('#compare-right').value=b;for(const side of ['left','right'])text(`#compare-${side}-file-note`,'');run();});
  $('#compare-keyed-example').onclick=()=>{cancelAll();setRules(CASES.compare.options);$('#compare-left').value=CASES.compare.left;$('#compare-right').value=CASES.compare.right;for(const side of ['left','right'])text(`#compare-${side}-file-note`,'');run();};
  $('#compare-unordered-example').onclick=()=>{cancelAll();setRules({arrayMode:'unordered'});$('#compare-left').value='["red","red","blue"]';$('#compare-right').value='["blue","red"]';for(const side of ['left','right'])text(`#compare-${side}-file-note`,'');run();};
  const publicCase=DECISION_DATA.compare.find(c=>'guide-'+c.id===new URLSearchParams(location.search).get('example'));
  if(publicCase){$('#compare-left').value=publicCase.left;$('#compare-right').value=publicCase.right;}
  bindWorkspace({$$,jumps:{left:()=>$('#compare-left'),right:()=>$('#compare-right'),rules:()=>$('#compare-array-mode'),result:()=>$('#diff-title'),trees:()=>$('[data-json-explorer="jc-left"] summary')},examples:{keyed:()=>{$('#compare-keyed-example').click();revealWorkspace(result?$('#diff-title'):$('#compare-error'));}},actions:{compare:()=>{$('#compare-run').click();revealWorkspace(result?$('#diff-title'):$('#compare-error'));}}});
  initCompareTasks({$,$$});$('.compare-rule-options').disabled=false;$('#compare-keyed-example').disabled=false;$('#compare-unordered-example').disabled=false;ruleLabels();syncRun();run();
 }
}
