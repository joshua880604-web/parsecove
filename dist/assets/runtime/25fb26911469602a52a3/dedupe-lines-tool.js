import {removeDuplicateLines} from './dedupe-lines-core.js';

const EXAMPLES={
 basic:{text:'pear\napple\npear\nbanana\napple\n'},
 comparison:{text:'Alpha\n alpha \nBETA\nbeta\nAlpha\n',ignoreCase:true,trimComparison:true},
 blanks:{text:'alpha\n\n \nalpha\n\nbeta\n',removeBlank:true},
 jsonl:{text:'{"id":"001","value":1}\n{"id":"001","value":1}\n{"value":1,"id":"001"}\n'},
};
export function initDedupeLines({$,showError,download}){
 const input=$('#dedupe-input'),output=$('#dedupe-output'),exact=$('#dedupe-copy');
 const controls=['keep','case','trim','blank','ending','final'].map(id=>$('#dedupe-'+id));
 const copy=$('[data-copy="dedupe-copy"]'),save=$('#dedupe-download');let current=null;
 function clear(message='Input or options changed. Remove duplicates again for a current result.'){
  current=null;output.value='';exact.textContent='';copy.disabled=true;save.disabled=true;
  $('#dedupe-stats').hidden=true;$('#dedupe-removals').hidden=true;$('#dedupe-rows').replaceChildren();
  $('#dedupe-newline-note').textContent='Run again to create text with the selected output newline policy.';
  $('#dedupe-status').textContent=message;showError('#dedupe-error',null);
 }
 function run(){
  clear('Comparing lines locally…');
  try{
   current=removeDuplicateLines(input.value,{keep:$('#dedupe-keep').value,ignoreCase:$('#dedupe-case').checked,trimComparison:$('#dedupe-trim').checked,removeBlank:$('#dedupe-blank').checked,lineEnding:$('#dedupe-ending').value,finalNewline:$('#dedupe-final').value});
   output.value=current.output;exact.textContent=current.output;
   copy.disabled=save.disabled=current.output.length===0;
   const s=current.stats;$('#dedupe-stats').hidden=false;
   for(const [key,id] of [['inputLines','input'],['outputLines','kept'],['duplicateLines','duplicates'],['blankLinesRemoved','blanks']])$('#dedupe-count-'+id).textContent=String(s[key]);
   $('#dedupe-status').textContent=`${s.inputLines} input lines → ${s.outputLines} kept · ${s.duplicateLines} duplicates removed · ${s.blankLinesRemoved} blank lines removed.`;
   const source=s.sourceLineEndings;
   $('#dedupe-newline-note').textContent=`Source separators: ${source.lf} LF, ${source.crlf} CRLF, ${source.cr} CR. Output: ${current.options.lineEnding.toUpperCase()}, ${s.hasFinalNewline?'a final separator appended':'no final separator appended'}. Clipboard and download use this policy; the editor displays line breaks as LF.`+(s.outputLines===1&&current.output===''?' The result is one empty line without a separator, so its text is empty.':'');
   const fragment=document.createDocumentFragment();
   for(const removal of current.removed.slice(0,100)){
    const tr=document.createElement('tr'),points=Array.from(removal.text),preview=JSON.stringify(points.slice(0,120).join(''))+(points.length>120?' …':'');
    for(const value of [removal.sourceLine,removal.reason==='blank'?'Blank line':`Duplicate of line ${removal.keptLine}`,preview]){
     const td=document.createElement('td');if(value===preview){const code=document.createElement('code');code.textContent=value;td.append(code);}else td.textContent=String(value);tr.append(td);
    }
    fragment.append(tr);
   }
   $('#dedupe-rows').replaceChildren(fragment);$('#dedupe-removals').hidden=current.removed.length===0;
   $('#dedupe-preview-note').textContent=`Showing ${Math.min(100,current.removed.length)} of ${current.removed.length} removed source lines. Text previews stop at 120 code points; the full cleaned output is retained.`;
  }catch(error){clear('No current result. Correct the input or options and run again.');showError('#dedupe-error',error);}
 }
 input.addEventListener('input',()=>clear());for(const control of controls)control.addEventListener('change',()=>clear());
 $('#dedupe-run').addEventListener('click',run);
 $('#dedupe-clear').addEventListener('click',()=>{input.value='';clear('Paste a list or load an example.');input.focus();});
 for(const button of document.querySelectorAll('[data-dedupe-example]'))button.addEventListener('click',()=>{
  const e=EXAMPLES[button.dataset.dedupeExample];input.value=e.text;$('#dedupe-keep').value='first';$('#dedupe-case').checked=!!e.ignoreCase;$('#dedupe-trim').checked=!!e.trimComparison;$('#dedupe-blank').checked=!!e.removeBlank;$('#dedupe-ending').value='lf';$('#dedupe-final').value='preserve';run();
 });
 save.addEventListener('click',()=>{if(current?.output)download(current.output,'parsecove-unique-lines.txt','text/plain;charset=utf-8');});
 for(const el of [input,...controls,$('#dedupe-run'),$('#dedupe-clear'),...document.querySelectorAll('[data-dedupe-example]')])el.disabled=false;
 run();
}
