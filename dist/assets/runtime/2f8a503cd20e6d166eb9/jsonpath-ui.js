import {queryJsonDocument,JSONPATH_LIMITS} from './jsonpath-core.js';
import {jsonDocument} from './json-document.js';
import {JSONPATH_CASE,JSONPATH_EXAMPLES} from './jsonpath-case.js';

export function createJsonPathUI({$,$$,text,showError,download,input,onExample,onDocument=()=>{},onInspect=()=>{}}){
 const query=$('#jp-query'),allCopy=$('[data-copy="jp-complete"]'),selectedCopy=$('[data-copy="jp-selected-complete"]');
 let result=null,selected=null,busy=false;
 const clip=(value,max=JSONPATH_LIMITS.preview)=>value.length>max?value.slice(0,max).replace(/[\uD800-\uDBFF]$/,'')+'\n… Preview truncated. Complete copy/download retains the source.':value;
 function clear(){
  result=null;selected=null;$('#jp-output').value='';text('#jp-complete','');$('#jp-rows').replaceChildren();$('#jp-selected').value='';text('#jp-selected-complete','');text('#jp-selected-note','');text('#jp-preview-note','');text('#jp-selected-title','Select a match to inspect its source');
  for(const element of [allCopy,selectedCopy,$('#jp-download'),$('#jp-manifest'),$('#jp-locate')])element.disabled=true;
  showError('#jp-error',null);text('#jp-status','Run JSONPath on the current JSON input. Matches and downloads are cleared after edits.');
 }
 function inspect(match){
  onInspect(match);
  selected=match;text('#jp-selected-title',`Source value at ${match.pointer===''?'the document root':JSON.stringify(match.pointer)}`);$('#jp-selected').value=clip(match.source);text('#jp-selected-complete',match.source);selectedCopy.disabled=false;$('#jp-locate').disabled=false;
  text('#jp-selected-note',`Line ${match.line}, column ${match.column}; source offsets ${match.start}–${match.end} in UTF-16 code units, end exclusive.${match.source.length>JSONPATH_LIMITS.preview?' Display truncated; complete copy retains the whole value.':''}`);
 }
 function run(){
  if(busy)return;clear();
  try{
   const sourceDocument=jsonDocument(input.value);result=queryJsonDocument(sourceDocument,query.value,input.value);onDocument(sourceDocument,input.value);$('#jp-output').value=clip(result.output);text('#jp-complete',result.output);allCopy.disabled=false;$('#jp-download').disabled=false;$('#jp-manifest').disabled=false;
   text('#jp-status',`${result.count.toLocaleString()} matches. Source number/string tokens are retained; the input and formatted result are unchanged.`);
   text('#jp-preview-note',`Showing ${Math.min(result.count,JSONPATH_LIMITS.visible)} of ${result.count} match locations.${result.output.length>JSONPATH_LIMITS.preview?' The output display is truncated.':''} Copy complete matches and Download matched JSON contain the complete successful result${result.count?'':': an empty JSON array'}.`);
   for(const match of result.matches.slice(0,JSONPATH_LIMITS.visible)){
    const row=document.createElement('tr');
    for(const value of [JSON.stringify(match.pointer),`${match.line}:${match.column}`,match.type,match.source.length>140?match.source.slice(0,140).replace(/[\uD800-\uDBFF]$/,'')+'…':match.source]){const cell=document.createElement('td'),code=document.createElement('code');code.textContent=value;cell.append(code);row.append(cell);}
    const cell=document.createElement('td'),button=document.createElement('button');button.type='button';button.className='button small';button.textContent='Select';button.setAttribute('aria-label',`Select JSONPath match ${match.pointer||'root'}`);button.onclick=()=>inspect(match);cell.append(button);row.append(cell);$('#jp-rows').append(row);
   }
   if(result.matches.length)inspect(result.matches[0]);
  }catch(error){clear();showError('#jp-error',error);text('#jp-status','No complete query result. Correct the input/expression or use a narrower query.');}
 }
 query.disabled=false;$('#jp-run').disabled=false;$('#jp-example').disabled=false;
 query.oninput=clear;query.onkeydown=event=>{if(event.key==='Enter'&&!event.isComposing){event.preventDefault();run();}};$('#jp-run').onclick=run;
 function loadExample(value){if(busy)return;onExample(value.input);query.value=value.query;run();}
 $('#jp-example').onclick=()=>loadExample(JSONPATH_CASE);
 $$('[data-jsonpath-example]').forEach(button=>{button.disabled=false;button.onclick=()=>loadExample(JSONPATH_EXAMPLES.find(example=>example.id===button.dataset.jsonpathExample));});
 $('#jp-download').onclick=()=>{if(result)download(result.output+'\n','parsecove-jsonpath-matches.json','application/json;charset=utf-8');};
 $('#jp-manifest').onclick=()=>{if(result)download(JSON.stringify({query:result.expression,count:result.count,positions:'UTF-16 source offsets; end exclusive; 1-based line and column',matches:result.matches.map(({source,...location})=>location)},null,2)+'\n','parsecove-jsonpath-locations.json','application/json;charset=utf-8');};
 $('#jp-locate').onclick=()=>{if(!selected)return;input.focus({preventScroll:true});input.setSelectionRange(selected.editorStart,selected.editorEnd);input.scrollIntoView({block:'center'});};
 clear();
 return {clear,stage(expression){if(busy)return false;clear();query.value=expression;text('#jp-status','Selected tree location loaded. Choose Run JSONPath to extract it from the unchanged input.');return true;},setBusy(value){busy=value;query.disabled=value;$('#jp-run').disabled=value;$('#jp-example').disabled=value;$$('[data-jsonpath-example]').forEach(button=>button.disabled=value);if(value)clear();}};
}
