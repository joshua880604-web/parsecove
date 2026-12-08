export function initCsvWorkspace({$,$$,getMode,convert,hasResult}){
 function reveal(element){
  if(!element)return;
  for(let ancestor=element.parentElement;ancestor;ancestor=ancestor.parentElement)if(ancestor.tagName==='DETAILS')ancestor.open=true;
  element.focus({preventScroll:true});element.scrollIntoView({block:'start',behavior:'auto'});
 }
 function target(kind){
  if(kind==='input')return $('#data-input');
  if(kind==='result')return $('#data-output-label');
  if(getMode()==='reverse')return $('#json-csv-mode');
  $('#csv-columns-wrap').open=true;return $('#csv-columns-load');
 }
 $$('[data-csv-jump]').forEach(link=>link.onclick=event=>{event.preventDefault();reveal(target(link.dataset.csvJump));});
 $$('[data-csv-apply]').forEach(button=>{
  button.onclick=()=>{convert();reveal(hasResult()?$('#data-output-label'):$('#data-error'));};
  button.disabled=false;
 });
 const allowed=new Set(['csv-column-example','json-csv-example','json-csv-expand-example']);
 $$('[data-load-csv-example]').forEach(button=>{
  if(!allowed.has(button.dataset.loadCsvExample))return;
  button.onclick=()=>{$('#'+button.dataset.loadCsvExample).click();reveal(hasResult()?$('#data-output-label'):$('#data-error'));};
  button.disabled=false;
 });
}
