const $=selector=>document.querySelector(selector),slug=document.body.dataset.embedTool;
const color=slug==='hex-to-rgba',clamp=slug==='css-clamp-generator';
const core=clamp?await import('./clamp-core.js'):color?await import('./rgba-core.js'):await import('./core.js');
const input=$('#embed-input'),output=$('#embed-output'),buttons=[...document.querySelectorAll('[data-embed-copy]')];
let revision=0;
function clear(){revision++;output.value='';if(color){$('#embed-alpha-note').textContent='4- and 8-digit HEX supply their own alpha.';$('#embed-hex-output').value='';$('#embed-fill').style.backgroundColor='transparent';}if(clamp){$('#embed-reference').textContent='';$('#embed-container-note').hidden=true;}buttons.forEach(b=>b.disabled=true);$('#embed-error').hidden=true;$('#embed-error').textContent='';$('#embed-status').textContent='';}
function run(){
 clear();if(color)$('#embed-alpha').disabled=false;
 if(!clamp&&!input.value.trim()){ $('#embed-status').textContent='Enter a value to convert.';return; }
 try{
  if(clamp){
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
document.querySelectorAll('input:not([readonly]),textarea:not([readonly]),select').forEach(el=>{el.disabled=false;el.addEventListener(el.tagName==='SELECT'?'change':'input',run);});
buttons.forEach(button=>button.addEventListener('click',async()=>{
 const field=$('#'+button.dataset.embedCopy),ticket=revision;if(!field.value)return;
 try{await navigator.clipboard.writeText(field.value);if(ticket===revision)$('#embed-status').textContent='Copied to clipboard.';}
 catch{if(ticket===revision){field.focus();field.select();$('#embed-status').textContent='Clipboard unavailable. The result is selected; copy it manually.';}}
}));
run();
