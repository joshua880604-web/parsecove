import {createPatchReviewUI,patchReviewMetadata} from './json-patch-review-ui.js';
import {applyJsonPatch,generateJsonPatch,PATCH_LIMITS} from './json-patch-core.js';
import {formatPatchForEditing} from './json-value-model.js';
import {CASE} from './json-patch-case.js';
import {SCHEMA_LIMITS} from './json-schema-limits.js';

export function createJsonPatchUI({$,text,showError,download,readRules,onStrict,onExample,onSchema,onInvalidate}){
 const input=$('#jpatch-input'),patchCopy=$('[data-copy="jpatch-validated"]'),resultCopy=$('[data-copy="jpatch-result"]');let value=null,mode=null,busy=false;
 const changeReview=createPatchReviewUI($('#jpatch-review'),{input:$('#compare-left'),download,onLocate(range){$('#compare-left-selection-note').hidden=false;text('#compare-left-selection-note',`Selected original value or parent at source line ${range.line}, column ${range.column}.`);}});
 function controls(){
  const rules=readRules(),strict=rules.arrayMode==='ordered'&&!rules.ignorePaths.length;
  input.disabled=busy;$('#jpatch-generate').disabled=busy||!strict;$('#jpatch-apply').disabled=busy;$('#jpatch-strict').disabled=busy||strict;$('#jpatch-example').disabled=busy;
  $('#jpatch-schema').disabled=busy||!value?.resultExists||value.output.length>SCHEMA_LIMITS.input;
  text('#jpatch-rules',busy?'Wait for the current local file read to finish.':strict?'Generation is ready: ordered arrays, no ignored paths. Both complete documents are used.':'Generation is disabled by the current comparison rules. Choose ordered arrays and no ignored paths explicitly. Apply operations still uses the literal left document.');
 }
 function invalidate(){
  onInvalidate();
  changeReview.clear();
  value=null;mode=null;$('#jpatch-output').value='';text('#jpatch-result','');text('#jpatch-validated','');text('#jpatch-note','');text('#jpatch-schema-note','');showError('#jpatch-error',null);
  for(const element of [patchCopy,resultCopy,$('#jpatch-download'),$('#jpatch-download-result'),$('#jpatch-report')])element.disabled=true;
  text('#jpatch-status','Run a patch action on the current inputs. Edits clear prior validated results.');controls();
 }
 function run(next){
  if(busy)return;invalidate();
  try{
   const left=$('#compare-left').value;
   value=next==='generate'?generateJsonPatch(left,$('#compare-right').value,readRules()):applyJsonPatch(left,input.value);mode=next;
   if(next==='generate')input.value=formatPatchForEditing(value.patch);
   changeReview.setReview(value.review,left);
   text('#jpatch-validated',value.patch);patchCopy.disabled=false;$('#jpatch-download').disabled=false;$('#jpatch-report').disabled=false;
   if(value.resultExists){$('#jpatch-output').value=value.output.length>PATCH_LIMITS.preview?value.output.slice(0,PATCH_LIMITS.preview).replace(/[\uD800-\uDBFF]$/,'')+'\n… Display truncated; complete copy/download retains the result.':value.output;text('#jpatch-result',value.output);resultCopy.disabled=false;$('#jpatch-download-result').disabled=false;}
   text('#jpatch-status',`${value.operations} operations ${next==='generate'?'generated, applied and verified against the complete right JSON value':'applied to the complete left document'}.${value.resultExists?'':' The root was removed: no JSON document remains.'}`);
   text('#jpatch-note',`${value.resultExists?`${value.codeUnits.toLocaleString()} result UTF-16 code units.${value.output.length>PATCH_LIMITS.preview?' Display is truncated; complete copies/downloads retain all output.':''}`:'No result JSON can be copied or downloaded; JSON null would be a different value.'} ${next==='generate'?'Verification checks JSON values; object order and equivalent number spelling may differ from the right source.':'The right document and comparison exclusions were not used.'} Both original inputs remain unchanged.`);
   text('#jpatch-schema-note',!value.resultExists?'Schema checking needs a JSON value; removing the root leaves no document.':value.output.length>SCHEMA_LIMITS.input?'Schema handoff is unavailable above 1,000,000 UTF-16 code units. Download the complete result; no truncated subset is validated.':'Use result for schema check copies the complete result into a separate local validation input. Review the selected schema, then run the check. Both comparison inputs stay unchanged.');controls();
  }catch(error){invalidate();showError('#jpatch-error',error);text('#jpatch-status','Patch action failed. No partial result or validated download is available.');}
 }
 input.oninput=invalidate;$('#jpatch-generate').onclick=()=>run('generate');$('#jpatch-apply').onclick=()=>run('apply');
 $('#jpatch-schema').onclick=()=>{if(!busy&&value?.resultExists&&value.output.length<=SCHEMA_LIMITS.input)onSchema(value.output);};
 $('#jpatch-strict').onclick=()=>{if(!busy)onStrict();};$('#jpatch-example').onclick=()=>{if(busy)return;onExample(CASE.left,CASE.right);run('generate');};
 $('#jpatch-download').onclick=()=>{if(value)download(value.patch+'\n','parsecove-json-patch.json','application/json-patch+json;charset=utf-8');};
 $('#jpatch-download-result').onclick=()=>{if(value?.resultExists)download(value.output+'\n','parsecove-patched-result.json','application/json;charset=utf-8');};
 $('#jpatch-report').onclick=()=>{if(value){const {patch,output,review,...report}=value;download(JSON.stringify({mode,...report,changeReview:patchReviewMetadata(review)},null,2)+'\n','parsecove-patch-report.json','application/json;charset=utf-8');}};
 invalidate();return {invalidate,setBusy(state){busy=state;if(state)invalidate();else controls();}};
}
