export function createJsonlFileClient(){
 if(typeof Worker!=='function')throw Error('Module workers are unavailable. Use editable text mode or a supported browser for large files.');
 const worker=new Worker(new URL('./jsonl-file-worker.js',import.meta.url),{type:'module'}),pending=new Map();let next=0,closed=false,ready=false,generation=0;
 let resolveReady,rejectReady;const boot=new Promise((resolve,reject)=>{resolveReady=resolve;rejectReady=reject;});
 const timer=setTimeout(()=>close(Error('The file reader could not start. Retry in a supported browser.')),15000);
 function close(error=Error('File reader closed.')){if(closed)return;closed=true;clearTimeout(timer);worker.terminate();rejectReady(error);for(const task of pending.values())task.reject(error);pending.clear();}
 worker.onmessage=({data})=>{
  if(closed)return;if(data.type==='ready'){ready=true;clearTimeout(timer);resolveReady();return;}
  const task=pending.get(data.id);if(!task)return;
  if(data.type==='progress')task.progress?.(data.data);
  else{pending.delete(data.id);if(data.type==='error')task.reject(Error(data.data.message));else if(data.type==='result')task.resolve(data.data);}
 };
 worker.onerror=event=>{event.preventDefault();close(Error('The background reader failed. Text mode remains available; reopen the file to retry.'));};
 worker.onmessageerror=()=>close(Error('The file reader returned an unreadable message. Reopen the file.'));
 return {
  async request(type,payload={},progress){const ticket=generation;await boot;if(closed)throw Error('File reader closed.');if(ticket!==generation)throw Error('Operation cancelled.');const id=++next;return new Promise((resolve,reject)=>{pending.set(id,{resolve,reject,progress});try{worker.postMessage({id,type,payload});}catch(error){pending.delete(id);reject(error);}});},
  cancel(){if(closed)return;generation++;worker.postMessage({type:'cancel'});for(const [id,task] of pending){task.reject(Error('Operation cancelled.'));pending.delete(id);}},
  close,
  get ready(){return ready&&!closed;}
 };
}
