import {BOM_FILE_LIMITS,bomCopyName} from './bom-file-core.js';

export function initBomFile({$,text,showError,download}){
 const picker=$('#bom-file');let revision=0,job=null,result=null;
 function stop(){if(job){clearTimeout(job.timer);job.worker.terminate();job=null;}$('#bom-file-cancel').disabled=true;$('#bom-file-cancel').hidden=true;$('#bom-file-progress').hidden=true;}
 function invalidate(){revision++;stop();result=null;$('#bom-file-result').hidden=true;$('#bom-file-download').disabled=true;for(const id of ['signature','original-size','prefix','validation','copy-size','copy-prefix'])text('#bom-file-'+id,'—');showError('#bom-file-error',null);text('#bom-file-warning','');$('#bom-file-warning').hidden=true;}
 function failure(message){stop();result=null;$('#bom-file-result').hidden=true;$('#bom-file-download').disabled=true;showError('#bom-file-error',Error(message));text('#bom-file-status','No complete file check or removal copy is available.');}
 function publish(value,file){
  result={value,file};$('#bom-file-result').hidden=false;
  text('#bom-file-signature',value.bom.label);text('#bom-file-original-size',`${value.size.toLocaleString()} bytes`);text('#bom-file-prefix',value.prefixHex||'(empty bytes)');
  text('#bom-file-validation',value.utf8==='valid'?'All original file bytes pass strict UTF-8 validation.':value.utf8==='invalid'?'Invalid UTF-8 encountered. Download is disabled.':'Not checked: a UTF-16/32 signature was found. Its payload is not validated or converted.');
  text('#bom-file-copy-size',value.removable?`${value.copySize.toLocaleString()} bytes — exactly 3 fewer`:'No removal copy offered');text('#bom-file-copy-prefix',value.removable?(value.outputPrefixHex||'(empty bytes)'):'—');
  $('#bom-file-download').disabled=!value.removable;
  text('#bom-file-status',value.removable?'UTF-8 BOM found. Download removes one three-byte prefix; the original file stays unchanged.':value.utf8==='invalid'?'The bytes fail strict UTF-8 validation. Removing a prefix cannot repair them; no download is offered.':value.bom.kind==='none'?'No recognized BOM. No bytes will be removed.':'This signature is outside UTF-8 removal. Its payload is not validated or converted here.');
  if(value.repeatLeading){text('#bom-file-warning','At least two UTF-8 BOM sequences are present at the start. This action removes exactly one; the copy will still begin EF BB BF. A remaining U+FEFF may be content.');$('#bom-file-warning').hidden=false;}
 }
 function start(file){
  invalidate();const id=revision;if(!file){text('#bom-file-name','No file selected.');text('#bom-file-status','Choose a local file or load the public CSV example.');return;}
  text('#bom-file-name',`${file.name} · ${file.size.toLocaleString()} bytes · local file`);
  if(file.size>BOM_FILE_LIMITS.file){failure('Choose a file of 256 MiB or smaller.');return;}
  try{
   const worker=new Worker(new URL('./bom-file-worker.js',import.meta.url),{type:'module'});
   job={worker,timer:setTimeout(()=>{if(job?.worker===worker)failure('The local checker did not load within 10 seconds.');},BOM_FILE_LIMITS.loadingMilliseconds)};
   $('#bom-file-cancel').disabled=false;$('#bom-file-cancel').hidden=false;$('#bom-file-progress').value=0;$('#bom-file-progress').hidden=false;text('#bom-file-status','Loading the local checker. File contents stay in this browser.');
   worker.onmessage=event=>{
    if(job?.worker!==worker||revision!==id)return;const value=event.data;
    if(value.type==='ready'){
     clearTimeout(job.timer);job.timer=setTimeout(()=>{if(job?.worker===worker)failure('The file check exceeded 30 seconds and was stopped. Try a smaller file.');},BOM_FILE_LIMITS.checkingMilliseconds);
     text('#bom-file-status','Checking the leading signature and UTF-8 bytes locally…');worker.postMessage({id,file});
    }else if(value.id===id&&value.type==='progress'){$('#bom-file-progress').value=value.total?value.readBytes/value.total:1;text('#bom-file-status',`Checking locally: ${value.readBytes.toLocaleString()} of ${value.total.toLocaleString()} bytes read…`);}
    else if(value.id===id&&value.type==='result'){stop();publish(value.result,file);}
    else if(value.id===id&&value.type==='failure')failure(value.message);
   };
   worker.onerror=event=>{event.preventDefault();if(job?.worker===worker)failure('The local file worker could not complete. No download is available.');};
  }catch(error){failure('Local file checking is unavailable in this browser: '+error.message);}
 }
 picker.onchange=()=>start(picker.files[0]);
 $('#bom-file-example').onclick=()=>{
  picker.value='';const example=JSON.parse($('#bom-file-public-case').textContent),bytes=Uint8Array.from(example.hex.split(/\s+/),part=>parseInt(part,16));
  start(new File([bytes],example.name,{type:'text/csv'}));
 };
 $('#bom-file-cancel').onclick=()=>{invalidate();picker.value='';text('#bom-file-name','No file selected.');text('#bom-file-status','Check cancelled. No file result is retained. Choose a file to check again.');};
 $('#bom-file-clear').onclick=()=>{invalidate();picker.value='';text('#bom-file-name','No file selected.');text('#bom-file-status','Choose a local file or load the public CSV example.');};
 $('#bom-file-download').onclick=()=>{if(result?.value.removable){const {file}=result;download(file.slice(3),bomCopyName(file.name),'application/octet-stream');}};
 if(typeof Worker!=='function'){text('#bom-file-status','Local file checks require browser workers. The complete guide examples remain available below.');return;}
 picker.disabled=false;$('#bom-file-example').disabled=false;$('#bom-file-clear').disabled=false;
}
