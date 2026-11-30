export async function initEncodingTool(page,{$,$$,text,showError,modes,download}){
 if(page==='uuid-generator'){
  const {generateUuids,formatUuids}=await import('./uuid-core.js');let ids=[],result='';
  function clear(){ids=[];result='';$('#uuid-output').value='';text('#uuid-copy','');text('#uuid-first','');text('#uuid-status','No UUIDs generated yet.');showError('#uuid-error',null);$$('.uuid-workbench [data-copy],#uuid-download').forEach(b=>b.disabled=true);}
  function render(){
   if(!ids.length)return;
   const uppercase=$('#uuid-uppercase').checked,format=$('#uuid-format').value;
   result=formatUuids(ids,{uppercase,format});$('#uuid-output').value=result;text('#uuid-copy',result);text('#uuid-first',uppercase?ids[0].toUpperCase():ids[0].toLowerCase());
   text('#uuid-status',`${ids.length.toLocaleString()} UUID${ids.length===1?'':'s'} · version 4 · Web Crypto · ${format==='json'?'JSON array':'one per line'}`);
   text('#uuid-download',format==='json'?'Download JSON':'Download text');$$('.uuid-workbench [data-copy],#uuid-download').forEach(b=>b.disabled=false);
  }
  function run(){clear();try{ids=generateUuids($('#uuid-count').value);render();}catch(e){showError('#uuid-error',e);}}
  $$('.uuid-workbench input,.uuid-workbench select,.uuid-workbench button').forEach(el=>el.disabled=false);
  $('#uuid-generate').onclick=run;$('#uuid-clear').onclick=clear;$('#uuid-count').oninput=clear;
  $('#uuid-format').onchange=render;$('#uuid-uppercase').onchange=render;
  $$('[data-uuid-count]').forEach(b=>b.onclick=()=>{$('#uuid-count').value=b.dataset.uuidCount;run();});
  $('#uuid-download').onclick=()=>{if(ids.length)download(result,$('#uuid-format').value==='json'?'parsecove-uuids.json':'parsecove-uuids.txt',$('#uuid-format').value==='json'?'application/json;charset=utf-8':'text/plain;charset=utf-8');};
  run();return;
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
