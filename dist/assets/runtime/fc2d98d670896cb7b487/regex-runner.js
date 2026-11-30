export function startRegexJob(config,{startupMs=5000,runMs=2000,onReady=()=>{},makeWorker=()=>new Worker(new URL('./regex-worker.js',import.meta.url),{type:'module'})}={}){
 let worker,timer,done=false,started=false,resolveJob,rejectJob;
 const promise=new Promise((resolve,reject)=>{resolveJob=resolve;rejectJob=reject;});
 function finish(error,result){
  if(done)return;done=true;clearTimeout(timer);worker?.terminate();
  if(error)rejectJob(error);else resolveJob(result);
 }
 const cancel=()=>{const error=Error('Test cancelled.');error.name='AbortError';finish(error);};
 try{
  worker=makeWorker();
  timer=setTimeout(()=>finish(Error('The local test could not start within 5 seconds. Check browser worker support and reload.')),startupMs);
  worker.onmessage=event=>{
   if(done)return;const data=event.data;
   if(data?.type==='ready'&&!started){
    started=true;clearTimeout(timer);onReady();
    timer=setTimeout(()=>finish(Error('Stopped after 2 seconds. Simplify the pattern or shorten the input; no result was accepted.')),runMs);
    try{worker.postMessage(config);}catch{finish(Error('The local test could not receive the input.'));}
   }else if(started&&data?.type==='result')finish(null,{report:data.report,json:data.json});
   else if(data?.type==='error')finish(Error(data.message||'The local regular expression test failed.'));
  };
  worker.onerror=event=>{event.preventDefault?.();finish(Error('The local test worker failed. Reload or check browser worker support; the pattern was not run on the page.'));};
  worker.onmessageerror=()=>finish(Error('The local test returned unreadable data.'));
 }catch{finish(Error('Web Workers are unavailable. This tool cannot run the pattern safely in this browser.'));}
 return {promise,cancel};
}
