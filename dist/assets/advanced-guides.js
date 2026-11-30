export async function initAdvancedGuide(kind){
 const $=s=>document.querySelector(s),data=JSON.parse($('#advanced-guide-data').textContent),select=$('#advanced-guide-case');
 if(kind==='regex'){
  const {startRegexJob}=await import('./regex-runner.js');let active=null,revision=0;
  async function render(){
   const version=++revision;active?.cancel();active=null;
   const example=data.cases.find(c=>c.id===select.value)||data.cases[0];
   for(const key of ['pattern','flags','input','template'])$('#regex-guide-'+key).value=example[key==='template'?'replacement':key];
   for(const key of ['matches','output']){$('#regex-guide-'+key).value='';$('[data-copy="regex-guide-'+key+'"]').disabled=true;}
   $('#regex-guide-error').hidden=true;$('#regex-guide-error').textContent='';$('#regex-guide-status').textContent='Checking the complete example locally…';
   try{
    active=startRegexJob({pattern:example.pattern,flags:example.flags,input:example.input,replacement:example.replacement});
    const {report}=await active.promise;if(version!==revision)return;active=null;
    $('#regex-guide-matches').value=JSON.stringify(report.matches,null,2);
    $('#regex-guide-output').value=report.replacement.text??'';
    $('[data-copy="regex-guide-matches"]').disabled=false;$('[data-copy="regex-guide-output"]').disabled=!report.replacement.text;
    $('#regex-guide-status').textContent=`${report.matchesRecorded} matches · ${report.regex.flags||'no flags'} · exact strings and UTF-16 offsets recorded.`;
   }catch(error){if(version!==revision)return;active=null;$('#regex-guide-status').textContent='Live check unavailable. The complete worked examples remain readable.';$('#regex-guide-error').textContent=error.message;$('#regex-guide-error').hidden=false;}
  }
  const cancel=()=>{if(active){revision++;active.cancel();active=null;$('#regex-guide-status').textContent='Live check stopped. Select an example to check again.';}};
  window.addEventListener('pagehide',cancel);document.addEventListener('visibilitychange',()=>{if(document.hidden)cancel();});
  select.addEventListener('change',render);select.disabled=false;await render();
 }else if(kind==='bytes'){
  const [{textBytes,hexBytes,hexString,utf8Text},{binaryString,binaryBytes}]=await Promise.all([import('./conversion-core.js'),import('./binary-core.js')]);
  function render(){
   const example=data.cases.find(c=>c.id===select.value)||data.cases[0];$('#bytes-guide-source').value=example.source;
   $('#bytes-guide-source-note').textContent=example.kind==='json-text'?'Source format: complete JSON string representing Unicode text.':'Source format: complete HEX bytes. No character encoding is assumed.';
   const bytes=example.kind==='json-text'?textBytes(JSON.parse(example.source)):hexBytes(example.source);
   const binary=binaryString(bytes),hex=hexString(bytes,true,true),base64=btoa(Array.from(bytes,b=>String.fromCharCode(b)).join('')),url=base64.replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,'');
   for(const [key,value] of [['hex',hex],['binary',binary],['base64',base64],['base64url',url]])$('#bytes-guide-'+key).value=value;
   const equal=other=>other.length===bytes.length&&other.every((b,index)=>b===bytes[index]);
   const restored=Uint8Array.from(atob(base64),c=>c.charCodeAt(0));
   $('#bytes-guide-count-bytes').textContent=String(bytes.length);
   try{
    const text=utf8Text(bytes);$('#bytes-guide-decoded').value=JSON.stringify(text);$('[data-copy="bytes-guide-decoded"]').disabled=false;
    $('#bytes-guide-count-units').textContent=String(text.length);$('#bytes-guide-count-points').textContent=String(Array.from(text).length);
    $('#bytes-guide-error').hidden=true;$('#bytes-guide-error').textContent='';
   }catch{
    $('#bytes-guide-decoded').value='';$('[data-copy="bytes-guide-decoded"]').disabled=true;
    $('#bytes-guide-count-units').textContent='—';$('#bytes-guide-count-points').textContent='—';
    $('#bytes-guide-error').textContent='Complete bytes, but invalid UTF-8. No replacement text is produced; the byte representations remain available.';$('#bytes-guide-error').hidden=false;
   }
   const same=equal(binaryBytes(binary))&&equal(hexBytes(hex))&&equal(restored);
   $('#bytes-guide-status').textContent=`${bytes.length} bytes · ${bytes.length*8} bits · ${same?'identical binary, HEX and Base64 round trips':'byte mismatch; review the example'}.`;
  }
  select.addEventListener('change',render);select.disabled=false;render();
 }
}
