import {startRegexJob} from './regex-runner.js';

const EXAMPLES={
 ids:{pattern:'id=(?<id>\\d+)',flags:'gu',input:'id=001; name=Lin\nid=002; name=Mei',replacement:'user-$<id>'},
 optional:{pattern:'(?<word>[A-Za-z]+)(?:-(\\d+))?',flags:'gdu',input:'alpha-12 beta gamma-7',replacement:'[$<word>:$2]'},
 unicode:{pattern:'(?=)',flags:'gu',input:'A😀B',replacement:'|'},
 sticky:{pattern:'\\d+',flags:'gy',input:'12 34',replacement:'[$&]'},
 literal:{pattern:'<[^>]+>',flags:'gu',input:'<b>hello</b> <img src="https://example.com/image.png">',replacement:'[$&]'},
};
export function initRegexTool({$,showError,download}){
 const fields={pattern:$('#regex-pattern'),flags:$('#regex-flags'),input:$('#regex-input'),replacement:$('#regex-template')};
 const runButton=$('#regex-run'),stopButton=$('#regex-stop'),results=$('#regex-results');
 const report=$('#regex-report'),replacement=$('#regex-replacement-output'),replacementExact=$('#regex-replacement-copy');
 let job=null,revision=0,current=null;
 function busy(value){runButton.disabled=value;stopButton.disabled=!value;}
 function reset(message='Input changed. Test again for current matches and replacement.'){
  revision++;job?.cancel();job=null;current=null;busy(false);results.hidden=true;
  report.value='';replacement.value='';replacementExact.textContent='';$('#regex-replacement-quoted').textContent='';$('#regex-highlight').replaceChildren();$('#regex-rows').replaceChildren();
  for(const selector of ['[data-copy="regex-report"]','#regex-report-download','[data-copy="regex-replacement-copy"]','#regex-replacement-download'])$(selector).disabled=true;
  $('#regex-status').textContent=message;showError('#regex-error',null);
 }
 function preview(value,limit=160){const points=Array.from(value);return points.slice(0,limit).join('')+(points.length>limit?' …':'');}
 function highlight(data){
  const source=data.requested.input,shown=data.matches.slice(0,100),view=$('#regex-highlight');
  const split=index=>index>0&&index<source.length&&source.charCodeAt(index-1)>=0xd800&&source.charCodeAt(index-1)<=0xdbff&&source.charCodeAt(index)>=0xdc00&&source.charCodeAt(index)<=0xdfff;
  if(!data.inputWellFormed||shown.some(m=>split(m.start)||split(m.end))){view.hidden=true;$('#regex-highlight-note').textContent='A source or match boundary contains split UTF-16 surrogates. Use the exact JSON values or try u/v mode; no source highlight is shown.';return;}
  view.hidden=false;let end=Math.min(20000,source.length);if(split(end))end--;
  let cursor=0,painted=0;
  for(const match of shown){
   if(match.start>end||(match.start===end&&match.end>match.start))break;
   view.append(document.createTextNode(source.slice(cursor,match.start)));
   const mark=document.createElement(match.start===match.end?'span':'mark');
   if(match.start===match.end){mark.className='regex-zero';mark.textContent='│';mark.setAttribute('aria-label',`Zero-width match at ${match.start}`);}
   else mark.textContent=source.slice(match.start,Math.min(match.end,end));
   view.append(mark);painted++;cursor=Math.min(match.end,end);if(match.end>end)break;
  }
  view.append(document.createTextNode(source.slice(cursor,end)));
  $('#regex-highlight-note').textContent=`Source preview: ${end} of ${source.length} UTF-16 code units; ${painted} of ${data.matchesRecorded} recorded matches highlighted. At most 100 matches are highlighted. Vertical markers show zero-width matches and are not source text.`;
 }
 function render(){
  const data=current.report;results.hidden=false;report.value=current.json;
  $('[data-copy="regex-report"]').disabled=false;$('#regex-report-download').disabled=false;
  $('#regex-count-matches').textContent=String(data.matchesRecorded)+(data.matchesLimited?'+':'');
  $('#regex-count-captures').textContent=data.captureCount===null?'—':String(data.captureCount);
  $('#regex-count-input').textContent=String(data.requested.input.length);
  $('#regex-normalized').textContent=preview('/'+data.regex.source+'/'+data.regex.flags,320);
  $('#regex-limit-note').hidden=!data.matchesLimited;$('#regex-limit-note').textContent=data.matchesLimited?data.replacement.message:'';
  highlight(data);
  const fragment=document.createDocumentFragment();
  for(const match of data.matches.slice(0,100)){
   const tr=document.createElement('tr');
   const captures=match.captures.slice(0,10).map((v,i)=>'$'+(i+1)+' = '+(v===null?'Unmatched':preview(JSON.stringify(v),100))+(match.indices?' · '+JSON.stringify(match.indices.captures[i]):'')).join('\n')+(match.captures.length>10?'\n… More captures in JSON.':'');
   const named=Object.entries(match.groups??{}).slice(0,10).map(([name,value])=>preview(name,60)+' = '+(value===null?'Unmatched':preview(JSON.stringify(value),100))+(match.indices?.groups?' · '+JSON.stringify(match.indices.groups[name]):'')).join('\n');
   for(const value of [match.number,match.start,match.end,preview(JSON.stringify(match.value)),preview(captures||'None',600),preview(named||'None',600)]){const td=document.createElement('td');td.textContent=String(value);tr.append(td);}
   fragment.append(tr);
  }
  $('#regex-rows').replaceChildren(fragment);$('#regex-match-note').textContent=`Showing ${Math.min(100,data.matchesRecorded)} of ${data.matchesRecorded} recorded matches. Long values and group lists are abbreviated here. JSON retains every recorded value, with null for unmatched groups. Ranges use UTF-16 start/end offsets; end is exclusive.`;
  const change=data.replacement,exportable=change.complete&&change.wellFormed;
  replacement.value=exportable?change.text:'';replacementExact.textContent=exportable?change.text:'';
  $('[data-copy="regex-replacement-copy"]').disabled=!exportable||change.text==='';$('#regex-replacement-download').disabled=!exportable;
  $('#regex-replacement-note').textContent=change.message+' The text editor displays CR/CRLF as LF; JSON and available Copy/TXT exports preserve the exact result.';
  $('#regex-replacement-quoted').textContent=change.text===null?'No replacement result.':'Quoted preview (first 300 display code points): '+preview(JSON.stringify(change.text),300);
  $('#regex-status').textContent=`${data.matchesRecorded}${data.matchesLimited?'+':''} matches recorded · ${data.matchesLimited?'match limit reached':'complete search'} · ${change.complete?'replacement calculated':'replacement unavailable'}.`;
 }
 async function run(){
  reset('Starting local test…');const version=revision;busy(true);
  try{
   job=startRegexJob(Object.fromEntries(Object.entries(fields).map(([key,field])=>[key,field.value])),{onReady:()=>{if(version===revision)$('#regex-status').textContent='Testing the pattern · 2 second limit…';}});
   const value=await job.promise;if(version!==revision)return;job=null;current=value;render();
  }catch(error){if(version!==revision)return;job=null;current=null;showError('#regex-error',error);$('#regex-status').textContent='No current result. Change the pattern or input and test again.';}
  finally{if(version===revision)busy(false);}
 }
 for(const field of Object.values(fields))field.addEventListener('input',()=>reset());
 window.addEventListener('pagehide',()=>{if(job)reset('Test stopped because the page was left. Run again when ready.');});
 document.addEventListener('visibilitychange',()=>{if(document.hidden&&job)reset('Test stopped because the page was hidden. Run again when ready.');});
 runButton.addEventListener('click',run);stopButton.addEventListener('click',()=>reset('Test stopped. No pending result will be used.'));
 $('#regex-clear').addEventListener('click',()=>{fields.input.value='';reset('Test text cleared. Choose a pattern and test again.');fields.input.focus();});
 for(const button of document.querySelectorAll('[data-regex-example]'))button.addEventListener('click',()=>{const example=EXAMPLES[button.dataset.regexExample];for(const [key,value] of Object.entries(example))fields[key].value=value;run();});
 $('#regex-report-download').addEventListener('click',()=>{if(current)download(current.json,'parsecove-regex-report.json','application/json;charset=utf-8');});
 $('#regex-replacement-download').addEventListener('click',()=>{const change=current?.report.replacement;if(change?.complete&&change.wellFormed)download(change.text,'parsecove-regex-replacement.txt','text/plain;charset=utf-8');});
 for(const control of [...Object.values(fields),runButton,$('#regex-clear'),...document.querySelectorAll('[data-regex-example]')])control.disabled=false;
 run();
}
