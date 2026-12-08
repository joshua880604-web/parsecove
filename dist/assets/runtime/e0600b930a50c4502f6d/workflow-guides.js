export async function initWorkflowGuide(kind){
 const $=s=>document.querySelector(s),set=(s,value)=>{$(s).textContent=value;};
 const data=JSON.parse($('#workflow-guide-data').textContent),field=$('#workflow-case');
 let csvToJson;
 if(kind==='records')({csvToJson}=await import('./csv-core.js'));
 function render(){
  const example=data.cases.find(c=>c.id===field.value)||data.cases[0];
  if(kind==='parse'){
   $('#parse-source').value=example.input;set('#parse-note',example.note);
   $('#parse-error').hidden=true;set('#parse-error','');
   try{
    const value=JSON.parse(example.input),type=value===null?'null':Array.isArray(value)?'array':typeof value;
    $('#parse-output').value=JSON.stringify(value,null,2);$('[data-copy="parse-output"]').disabled=false;set('#parse-status',`Parsed successfully · ${type}`);
   }catch(error){
    $('#parse-output').value='';$('[data-copy="parse-output"]').disabled=true;set('#parse-status','Native parsing failed · '+error.name);
    set('#parse-error',error.name+': '+error.message);$('#parse-error').hidden=false;
   }
  }else if(kind==='records'){
   $('#records-error').hidden=true;set('#records-error','');
   try{
    const options={delimiter:',',headers:true,infer:example.infer,skipEmpty:false,indent:2};
    const array=csvToJson(data.csv,options),lines=csvToJson(data.csv,{...options,format:'jsonl'});
    $('#records-array').value=array.output;$('#records-jsonl').value=lines.output;
    set('#records-status',`${array.data.length} data records · ${example.infer?'explicit type inference':'string values'} · ${array.data.length} JSONL record lines`);
    set('#records-note',example.infer?'IDs remain strings; active becomes boolean and quantity becomes numeric. The original note and empty string stay intact.':'Every CSV cell remains a string, including true, 42 and the empty note. Leading-zero IDs and the quoted newline are preserved.');
   }catch(error){
    $('#records-array').value='';$('#records-jsonl').value='';set('#records-status','No current conversion');
    set('#records-error',error.message);$('#records-error').hidden=false;
   }
  }else if(kind==='url'){
   const params=new URLSearchParams([[example.key,example.value]]),query=params.toString();
   const restored=new URLSearchParams(query).get(example.key);
   $('#url-original').value=example.value;$('#url-component').value=encodeURIComponent(example.value);
   $('#url-query').value=query;$('#url-restored').value=restored;
   set('#url-status',restored===example.value?'One query round trip preserves the complete original value.':'The value changed.');
   set('#url-note',example.note);$('#url-inner').hidden=!Object.hasOwn(example,'inner_tag');
   set('#url-inner',Object.hasOwn(example,'inner_tag')?'After parsing the restored inner URL, tag = '+new URL(restored).searchParams.get('tag'):'');
  }
 }
 field.addEventListener('change',render);field.disabled=false;render();
}
