import {previewJsonRepair,REPAIR_LIMITS} from './json-repair-core.js';
import {CASE} from './json-repair-case.js';

export function createJsonRepairUI({$,text,showError,download,input,onExample,onAdopt,onCheckSchema}){
 const copy=$('[data-copy="jr-complete"]');let result=null,busy=false;
 const short=(value,max=160)=>value.length>max?value.slice(0,max).replace(/[\uD800-\uDBFF]$/,'')+'…':value;
 function invalidate(){
  result=null;$('#jr-output').value='';text('#jr-complete','');$('#jr-rows').replaceChildren();text('#jr-note','');showError('#jr-error',null);text('#jr-status','Preview explicit fixes on the current input. The original stays unchanged.');
  for(const element of [copy,$('#jr-adopt'),$('#jr-schema'),$('#jr-download'),$('#jr-report')])element.disabled=true;
 }
 function preview(){
  if(busy)return;invalidate();
  try{
   result=previewJsonRepair(input.value,{fence:$('#jr-fence').checked,comments:$('#jr-comments').checked,trailingCommas:$('#jr-trailing').checked,bom:$('#jr-bom').checked});
   $('#jr-output').value=short(result.candidate,REPAIR_LIMITS.preview);
   for(const change of result.edits.slice(0,REPAIR_LIMITS.visible)){
    const row=document.createElement('tr');
    for(const value of [change.rule,`${change.line}:${change.column}`,JSON.stringify(change.originalPreview).replaceAll('\ufeff','\\uFEFF')+(change.previewClipped?' …':''),JSON.stringify(short(change.replacement)).replaceAll('\ufeff','\\uFEFF')]){const cell=document.createElement('td'),code=document.createElement('code');code.textContent=value;cell.append(code);row.append(cell);}$('#jr-rows').append(row);
   }
   text('#jr-note',`${result.edits.length} proposed edits; showing ${Math.min(result.edits.length,REPAIR_LIMITS.visible)} rows. Original ranges use UTF-16 code units, with 1-based line/column positions.${result.candidate.length>REPAIR_LIMITS.preview?' Candidate display is truncated.':''} No original text was replaced.`);
   if(result.valid){text('#jr-complete',result.candidate);copy.disabled=false;$('#jr-download').disabled=false;$('#jr-report').disabled=false;$('#jr-adopt').disabled=!result.changed;$('#jr-schema').disabled=false;text('#jr-status',result.changed?'Candidate passes strict JSON validation. Review the changes before adopting it.':'The input already passes strict JSON validation. No allowed syntax changes are needed.');}
   else{showError('#jr-error',Error('Candidate is not valid JSON: '+result.error));text('#jr-status','No valid repair candidate. Adoption, candidate copying and downloads remain disabled. Missing data was not invented.');}
  }catch(error){invalidate();showError('#jr-error',error);text('#jr-status','No complete repair preview. Original input is unchanged.');}
 }
 $('#jr-preview').onclick=preview;
 $('#jr-example').onclick=()=>{if(busy)return;onExample(CASE.input);preview();};
 for(const id of ['fence','comments','trailing','bom'])$('#jr-'+id).onchange=invalidate;
 $('#jr-adopt').onclick=()=>{if(!result?.valid||!result.changed)return;const candidate=result.candidate;onAdopt(candidate);text('#jr-status','Candidate adopted explicitly. The main JSON tool now processes that input; this preview was cleared.');};
 $('#jr-schema').onclick=()=>{if(busy||!result?.valid)return;const candidate=result.candidate;onCheckSchema(candidate);text('#jr-status','Complete candidate adopted as the JSON input and sent to the selected schema check. This repair preview was cleared.');};
 $('#jr-download').onclick=()=>{if(result?.valid)download(result.candidate,'parsecove-repaired-candidate.json','application/json;charset=utf-8');};
 $('#jr-report').onclick=()=>{if(result?.valid)download(JSON.stringify({valid:true,changed:result.changed,rules:result.rules,positions:'Original UTF-16 offsets; end exclusive; 1-based line and column',edits:result.edits.map(({start,end,line,column,rule,reason,replacement})=>({start,end,line,column,rule,reason,removedCodeUnits:end-start,replacementCodeUnits:replacement.length}))},null,2)+'\n','parsecove-repair-report.json','application/json;charset=utf-8');};
 invalidate();
 function setBusy(state){busy=state;$('#jr-rules').disabled=state;$('#jr-preview').disabled=state;$('#jr-example').disabled=state;if(state)invalidate();}
 setBusy(false);return {invalidate,setBusy};
}
