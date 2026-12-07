export function createCsvColumnControls({$,inspect,getSource,getOptions,invalidate}){
 let config=null;
 const status=message=>$('#csv-columns-status').textContent=message;
 function error(value){$('#csv-columns-error').hidden=!value;$('#csv-columns-error').textContent=value?.message??'';}
 function clear(){config=null;$('#csv-columns-rows').replaceChildren();$('#csv-columns-table-wrap').hidden=true;error(null);status('All source columns use default types. Empty cells follow the global policy. Load columns to set individual rules.');}
 function render(samples=[]){
  const body=$('#csv-columns-rows');body.replaceChildren();
  config.columns.forEach((column,index)=>{
   const row=document.createElement('tr');row.dataset.csvColumn=String(index+1);
   const keep=document.createElement('input');keep.type='checkbox';keep.checked=column.include;keep.dataset.columnRule='include';keep.setAttribute('aria-label',`Keep source column ${index+1}`);
   const include=document.createElement('td');include.append(keep);row.append(include);
   const source=document.createElement('th');source.scope='row';source.textContent=`${index+1}. ${(config.signature.headers?.[index]??'Array position '+index).slice(0,120)}`;
   const sample=document.createElement('small');sample.className='csv-column-sample';sample.textContent=samples[index]||'(empty first data cell / no data rows)';source.append(sample);row.append(source);
   const target=document.createElement('input');target.type='text';target.maxLength=4096;target.value=column.target;target.dataset.columnRule='target';target.setAttribute('aria-label',`Target for source column ${index+1}`);target.disabled=!config.signature.headers||!column.include;
   const cell=document.createElement('td');cell.append(target);row.append(cell);
   const fields={type:[['default','Default (inference switch)'],['string','String'],['number','Number (checked)'],['boolean','Boolean (true / false)'],['json','JSON value (strict)']],empty:[['default','Global policy'],['string','Empty string'],['null','JSON null'],['error','Require a value']]};
   for(const [key,options] of Object.entries(fields)){
    const select=document.createElement('select');select.dataset.columnRule=key;select.setAttribute('aria-label',`${key==='type'?'Value type':'Empty cell policy'} for source column ${index+1}`);select.disabled=!column.include;
    for(const [value,label] of options){const option=document.createElement('option');option.value=value;option.textContent=label;select.append(option);}select.value=column[key];
    select.onchange=()=>{column[key]=select.value;invalidate();error(null);status('Column rules changed. Convert again to validate all records and generate a current result.');};
    const td=document.createElement('td');td.append(select);row.append(td);
   }
   target.oninput=()=>{column.target=target.value;invalidate();error(null);status('Target changed. Convert checks target conflicts and current CSV headers.');};
   keep.onchange=()=>{column.include=keep.checked;target.disabled=!config.signature.headers||!column.include;for(const select of row.querySelectorAll('select'))select.disabled=!column.include;invalidate();error(null);status('Column selection changed. Convert again to apply it.');};
   body.append(row);
  });
  $('#csv-columns-table-wrap').hidden=false;status(`${config.columns.length} source columns loaded. First-row samples are previews only. Convert verifies the current header names/count before applying these rules.`);
 }
 function load(custom=null){try{const inspected=inspect(getSource(),getOptions());config={signature:inspected.signature,columns:custom??inspected.columns};render(inspected.samples);error(null);$('#csv-columns-wrap').open=true;invalidate();}catch(e){error(e);}}
 $('#csv-columns-load').onclick=()=>load();$('#csv-columns-reset').onclick=()=>{clear();invalidate();};
 $('#csv-columns-load').disabled=false;$('#csv-columns-reset').disabled=false;clear();
 return {getConfig:()=>config,clear,load};
}
