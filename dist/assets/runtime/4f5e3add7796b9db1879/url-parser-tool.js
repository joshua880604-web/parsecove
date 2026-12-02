import {parseWebURL,serializeURLResult} from './url-parser-core.js';

const EXAMPLES={
 basic:{input:'https://example.com:8443/a%20b?tag=one&tag=two&empty=&flag&plus=a+b&literal=a%2Bb#part',base:''},
 relative:{input:'../report?tag=one&tag=two#part',base:'https://example.com/app/pages/index.html'},
 unicode:{input:'HTTPS://bücher.example:443/a/../café?q=café#résumé',base:''},
 malformed:{input:'https://example.com/?valid=a%2Bb&bad=%FF&broken=%GG&%ZZ=name',base:''},
};
export function initURLParser({$,showError,download}){
 const input=$('#url-parser-input'),base=$('#url-parser-base'),mode=$('#url-parser-query-mode');
 const scope=$('#url-parser-export-scope'),result=$('#url-parser-result'),output=$('#url-parser-output');
 const copyButtons=[...result.querySelectorAll('[data-copy]')];let current=null;
 function clearResult(message='Input or context changed. Parse again to inspect the current value.'){
  current=null;result.hidden=true;output.value='';$('#url-parser-normalized').value='';$('#url-parser-query-raw').value='';
  $('#url-parser-rows').replaceChildren();copyButtons.forEach(b=>{b.disabled=true;});
  for(const field of result.querySelectorAll('.url-parser-components input'))field.value='';
  $('#url-parser-download').disabled=true;scope.disabled=true;$('#url-parser-status').textContent=message;showError('#url-parser-error',null);
 }
 function exportJSON(){
  if(!current)return;
  output.value=serializeURLResult(current,scope.value);
  $('[data-copy="url-parser-output"]').disabled=false;$('#url-parser-download').disabled=false;
 }
 function render(){
  const query=current.query;result.hidden=false;$('#url-parser-normalized').value=current.normalizedURL;
  $('[data-copy="url-parser-normalized"]').disabled=false;
  $('#url-parser-resolution').textContent=current.baseUsed?'Relative reference resolved against the explicit base: '+current.baseUsed:'Absolute URL. '+(base.value?'The entered base was not used.':'No base URL was used.');
  $('#url-parser-userinfo').hidden=!(current.components.username||current.components.password);
  for(const [key,value] of Object.entries(current.components)){
   $('#url-part-'+key).value=value;$('[data-copy="url-part-'+key+'"]').disabled=!value;
  }
  $('#url-parser-query-raw').value=query.serializedQuery??'';
  $('#url-parser-query-note').textContent=(query.serializedQuery===null?'No query marker is present.':query.serializedQuery===''?'An empty query marker is present, with no parameters.':'Encoded fields below come from this resolved query, before the selected decoding step.')+(query.emptySegments?` ${query.emptySegments} empty & segment(s) remain in the query and do not form pairs.`:'');
  $('#url-parser-pair-count').textContent=`${query.pairs.length} pairs · ${query.duplicateNames.length} repeated names`;
  $('#url-parser-query-issues').hidden=!query.decodingErrors;
  $('#url-parser-query-issues').textContent=query.decodingErrors?`${query.decodingErrors} query field(s) could not be decoded strictly. Encoded text is retained; failed decoded values are null in JSON.`:'';
  $('#url-parser-duplicates').textContent=query.duplicateNames.length?'Repeated decoded names: '+query.duplicateNames.slice(0,12).map(d=>JSON.stringify(d.name)+' × '+d.count).join(', ')+(query.duplicateNames.length>12?' … Full list is in complete-details JSON.':''):'No repeated decoded names.';
  const fragment=document.createDocumentFragment();let abbreviated=false;
  function cell(value){
   const td=document.createElement('td'),code=document.createElement('code');
   const text=String(value),points=Array.from(text);if(points.length>180)abbreviated=true;
   code.textContent=points.length>180?points.slice(0,180).join('')+'…':text;td.append(code);return td;
  }
  for(const pair of query.pairs){
   const tr=document.createElement('tr');if(pair.errors.length)tr.className='url-query-issue';
   tr.append(cell(pair.position),cell(JSON.stringify(pair.encodedName)),cell(JSON.stringify(pair.encodedValue)),cell(pair.name===null?'Decode error':JSON.stringify(pair.name)),cell(pair.value===null?'Decode error':JSON.stringify(pair.value)),cell(pair.hasEquals?'Present':'Absent'));
   fragment.append(tr);
  }
  $('#url-parser-rows').replaceChildren(fragment);$('#url-parser-no-pairs').hidden=!!query.pairs.length;
  $('#url-parser-preview-note').hidden=!abbreviated;scope.disabled=false;exportJSON();
  $('#url-parser-status').textContent=`${current.inputType==='absolute'?'Absolute URL parsed':'Relative URL resolved'} · ${query.pairs.length} query pairs · ${query.decodingErrors} decoding issues.`;
 }
 function parse(){
  clearResult('Parsing the current input…');
  try{current=parseWebURL(input.value,{base:base.value,plusAsSpace:mode.value==='form'});render();}
  catch(error){clearResult('No current parsed URL. Correct the input and parse again.');showError('#url-parser-error',error);}
 }
 for(const field of [input,base])field.addEventListener('input',()=>clearResult());
 mode.addEventListener('change',()=>clearResult());scope.addEventListener('change',exportJSON);
 $('#url-parser-run').addEventListener('click',parse);
 $('#url-parser-clear').addEventListener('click',()=>{input.value='';base.value='';clearResult('Enter a URL or load a complete example.');input.focus();});
 for(const button of document.querySelectorAll('[data-url-parser-example]'))button.addEventListener('click',()=>{
  const example=EXAMPLES[button.dataset.urlParserExample];input.value=example.input;base.value=example.base;mode.value='form';parse();
 });
 $('#url-parser-download').addEventListener('click',()=>{if(current)download(output.value,'parsecove-'+(scope.value==='pairs'?'query-pairs':'url-details')+'.json','application/json;charset=utf-8');});
 for(const field of [input,base,mode,$('#url-parser-run'),$('#url-parser-clear'),...document.querySelectorAll('[data-url-parser-example]')])field.disabled=false;
 parse();
}
