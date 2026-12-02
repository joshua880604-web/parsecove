const $=selector=>document.querySelector(selector),slug=document.body.dataset.embedTool;
const color=slug==='hex-to-rgba',clamp=slug==='css-clamp-generator',time=slug==='unix-timestamp-converter';
const core=clamp?await import('./clamp-core.js'):color?await import('./rgba-core.js'):await import('./core.js');
const input=$('#embed-input'),output=$('#embed-output'),buttons=[...document.querySelectorAll('[data-embed-copy]')];
let revision=0,timeMode='timestamp';
const timeDrafts={timestamp:'1700000000',date:'2023-11-14T22:13:20Z'};
function clear(){revision++;output.value='';if(time){$('#embed-seconds-output').value='';$('#embed-ms-output').value='';}if(color){$('#embed-alpha-note').textContent='4- and 8-digit HEX supply their own alpha.';$('#embed-hex-output').value='';$('#embed-fill').style.backgroundColor='transparent';}if(clamp){$('#embed-reference').textContent='';$('#embed-container-note').hidden=true;}buttons.forEach(b=>b.disabled=true);$('#embed-error').hidden=true;$('#embed-error').textContent='';$('#embed-status').textContent='';}
function run(){
 clear();if(color)$('#embed-alpha').disabled=false;
 if(time){
  const date=timeMode==='date';$('#embed-time-unit').disabled=date;
  $('#embed-input-label').textContent=date?'ISO date with timezone':'Unix timestamp';input.inputMode=date?'text':'numeric';
  $('#embed-time-input-note').textContent=date?'Use a four-digit year and Z or an explicit offset, for example 2023-11-14T17:13:20-05:00. Up to three fractional second digits are supported.':'Enter whole seconds or milliseconds, including negative values. The selected unit is used without auto-detection.';
 }
 if(!clamp&&!input.value.trim()){ $('#embed-status').textContent='Enter a value to convert.';return; }
 try{
  if(time){
   if(input.value.length>100||(timeMode==='timestamp'&&input.value.trim().length>64))throw Error('Keep date input to 100 characters and timestamp input to 64.');
   const result=timeMode==='date'?core.fromISO(input.value):core.timestamp(input.value,$('#embed-time-unit').value);
   output.value=result.iso;$('#embed-seconds-output').value=result.seconds;$('#embed-ms-output').value=result.ms;
   $('#embed-status').textContent=timeMode==='date'?'Converted the timezone-explicit date to one instant. Results are shown in UTC.':`Timestamp interpreted as ${result.unit}. Results are shown in UTC.`;
  }else if(clamp){
   const result=core.generateClamp({start:input.value,end:$('#embed-clamp-end').value,minWidth:$('#embed-min-width').value,maxWidth:$('#embed-max-width').value,root:$('#embed-root').value,inputUnit:$('#embed-input-unit').value,outputUnit:$('#embed-output-unit').value,widthUnit:$('#embed-width-unit').value});
   output.value=result.css;
   const widths=[result.minWidth,(result.minWidth+result.maxWidth)/2,result.maxWidth];
   $('#embed-reference').textContent=`At a ${result.root}px reference root: `+widths.map(w=>`${w}px width gives ${core.cssNumber(core.evaluateClamp(result,w))}px`).join('; ')+'. These are calculated reference checks, not measurements of the host page.';
   $('#embed-container-note').hidden=result.widthUnit!=='cqw';
   $('#embed-status').textContent=`CSS ready. Apply it in your own layout using ${result.widthUnit==='cqw'?'an eligible container':'viewport width'}. Check text resizing in that layout.`;
  }else if(color){
   const embedded=/^#?(?:[a-f\d]{4}|[a-f\d]{8})$/i.test(input.value.trim());$('#embed-alpha').disabled=embedded;
   if(!embedded&&$('#embed-alpha').validity.badInput)throw Error('Enter a decimal opacity from 0 to 1.');
   const result=core.rgbaFromHex(input.value,$('#embed-alpha').value);output.value=result.rgba;$('#embed-hex-output').value=result.hex;$('#embed-fill').style.backgroundColor=result.rgba;
   $('#embed-alpha-note').textContent=embedded?'The HEX value supplies alpha; the separate opacity is ignored.':'Opacity applies to this 3- or 6-digit HEX color.';
   $('#embed-status').textContent=result.embeddedAlpha?`HEX alpha: ${result.alphaByte}/255. Embedded alpha is displayed to six decimal places.`:result.quantized?'RGBA keeps the chosen opacity. HEX rounds to the nearest alpha byte.':'RGBA and HEX use the same opacity.';
  }else{
   const direction=slug==='rem-to-px'?'rem':'px',unit=direction==='px'?'rem':'px';
   const result=core.convertUnits(input.value,$('#embed-root').value,direction,$('#embed-precision').value);
   output.value=result.map(row=>row.output+unit).join('\n');$('#embed-status').textContent=`${result.length} ${result.length===1?'value':'values'} · root ${$('#embed-root').value}px.`;
  }
  buttons.forEach(b=>b.disabled=false);
 }catch(error){$('#embed-error').textContent=error.message;$('#embed-error').hidden=false;}
}
document.querySelectorAll('input:not([readonly]),textarea:not([readonly]),select').forEach(el=>{el.disabled=false;el.addEventListener(el.tagName==='SELECT'?'change':'input',()=>{
 if(time&&el.id==='embed-time-mode'){timeDrafts[timeMode]=input.value;timeMode=el.value;input.value=timeDrafts[timeMode];}
 run();
});});
if(time){$('#embed-time-now').disabled=false;$('#embed-time-now').addEventListener('click',()=>{
 const ms=Date.now();input.value=timeMode==='date'?new Date(ms).toISOString():String($('#embed-time-unit').value==='seconds'?Math.floor(ms/1000):ms);run();
});}
buttons.forEach(button=>button.addEventListener('click',async()=>{
 const field=$('#'+button.dataset.embedCopy),ticket=revision;if(!field.value)return;
 try{await navigator.clipboard.writeText(field.value);if(ticket===revision)$('#embed-status').textContent='Copied to clipboard.';}
 catch{if(ticket===revision){field.focus();field.select();$('#embed-status').textContent='Clipboard unavailable. The result is selected; copy it manually.';}}
}));
run();
