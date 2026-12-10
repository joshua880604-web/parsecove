import {GENERATOR_LIMITS} from './json-schema-generator-limits.js';
import {decodeFile} from './data-common.js';
import {createSchemaReviewUI} from './json-schema-review-ui.js';
import {jsonSchemaLocation} from './json-schema-locations.js';
import {renderSchemaIssueLocations} from './json-schema-location-ui.js';
import {revealWorkspace} from './workspace-navigation.js';

const examples={
 array:{mode:'json',required:'observed',raw:'[\n  {"id":"001","name":"Ada","note":null},\n  {"id":"002","note":"Ready"}\n]'},
 mixed:{mode:'json',required:'none',raw:'[1, "two", null, {"ok":true}]'},
 jsonl:{mode:'jsonl',required:'observed',raw:'{"id":"001","active":true}\n{"id":"002","active":false,"score":1.5}'}
};
export function initSchemaGenerator({$,text,showError,download}){
 const input=$('#sg-input'),output=$('#sg-output'),trial=$('#sg-trial-input');
 let revision=0,job=null,fileBusy=false,published=null,trialReport=null,trialSnapshot=null;
 const review=createSchemaReviewUI({$,text,showError,download,readSamples:()=>({raw:input.value,mode:$('#sg-mode').value}),onChange({copied}){if(job?.action==='check'){revision++;stop();}if(copied)$('#sg-trial-schema').value='edited';clearTrial();}});
 function options(){return {mode:$('#sg-mode').value,dialect:$('#sg-dialect').value,required:$('#sg-required').value};}
 function candidate(){return $('#sg-trial-schema').value==='edited'?review.candidate():published?{schema:published.output,dialect:published.report.dialect,formats:false,source:'generated'}:null;}
 function stop(){if(job){clearTimeout(job.timer);job.worker.terminate();job=null;}}
 function controls(){
  $('#sg-run').disabled=fileBusy||!!job;$('#sg-cancel').disabled=!job;$('#sg-check').disabled=!candidate()||fileBusy||!!job;
  trial.disabled=!candidate()||fileBusy||job?.action==='generate';
  $('#sg-trial-generated-option').disabled=!published;$('#sg-trial-edited-option').disabled=!review.candidate();
  text('#sg-trial-schema-note',$('#sg-trial-schema').value==='edited'?'Uses your edited draft':'Uses the generated schema');
  for(const id of ['#sg-download','[data-copy="sg-output"]'])$(id).disabled=!published;
  $('#sg-trial-download').disabled=!trialReport;$('#sg-bench').setAttribute('aria-busy',String(!!job||fileBusy));
  review.setGenerated(published?.output??null);review.setSourceBusy(fileBusy||job?.action==='generate');
 }
 function clearTrial(){trialReport=null;trialSnapshot=null;const name=$('#sg-trial-schema').value==='edited'?'edited draft':'generated schema';text('#sg-trial-status',candidate()?`Check a separate document against the selected ${name}.`:`No current ${name}. Generate a schema or select an available edited draft.`);text('#sg-trial-issues','');text('#sg-trial-selection','');controls();}
 function trialCurrent(){
  const selected=candidate(),schemaEditor=trialSnapshot?.source==='edited'?$('#sg-review-schema'):output;
  if(!trialSnapshot||!selected||trial.value!==trialSnapshot.raw||selected.source!==trialSnapshot.source||selected.schema!==trialSnapshot.schema||selected.formats!==trialSnapshot.formats||schemaEditor.value!==trialSnapshot.schema){clearTrial();return false;}return true;
 }
 function locateTrial(kind,record,issue){
  if(!trialCurrent())return;
  try{
   const field=kind==='instance'?trial:trialSnapshot.source==='edited'?$('#sg-review-schema'):output;
   const range=jsonSchemaLocation(kind==='instance'?trialSnapshot.raw:trialSnapshot.schema,issue[kind+'Target']);
   revealWorkspace(field);field.setSelectionRange(range.editorStart,range.editorEnd);field.scrollTop=Math.max(0,(range.line-3)*(parseFloat(getComputedStyle(field).lineHeight)||22));
   text('#sg-trial-selection',`Selected ${kind==='instance'?'JSON value or parent':trialSnapshot.source==='edited'?'edited schema rule':'generated schema rule'} at line ${range.line}, column ${range.column}. Sources are unchanged.`);
  }catch(error){text('#sg-trial-selection','Exact location unavailable: '+error.message);}
 }
 function invalidate(){
  revision++;stop();fileBusy=false;published=null;output.value='';text('#sg-report','');review.invalidateSamples();clearTrial();showError('#sg-error',null);text('#sg-status','Generate a schema to review and verify the current samples.');text('#sg-file-note','');controls();
 }
 function fail(message,action){
  stop();if(action==='generate'){published=null;output.value='';text('#sg-report','');text('#sg-status','No verified schema is available.');}
  else{trialReport=null;trialSnapshot=null;text('#sg-trial-status','No validity verdict is available.');text('#sg-trial-issues','');text('#sg-trial-selection','');}
  showError('#sg-error',Error(message));controls();
 }
 function start(action){
  if(fileBusy||job||action==='check'&&!candidate())return;
  if(action==='generate')invalidate();else{clearTrial();showError('#sg-error',null);}
  const id=revision,settings=options(),raw=action==='generate'?input.value:trial.value,selectedSchema=action==='check'?candidate():null;
  if(raw.length>(action==='generate'?GENERATOR_LIMITS.input:1000000)){fail('Input exceeds this task’s character limit.',action);return;}
  try{
   const worker=new Worker(new URL('./json-schema-generator-worker.js',import.meta.url),{type:'module'});
   job={worker,action,timer:setTimeout(()=>{if(job?.worker===worker)fail('The local worker did not load within 10 seconds. No result was issued.',action);},10000)};
   text(action==='generate'?'#sg-status':'#sg-trial-status','Loading the local schema worker…');controls();
   worker.onmessage=event=>{
    if(revision!==id||job?.worker!==worker)return;
    if(event.data.type==='ready'){
     clearTimeout(job.timer);job.timer=setTimeout(()=>{if(job?.worker===worker)fail('Local processing exceeded its time limit and was stopped. Use fewer or simpler samples.',action);},action==='generate'?GENERATOR_LIMITS.workerMilliseconds:3000);
     text(action==='generate'?'#sg-status':'#sg-trial-status',action==='generate'?'Inferring types and verifying every sample…':'Checking the separate document…');
     worker.postMessage({id,action,raw,schema:selectedSchema?.schema,options:action==='generate'?settings:{dialect:selectedSchema.dialect,formats:selectedSchema.formats}});
    }else if(event.data.type==='result'&&event.data.id===id){
     stop();const result=event.data.result;
     if(action==='generate'){
      if(result.state!=='verified'){fail(result.report.message,action);return;}
      published=result;output.value=result.output;const r=result.report;
      text('#sg-status',`Verified against ${r.validatedSamples} of ${r.samples} ${r.mode==='jsonl'?'JSONL samples':'JSON documents'}. Draft ${r.dialect==='draft7'?'7':r.dialect}.`);
      text('#sg-report',`Required fields: ${r.required==='none'?'none inferred':'present in every observed object at each shape'}. All array elements inspected. Additional properties remain allowed. Formats, examples and business constraints are not inferred. Sample agreement does not prove a complete business contract.`);
     }else{
      const selected=candidate();if(!selected||trial.value!==raw||selected.source!==selectedSchema.source||selected.schema!==selectedSchema.schema||selected.formats!==selectedSchema.formats){clearTrial();return;}
      trialReport={...result,schemaSource:selectedSchema.source};trialSnapshot={raw,...selectedSchema};const name=selectedSchema.source==='edited'?'edited draft':'generated schema';const verdict=result.valid===true?(selectedSchema.source==='edited'?'Valid against this edited draft.':'Valid against this generated schema.'):result.valid===false?`This document does not satisfy the ${name}.`:'No validity verdict: '+result.state.replaceAll('-',' ')+'.';
      text('#sg-trial-status',verdict);renderSchemaIssueLocations($('#sg-trial-issues'),[{sample:null,line:null,state:result.state,valid:result.valid,issues:result.issues}],locateTrial);
     }
     controls();
    }
   };
   worker.onerror=event=>{event.preventDefault();if(job?.worker===worker)fail('The local schema worker could not complete. No result was issued.',action);};
  }catch(error){fail('Local processing is unavailable: '+error.message,action);}
 }
 input.oninput=invalidate;for(const id of ['mode','dialect','required'])$('#sg-'+id).onchange=invalidate;
 trial.oninput=()=>{if(job?.action==='check'){revision++;stop();}clearTrial();showError('#sg-error',null);controls();};
 $('#sg-trial-schema').onchange=()=>{if(job?.action==='check'){revision++;stop();}clearTrial();showError('#sg-error',null);controls();};
 $('#sg-run').onclick=()=>start('generate');$('#sg-check').onclick=()=>start('check');
 $('#sg-cancel').onclick=()=>{const action=job?.action;revision++;stop();if(action==='generate'){invalidate();text('#sg-status','Generation cancelled. No schema was published.');}else{clearTrial();text('#sg-trial-status','Check cancelled. No verdict was issued.');}controls();};
 $('#sg-clear').onclick=()=>{invalidate();review.clear();$('#sg-trial-schema').value='generated';input.value='';trial.value='';controls();input.focus();};
 for(const [key,value] of Object.entries(examples))$('#sg-example-'+key).onclick=()=>{invalidate();input.value=value.raw;$('#sg-mode').value=value.mode;$('#sg-required').value=value.required;input.focus();text('#sg-status','Public example loaded. Choose Generate schema when ready.');};
 $('#sg-file').onchange=async()=>{
  const file=$('#sg-file').files[0];if(!file)return;invalidate();const ticket=revision;fileBusy=true;controls();text('#sg-file-note','Reading the UTF-8 file locally…');
  try{if(file.size>2000000)throw Error('File exceeds 2,000,000 bytes.');const raw=decodeFile(await file.arrayBuffer());if(ticket!==revision)return;if(raw.length>GENERATOR_LIMITS.input)throw Error('Input exceeds 900,000 UTF-16 code units.');input.value=raw;text('#sg-file-note',`${file.name} · read locally. Confirm JSON or JSONL mode, then generate.`);}
  catch(error){if(ticket===revision){showError('#sg-error',error);text('#sg-file-note','File was not loaded. The editor is unchanged.');}}
  finally{if(ticket===revision){fileBusy=false;controls();}if($('#sg-file').files[0]===file)$('#sg-file').value='';}
 };
 $('#sg-download').onclick=()=>{if(published)download(published.output,'parsecove-generated-schema.json','application/schema+json;charset=utf-8');};
 $('#sg-trial-download').onclick=()=>{if(trialReport&&trialCurrent())download(JSON.stringify(trialReport,null,2)+'\n','parsecove-schema-check.json','application/json;charset=utf-8');};
 invalidate();
}
