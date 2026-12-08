const $=selector=>document.querySelector(selector),slug=document.body.dataset.embedTool;
const color=slug==='hex-to-rgba',clamp=slug==='css-clamp-generator',time=slug==='unix-timestamp-converter',rgb=slug==='hex-to-rgb',base64=slug==='base64',url=slug==='url-encode-decode',codec=base64||url;
const core=url?await import('./encoding-core.js'):rgb?await import('./conversion-core.js'):clamp?await import('./clamp-core.js'):color?await import('./rgba-core.js'):await import('./core.js');
const input=$('#embed-input'),output=$('#embed-output'),buttons=[...document.querySelectorAll('[data-embed-copy]')];
let revision=0,timeMode='timestamp',textMode='encode',rgbResult=null;
const timeDrafts={timestamp:'1700000000',date:'2023-11-14T22:13:20Z'};
const textDrafts=base64?{encode:'Hello, world!',decode:'SGVsbG8sIHdvcmxkIQ=='}:{encode:'tea & cake + coffee',decode:'tea%20%26%20cake%20%2B%20coffee'};
function clear(){revision++;output.value='';rgbResult=null;if(time){$('#embed-seconds-output').value='';$('#embed-ms-output').value='';}if(color)$('#embed-alpha-note').textContent='4- and 8-digit HEX supply their own alpha.';if(color||rgb){$('#embed-hex-output').value='';$('#embed-fill').style.backgroundColor='transparent';}if(clamp){$('#embed-reference').textContent='';$('#embed-container-note').hidden=true;}buttons.forEach(b=>b.disabled=true);$('#embed-error').hidden=true;$('#embed-error').textContent='';$('#embed-status').textContent='';}
function run(){
 clear();if(color)$('#embed-alpha').disabled=false;
 if(time){
  const date=timeMode==='date';$('#embed-time-unit').disabled=date;
  $('#embed-input-label').textContent=date?'ISO date with timezone':'Unix timestamp';input.inputMode=date?'text':'numeric';
  $('#embed-time-input-note').textContent=date?'Use a four-digit year and Z or an explicit offset, for example 2023-11-14T17:13:20-05:00. Up to three fractional second digits are supported.':'Enter whole seconds or milliseconds, including negative values. The selected unit is used without auto-detection.';
 }
 if(rgb){const reverse=$('#embed-color-mode').value==='rgb';$('#embed-hex-field').hidden=reverse;$('#embed-rgb-fields').hidden=!reverse;}
 if(codec){
  const decoding=textMode==='decode';$('#embed-input-label').textContent=decoding?(base64?'Base64 text to decode':'Percent-encoded text'):'Text to encode';$('#embed-output-label').textContent=decoding?'Decoded text':'Encoded text';
  if(base64){$('#embed-padding-field').hidden=decoding;$('#embed-padding').disabled=decoding;}
 }
 if(!clamp&&!codec&&!(rgb&&$('#embed-color-mode').value==='rgb')&&!input.value.trim()){ $('#embed-status').textContent='Enter a value to convert.';return; }
 try{
  if(codec){
   if(input.value.length>64000)throw Error('Use no more than 64,000 UTF-16 code units in this embed.');
   output.value=url?core.urlTransform(input.value,{operation:textMode,context:$('#embed-context').value}):textMode==='encode'?core.encodeText(input.value,$('#embed-alphabet').value,$('#embed-padding').checked):core.decodeText(input.value,$('#embed-alphabet').value);
   $('#embed-status').textContent=output.value.length?`${output.value.length.toLocaleString()} UTF-16 code units · ${new TextEncoder().encode(output.value).length.toLocaleString()} UTF-8 bytes · ${textMode==='decode'?'one layer decoded':'encoded'}.`:'Valid empty result.';
  }else if(rgb){
   rgbResult=$('#embed-color-mode').value==='hex'?core.hexColor(input.value):core.rgbColor($('#embed-red').value,$('#embed-green').value,$('#embed-blue').value,$('#embed-rgb-alpha').value);
   output.value=rgbResult.rgb;$('#embed-hex-output').value=rgbResult.hex;$('#embed-fill').style.backgroundColor=rgbResult.rgb;
   $('#embed-status').textContent=rgbResult.quantized?'Alpha rounded to the nearest byte. RGB output and preview use that value.':rgbResult.hasAlpha?`Alpha byte ${rgbResult.alphaByte}/255. Displayed RGBA is rounded to six decimal places.`:'Opaque RGB color.';
  }else if(time){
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
  buttons.forEach(b=>b.disabled=codec&&!output.value.length);
 }catch(error){$('#embed-error').textContent=error.message;$('#embed-error').hidden=false;}
}
document.querySelectorAll('input:not([readonly]),textarea:not([readonly]),select').forEach(el=>{el.disabled=false;el.addEventListener(el.matches('select,input[type=checkbox]')?'change':'input',()=>{
 if(time&&el.id==='embed-time-mode'){timeDrafts[timeMode]=input.value;timeMode=el.value;input.value=timeDrafts[timeMode];}
 if(codec&&el.id==='embed-operation'){textDrafts[textMode]=input.value;textMode=el.value;input.value=textDrafts[textMode];}
 if(rgb&&el.id==='embed-color-mode'&&rgbResult){
  if(el.value==='hex')input.value=rgbResult.hex;
  else{for(const [field,key] of [['red','r'],['green','g'],['blue','b']])$('#embed-'+field).value=rgbResult[key];$('#embed-rgb-alpha').value=rgbResult.hasAlpha?rgbResult.alpha:'';}
 }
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
