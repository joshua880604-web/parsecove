export async function initEncodingTool(page,{$,$$,text,showError,modes,download}){
 if(page==='uuid-generator'){
  const {generateUuids,generateUuidV7s,formatUuids}=await import('./uuid-core.js');
  const {inspectUuidInput}=await import('./uuid-inspect-core.js');
  const {fromISO}=await import('./core.js');let ids=[],result='';
  const batchControls='[data-copy="uuid-copy"],[data-copy="uuid-first"],#uuid-download';
  function clear(){ids=[];result='';$('#uuid-output').value='';text('#uuid-copy','');text('#uuid-first','');text('#uuid-status','No UUIDs generated yet.');showError('#uuid-error',null);$$(batchControls).forEach(b=>b.disabled=true);$('#uuid-inspect-first').disabled=true;}
  function render(){
   if(!ids.length)return;
   const uppercase=$('#uuid-uppercase').checked,format=$('#uuid-format').value;
   result=formatUuids(ids,{uppercase,format});$('#uuid-output').value=result;text('#uuid-copy',result);text('#uuid-first',uppercase?ids[0].toUpperCase():ids[0].toLowerCase());
   const version=ids[0][14];
   text('#uuid-status',`${ids.length.toLocaleString()} UUID${ids.length===1?'':'s'} · version ${version} · Web Crypto · ${format==='json'?'JSON array':'one per line'}${version==='7'?' · one timestamp per batch; same-millisecond random tails are not ordered':''}`);
   text('#uuid-download',format==='json'?'Download JSON':'Download text');$$(batchControls).forEach(b=>b.disabled=false);$('#uuid-inspect-first').disabled=false;
  }
  function labels(){
   const v7=$('#uuid-version').value==='7',custom=$('#uuid-time-mode').value!=='now';
   $('#uuid-time-options').hidden=!v7;$('#uuid-time-value-field').hidden=!custom;
   text('#uuid-time-label',$('#uuid-time-mode').value==='iso'?'ISO 8601 date with timezone':'Unix milliseconds');
  }
  function run(){clear();try{
   if($('#uuid-version').value==='7'){
    const mode=$('#uuid-time-mode').value;
    const milliseconds=mode==='now'?Date.now():mode==='iso'?fromISO($('#uuid-time-value').value).ms:$('#uuid-time-value').value;
    ids=generateUuidV7s($('#uuid-count').value,{milliseconds});
   }else ids=generateUuids($('#uuid-count').value);
   render();
  }catch(e){showError('#uuid-error',e);}}
  function clearInspection(){text('#uuid-inspect-output','');text('#uuid-inspect-status','');showError('#uuid-inspect-error',null);$('[data-copy="uuid-inspect-output"]').disabled=true;$('#uuid-inspect-download').disabled=true;}
  function inspect(){clearInspection();try{const report=inspectUuidInput($('#uuid-inspect-input').value,{flexible:$('#uuid-flexible').checked});text('#uuid-inspect-output',JSON.stringify(report,null,2)+'\n');text('#uuid-inspect-status',report.records?`${report.total} lines · ${report.valid} valid formats · ${report.invalid} invalid. The complete diagnostic report includes every input line.`:'Recognized UUID format and fields. This does not verify existence, ownership or uniqueness.');$('[data-copy="uuid-inspect-output"]').disabled=false;$('#uuid-inspect-download').disabled=false;}catch(e){showError('#uuid-inspect-error',e);}}
  $$('.uuid-workbench input,.uuid-workbench select,.uuid-workbench button,.uuid-workbench textarea:not([readonly])').forEach(el=>el.disabled=false);
  $('#uuid-generate').onclick=run;$('#uuid-clear').onclick=clear;$('#uuid-count').oninput=clear;
  $('#uuid-format').onchange=render;$('#uuid-uppercase').onchange=render;
  $('#uuid-version').onchange=()=>{clear();labels();};$('#uuid-time-mode').onchange=()=>{clear();labels();};$('#uuid-time-value').oninput=clear;
  $('#uuid-inspect-input').oninput=clearInspection;$('#uuid-inspect-run').onclick=inspect;
  $('#uuid-flexible').onchange=clearInspection;
  $('#uuid-inspect-first').onclick=()=>{$('#uuid-inspect-input').value=ids[0];inspect();};
  $('#uuid-inspect-example').onclick=()=>{$('#uuid-inspect-input').value='017f22e2-79b0-7cc3-98c4-dc0c0c07398f';inspect();};
  $$('[data-uuid-inspect-value]').forEach(button=>button.onclick=()=>{$('#uuid-inspect-input').value=button.dataset.uuidInspectValue;inspect();});
  $('#uuid-inspect-download').onclick=()=>{const value=$('#uuid-inspect-output').textContent;if(value)download(value,'parsecove-uuid-inspection.json','application/json;charset=utf-8');};
  $$('[data-uuid-count]').forEach(b=>b.onclick=()=>{$('#uuid-count').value=b.dataset.uuidCount;run();});
  $('#uuid-download').onclick=()=>{if(ids.length)download(result,$('#uuid-format').value==='json'?'parsecove-uuids.json':'parsecove-uuids.txt',$('#uuid-format').value==='json'?'application/json;charset=utf-8':'text/plain;charset=utf-8');};
  labels();clearInspection();run();return;
 }
 const isHtml=page==='html-encode-decode';
 const core=await import(isHtml?'./html-entities-core.js':'./encoding-core.js');
 let mode='encode',result=null;
 const input=$('#enc-input'),context=$('#enc-context');
 const notes={component:'One parameter or path component. Space uses %20; a literal + stays + when decoded.',uri:'Full URI mode keeps reserved delimiters, including their encoded forms when decoding. It does not validate the address.',form:'One form field value only. A literal + means space while decoding; %2B becomes a literal plus.'};
 function clear(){result=null;$('#enc-output').value='';text('#enc-copy','');text('#enc-status','');showError('#enc-error',null);$$('.encoding-workbench [data-copy],#enc-download,#enc-reuse').forEach(b=>b.disabled=true);}
 function labels(){
  const decoding=mode==='decode';
  text('#enc-run',decoding?'Decode one layer':'Encode text');text('#enc-input-label',decoding?(isHtml?'Text with HTML character references':'Percent-encoded text'):'Plain text to encode');
  text('#enc-output-label',decoding?'DECODED TEXT':'ENCODED TEXT');
  if(isHtml){$('#enc-style-field').hidden=decoding;$('#enc-context-field').hidden=!decoding;text('#enc-context-note',decoding?'Decode character references once in the selected context. Literal markup stays plain text.':$('#enc-style').value==='ascii'?'Encode non-ASCII characters too. Some control characters cannot round-trip through HTML references.':'Encode &, <, >, double quotes and apostrophes. Unicode text stays readable.');}
  else text('#enc-context-note',notes[context.value]);
 }
 function run(){
  clear();try{
   result=isHtml?(mode==='encode'?core.htmlEncode(input.value,$('#enc-style').value):core.htmlDecode(input.value,context.value)):core.urlTransform(input.value,{operation:mode,context:context.value});
   $('#enc-output').value=result;text('#enc-copy',result);
   text('#enc-status',`${result.length.toLocaleString()} UTF-16 code units · ${new TextEncoder().encode(result).length.toLocaleString()} UTF-8 bytes · ${mode==='decode'?'one layer decoded':'encoded'}${result.length?'':' · valid empty text'}`);
   $('[data-copy="enc-copy"]').disabled=!result.length;$('#enc-download').disabled=false;$('#enc-reuse').disabled=false;
  }catch(e){showError('#enc-error',e);}
 }
 $$('.encoding-workbench input,.encoding-workbench select,.encoding-workbench button,.encoding-workbench textarea:not([readonly])').forEach(el=>el.disabled=false);
 modes('#enc-modes',next=>{mode=next;clear();labels();});
 input.oninput=clear;context.onchange=()=>{clear();labels();};if(isHtml)$('#enc-style').onchange=()=>{clear();labels();};
 $('#enc-run').onclick=run;$('#enc-clear').onclick=()=>{input.value='';clear();input.focus();};
 $('#enc-reuse').onclick=()=>{if(result===null)return;input.value=result;clear();input.focus();};
 $('#enc-download').onclick=()=>{if(result!==null)download(result,`parsecove-${isHtml?'html':'url'}-${mode==='decode'?'decoded':'encoded'}.txt`);};
 $$('[data-encoding-example]').forEach(b=>b.onclick=()=>{
  const example=isHtml?{
   markup:{mode:'encode',value:'<p title="Hello">Tom & Ada</p>'},unicode:{mode:'encode',value:'Hello, 世界 👋',style:'ascii'},nested:{mode:'decode',value:'&amp;lt;script&amp;gt;'},context:{mode:'decode',value:'&notit; &copy=1'}
  }:{component:{mode:'encode',context:'component',value:'tea & cake + coffee'},uri:{mode:'encode',context:'uri',value:'https://example.com/a b?q=tea&lang=中文'},form:{mode:'decode',context:'form',value:'a+b%2Bc%26d'},nested:{mode:'decode',context:'component',value:'%2520'}};
  const sample=example[b.dataset.encodingExample];$('#enc-modes [data-mode="'+sample.mode+'"]').click();input.value=sample.value;
  if(isHtml){$('#enc-style').value=sample.style||'essential';context.value='text';}else context.value=sample.context;
  labels();run();
 });
 labels();run();
}
