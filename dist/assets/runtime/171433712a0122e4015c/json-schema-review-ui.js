export function createSchemaReviewUI({$,text,showError,download,readSamples,onChange}){
 const editor=$('#sg-review-schema'),formats=$('#sg-review-formats');
 let generated=null,hasCopy=false,sourceBusy=false,revision=0,job=null,report=null;
 function stop(){if(job){clearTimeout(job.timer);job.worker.terminate();job=null;}}
 function controls(){
  $('#sg-edit-copy').disabled=!generated||sourceBusy;$('#sg-edit-copy').textContent=hasCopy?'Reset edited copy':'Edit a copy';
  editor.disabled=!hasCopy||sourceBusy;formats.disabled=!hasCopy||sourceBusy;$('#sg-review-run').disabled=!hasCopy||sourceBusy||!!job;$('#sg-review-cancel').disabled=!job;
  const exportable=hasCopy&&!sourceBusy&&editor.value.length>0&&editor.value.length<=128000;
  $('[data-copy="sg-review-schema"]').disabled=!exportable;$('#sg-review-download').disabled=!exportable;$('#sg-review-report-download').disabled=!report;
  $('#sg-review').setAttribute('aria-busy',String(!!job));
 }
 function invalidateSamples(){revision++;stop();report=null;text('#sg-review-issues','');showError('#sg-review-error',null);text('#sg-review-status',hasCopy?'Edited draft not checked against the current source samples.':'Choose Edit a copy after generating a schema.');controls();}
 function changed(){invalidateSamples();onChange({copied:false});}
 function fail(message){stop();report=null;showError('#sg-review-error',Error(message));text('#sg-review-status','No complete sample verdict. Your edited draft is retained.');controls();}
 $('#sg-edit-copy').onclick=()=>{
  if(!generated||sourceBusy)return;invalidateSamples();hasCopy=true;editor.value=generated;formats.checked=false;invalidateSamples();$('#sg-review').open=true;onChange({copied:true});editor.focus();editor.scrollIntoView({block:'center'});
 };
 editor.oninput=formats.onchange=changed;
 $('#sg-review-run').onclick=()=>{
  if(!hasCopy||sourceBusy||job)return;invalidateSamples();const id=revision,{raw,mode}=readSamples(),schema=editor.value,options={mode,formats:formats.checked};
  if(schema.length>128000){fail('Edited schema exceeds 128,000 UTF-16 code units.');return;}
  try{
   const worker=new Worker(new URL('./json-schema-generator-worker.js',import.meta.url),{type:'module'});
   job={worker,timer:setTimeout(()=>{if(job?.worker===worker)fail('The local worker did not load within 10 seconds.');},10000)};controls();text('#sg-review-status','Loading the local validator…');
   worker.onmessage=event=>{
    if(job?.worker!==worker||revision!==id)return;
    if(event.data.type==='ready'){
     clearTimeout(job.timer);job.timer=setTimeout(()=>{if(job?.worker===worker)fail('Sample checks exceeded five seconds and were stopped. Use fewer or simpler samples.');},5000);
     text('#sg-review-status','Checking every current sample against the complete edited draft…');worker.postMessage({id,action:'review',raw,schema,options});
    }else if(event.data.type==='result'&&event.data.id===id){
     stop();report=event.data.result;
     text('#sg-review-status',report.complete?`${report.checkedSamples} of ${report.samples} samples checked: ${report.passed} pass, ${report.failed} fail. Draft ${report.dialect==='draft7'?'7':report.dialect}. ${report.failed?'Some source samples do not satisfy this edited draft.':'All current samples satisfy this edited draft; review your business rules.'}`:report.message||'No complete sample verdict.');
     text('#sg-review-issues',report.records.filter(record=>record.valid!==true).map(record=>`Sample ${record.sample}, source line ${record.line}: ${record.state}\n`+record.issues.map(issue=>`${issue.instancePath===null?'Schema':issue.instancePath||'(root)'} · ${issue.keyword}: ${issue.message}`).join('\n')).join('\n\n')+(report.issuesLimited?'\nIssue previews are limited or clipped; the check counts above are unchanged.':''));controls();
    }
   };
   worker.onerror=event=>{event.preventDefault();if(job?.worker===worker)fail('The local sample-check worker could not complete.');};
  }catch(error){fail('Local sample checks are unavailable: '+error.message);}
 };
 $('#sg-review-cancel').onclick=()=>{invalidateSamples();text('#sg-review-status','Sample check cancelled. Your edited draft is retained; no verdict is issued.');};
 $('#sg-review-download').onclick=()=>{if(hasCopy&&!sourceBusy&&editor.value.length&&editor.value.length<=128000)download(editor.value,'parsecove-edited-schema.json','application/schema+json;charset=utf-8');};
 $('#sg-review-report-download').onclick=()=>{if(report)download(JSON.stringify(report,null,2)+'\n','parsecove-schema-sample-check.json','application/json;charset=utf-8');};
 controls();
 return {invalidateSamples,setGenerated(value){generated=value;controls();},setSourceBusy(value){if(value&&!sourceBusy)invalidateSamples();sourceBusy=value;controls();},candidate(){return hasCopy?{schema:editor.value,dialect:'auto',formats:formats.checked,source:'edited'}:null;},clear(){hasCopy=false;editor.value='';formats.checked=false;$('#sg-review').open=false;invalidateSamples();}};
}
