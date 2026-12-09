import {createPatchReviewUI,patchReviewMetadata} from './json-patch-review-ui.js';
import {applyJsonMergePatch,generateJsonMergePatch,MERGE_PATCH_LIMITS} from './json-merge-patch-core.js';
import {formatPatchForEditing} from './json-value-model.js';
import {CASE} from './json-merge-patch-case.js';
import {SCHEMA_LIMITS} from './json-schema-limits.js';

export function createJsonMergePatchUI({$,text,showError,download,readRules,onStrict,onExample,onSchema,onInvalidate}){
 const input=$('#jmp-input'),patchCopy=$('[data-copy="jmp-validated"]'),resultCopy=$('[data-copy="jmp-result"]');let result=null,mode=null,busy=false;
 const changeReview=createPatchReviewUI($('#jmp-review'),{input:$('#compare-left'),download,onLocate(range){$('#compare-left-selection-note').hidden=false;text('#compare-left-selection-note',`Selected original value or parent at source line ${range.line}, column ${range.column}.`);}});
 function controls(){
  const rules=readRules(),strict=rules.arrayMode==='ordered'&&!rules.ignorePaths.length;
  input.disabled=busy;$('#jmp-generate').disabled=busy||!strict;$('#jmp-strict').disabled=busy||strict;
  for(const id of ['apply','example','null-example'])$('#jmp-'+id).disabled=busy;
  $('#jmp-schema').disabled=busy||!result||result.output.length>SCHEMA_LIMITS.input;
  text('#jmp-rules',busy?'Wait for the current local file read to finish.':strict?'Generation uses complete left and right values, with ordered arrays and no ignored paths.':'Generation is disabled by the comparison rules. Choose ordered arrays and no ignored paths explicitly. Applying a Merge Patch still uses the literal left document.');
 }
 function invalidate(){
  onInvalidate();
  changeReview.clear();
  result=null;mode=null;$('#jmp-output').value='';text('#jmp-result','');text('#jmp-validated','');text('#jmp-impact','');text('#jmp-note','');text('#jmp-schema-note','');showError('#jmp-error',null);
  for(const element of [patchCopy,resultCopy,$('#jmp-download'),$('#jmp-download-result'),$('#jmp-report')])element.disabled=true;
  text('#jmp-status','Choose Generate or Apply to preview a complete result. Source edits clear validated outputs.');controls();
 }
 function run(next){
  if(busy)return;invalidate();
  try{
   result=next==='generate'?generateJsonMergePatch($('#compare-left').value,$('#compare-right').value,readRules()):applyJsonMergePatch($('#compare-left').value,input.value);mode=next;
   if(next==='generate')input.value=formatPatchForEditing(result.patch);
   changeReview.setReview(result.review,$('#compare-left').value);
   text('#jmp-validated',result.patch);text('#jmp-result',result.output);
   $('#jmp-output').value=result.output.length>MERGE_PATCH_LIMITS.preview?result.output.slice(0,MERGE_PATCH_LIMITS.preview).replace(/[\uD800-\uDBFF]$/,'')+'\n… Display truncated; complete copy/download retains the result.':result.output;
   for(const element of [patchCopy,resultCopy,$('#jmp-download'),$('#jmp-download-result'),$('#jmp-report')])element.disabled=false;
   text('#jmp-status',next==='generate'?'Merge Patch generated, applied and verified against the complete right JSON value.':'Merge Patch applied to the complete left document. Review the result before using it elsewhere.');
   const s=result.summary;
   text('#jmp-impact',`${s.deletedMembers} existing ${s.deletedMembers===1?'member':'members'} removed; ${s.absentDeletionRequests} deletion ${s.absentDeletionRequests===1?'request':'requests'} for absent members; ${s.newMembers} ${s.newMembers===1?'member':'members'} added; ${s.arrayReplacements} complete-array replacement ${s.arrayReplacements===1?'request':'requests'}. Counts describe merge requests, including equal-value replacements, not a minimal diff.`);
   text('#jmp-note',`${result.codeUnits.toLocaleString()} result UTF-16 code units.${result.output.length>MERGE_PATCH_LIMITS.preview?' Display is truncated; complete copies/downloads retain all output.':''} ${next==='generate'?'Verification compares JSON values; equivalent number spelling and source layout may differ.':'The right input and comparison exclusions were not used.'} Both source inputs remain unchanged. Root null is a valid JSON result, not an absent document.`);
   text('#jmp-schema-note',result.output.length>SCHEMA_LIMITS.input?'Schema handoff is unavailable above 1,000,000 UTF-16 code units. Download the complete result; no truncated subset is validated.':'Use result for schema check copies the complete result into a separate local validation input. Review the selected schema, then run the check. Both comparison inputs stay unchanged.');controls();
  }catch(error){invalidate();showError('#jmp-error',error);text('#jmp-status','Merge Patch action failed. No partial patch, result or validated download is available.');}
 }
 input.oninput=invalidate;$('#jmp-generate').onclick=()=>run('generate');$('#jmp-apply').onclick=()=>run('apply');
 $('#jmp-schema').onclick=()=>{if(!busy&&result&&result.output.length<=SCHEMA_LIMITS.input)onSchema(result.output);};
 $('#jmp-strict').onclick=()=>{if(!busy)onStrict();};
 $('#jmp-example').onclick=()=>{if(busy)return;onExample(CASE.left,CASE.right);run('generate');};
 $('#jmp-null-example').onclick=()=>{if(busy)return;onExample(CASE.nullLeft,CASE.nullRight);run('generate');};
 $('#jmp-download').onclick=()=>{if(result)download(result.patch+'\n','parsecove-merge-patch.json','application/merge-patch+json;charset=utf-8');};
 $('#jmp-download-result').onclick=()=>{if(result)download(result.output+'\n','parsecove-merge-patched-result.json','application/json;charset=utf-8');};
 $('#jmp-report').onclick=()=>{if(result){const {patch,output,review,...report}=result;download(JSON.stringify({mode,...report,changeReview:patchReviewMetadata(review)},null,2)+'\n','parsecove-merge-patch-report.json','application/json;charset=utf-8');}};
 invalidate();return {invalidate,setBusy(state){busy=state;if(state)invalidate();else controls();}};
}
