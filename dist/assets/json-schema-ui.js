import {SCHEMA_LIMITS} from './json-schema-limits.js';
import {CASE} from './json-schema-case.js';
import {jsonDocument} from './json-document.js';
import {createJsonExplorerModel} from './json-explorer-core.js';
import {decodeFile} from './data-common.js';

export function createJsonSchemaUI({$,text,showError,download,input,onExample,isAvailable=()=>true}){
 const schema=$('#jschema-input'),copy=$('[data-copy="jschema-report"]');
 let revision=0,job=null,result=null,snapshot=null,sourceBusy=false,fileBusy=false,fileTicket=0,page=0,models={};
 const size=10;
 function controls(){
  $('#jschema-run').disabled=sourceBusy||fileBusy||!!job||!isAvailable();$('#jschema-cancel').disabled=!job;
  for(const id of ['valid','invalid'])$('#jschema-example-'+id).disabled=sourceBusy||fileBusy;
 }
 function stop(){if(job){clearTimeout(job.timer);job.worker.terminate();job=null;}}
 function invalidate(){
  revision++;stop();result=null;snapshot=null;models={};page=0;copy.disabled=true;$('#jschema-download').disabled=true;text('#jschema-report','');$('#jschema-issues').replaceChildren();$('#jschema-pager').hidden=true;showError('#jschema-error',null);text('#jschema-selection','');text('#jschema-status','Check the current JSON and schema to obtain a new validity result.');controls();
 }
 function current(){if(!snapshot||input.value!==snapshot.instance||schema.value!==snapshot.schema){invalidate();return false;}return true;}
 function locate(source,pointer){
  if(!current()||pointer===null)return;
  try{
   const editor=source==='instance'?input:schema;
   if(!models[source])models[source]=createJsonExplorerModel(jsonDocument(snapshot[source]),snapshot[source]);
   const model=models[source],range=model.range(model.resolve(pointer));editor.focus();editor.setSelectionRange(range.editorStart,range.editorEnd);editor.scrollTop=Math.max(0,(range.line-3)*parseFloat(getComputedStyle(editor).lineHeight||'22'));editor.scrollIntoView({block:'center'});
   text('#jschema-selection',`Selected ${source==='instance'?'JSON value or parent':'schema rule'} at line ${range.line}, column ${range.column}. Source text is unchanged.`);
  }catch(error){text('#jschema-selection','Source location unavailable: '+error.message);}
 }
 function renderIssues(){
  $('#jschema-issues').replaceChildren();if(!result)return;
  for(const item of result.issues.slice(page*size,(page+1)*size)){
   const li=document.createElement('li'),title=document.createElement('h4'),message=document.createElement('p'),locations=document.createElement('div');locations.className='schema-issue-locations';title.textContent=item.keyword;message.textContent=item.message;li.append(title,message);
   for(const [source,path,target,label] of [['instance',item.instancePath,item.instanceTarget,'JSON instance'],['schema',item.schemaPath,item.schemaTarget,'Schema rule']]){
    if(path===null)continue;const box=document.createElement('div'),heading=document.createElement('strong'),code=document.createElement('code'),button=document.createElement('button');heading.textContent=label;code.textContent=path===''?'(root — empty pointer)':JSON.stringify(path);button.type='button';button.className='button small';button.textContent=source==='instance'?'Locate JSON value / parent':'Locate schema rule';button.disabled=target===null;button.dataset.schemaLocate=source;button.onclick=()=>locate(source,target);box.append(heading,code,button);locations.append(box);
   }
   li.append(locations);$('#jschema-issues').append(li);
  }
  $('#jschema-pager').hidden=result.issues.length<=size;$('#jschema-prev').disabled=page===0;$('#jschema-next').disabled=(page+1)*size>=result.issues.length;
  text('#jschema-page',result.issues.length?`Issues ${page*size+1}–${Math.min((page+1)*size,result.issues.length)} of ${result.issues.length} listed`:'');
 }
 function publish(value,source){
  result=value;snapshot=source;models={};page=0;
  const heading=value.valid===true?'Valid against the selected schema.':value.valid===false?'The JSON does not satisfy the selected schema.':'No validity verdict: '+value.state.replaceAll('-',' ')+'.';
  text('#jschema-status',`${heading} ${value.dialect||'Dialect not determined'}. String format checks ${value.formatsChecked?'enabled':'disabled (format is annotation only)'}.${value.issuesLimited?' More issues exist than the listed preview.':''} Sources remain unchanged.`);
  const report=JSON.stringify(value,null,2)+'\n';text('#jschema-report',report);copy.disabled=false;$('#jschema-download').disabled=false;renderIssues();controls();
 }
 function fail(message){stop();result=null;snapshot=null;copy.disabled=true;$('#jschema-download').disabled=true;text('#jschema-report','');$('#jschema-issues').replaceChildren();$('#jschema-pager').hidden=true;showError('#jschema-error',Error(message));text('#jschema-status','No validity verdict was issued. Edit the sources or retry.');controls();}
 function run(){
  if(sourceBusy||fileBusy){text('#jschema-status','Wait for the current local file read, then choose Check against schema.');return;}if(!isAvailable())return;invalidate();
  const id=revision,source={instance:input.value,schema:schema.value},options={dialect:$('#jschema-dialect').value,formats:$('#jschema-formats').checked};
  if(source.schema.length>SCHEMA_LIMITS.schema){fail('Schema exceeds 128,000 UTF-16 code units.');return;}
  if(source.instance.length>SCHEMA_LIMITS.input){fail('JSON instance exceeds 1,000,000 UTF-16 code units.');return;}
  try{
   const worker=new Worker(new URL('./json-schema-worker.js',import.meta.url),{type:'module'});
   job={worker,timer:setTimeout(()=>{if(job?.worker===worker)fail('The local validator did not load within 10 seconds. No verdict is available.');},10000)};controls();text('#jschema-status','Loading the local validator. Your sources stay in this browser.');
   worker.onmessage=event=>{
    if(job?.worker!==worker||revision!==id)return;
    if(event.data.type==='ready'){
     clearTimeout(job.timer);job.timer=setTimeout(()=>{if(job?.worker===worker)fail('The local check exceeded 3 seconds and was stopped. Reduce schema or data complexity, then try again.');},SCHEMA_LIMITS.workerMilliseconds);
     text('#jschema-status','Checking JSON against the schema locally…');worker.postMessage({id,...source,options});
    }else if(event.data.type==='result'&&event.data.id===id){stop();if(revision===id)publish(event.data.result,source);}
   };
   worker.onerror=event=>{event.preventDefault();if(job?.worker===worker)fail('The local validation worker could not complete. No verdict is available.');};
  }catch(error){fail('Local validation is unavailable in this browser: '+error.message);}
 }
 schema.oninput=()=>{fileTicket++;fileBusy=false;text('#jschema-file-note','');invalidate();};
 for(const id of ['dialect','formats'])$('#jschema-'+id).onchange=invalidate;
 $('#jschema-run').onclick=run;$('#jschema-cancel').onclick=()=>{invalidate();text('#jschema-status','Check cancelled. No validity verdict is available.');};
 for(const name of ['valid','invalid'])$('#jschema-example-'+name).onclick=()=>{
  fileTicket++;fileBusy=false;onExample(CASE[name]);schema.value=CASE.schema;$('#jschema-dialect').value='auto';$('#jschema-formats').checked=false;text('#jschema-file-note','');run();
 };
 $('#jschema-file').onchange=async()=>{
  const file=$('#jschema-file').files[0];if(!file)return;invalidate();const ticket=++fileTicket;fileBusy=true;controls();text('#jschema-file-note','Reading schema locally…');
  try{if(file.size>512000)throw Error('Schema file exceeds 512,000 bytes.');const raw=decodeFile(await file.arrayBuffer());if(ticket!==fileTicket)return;if(raw.length>SCHEMA_LIMITS.schema)throw Error('Schema exceeds 128,000 UTF-16 code units.');schema.value=raw;text('#jschema-file-note',`${file.name} · ${file.size.toLocaleString()} bytes · read locally`);}
  catch(error){if(ticket===fileTicket){showError('#jschema-error',error);text('#jschema-file-note','');}}
  finally{if(ticket===fileTicket){fileBusy=false;controls();}if($('#jschema-file').files[0]===file)$('#jschema-file').value='';}
 };
 $('#jschema-prev').onclick=()=>{if(current()&&page>0){page--;renderIssues();}};$('#jschema-next').onclick=()=>{if(current()&&(page+1)*size<result.issues.length){page++;renderIssues();}};
 $('#jschema-download').onclick=()=>{if(current()&&result)download($('#jschema-report').textContent,'parsecove-schema-validation.json','application/json;charset=utf-8');};
 invalidate();return {invalidate,check:run,setBusy(state){sourceBusy=state;if(state){invalidate();text('#jschema-status','Waiting for the current JSON file read to finish.');}controls();}};
}
