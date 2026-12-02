import {encodeText,timestamp} from './core.js';

export const QUICK_MODES=Object.freeze({
 base64:{source:'Hello, developer.',input:'UTF-8 text',result:'Base64 result',action:'Encode text',href:'/base64/',link:'Open Base64 tool'},
 json:{source:'{"user":"Ada","id":9007199254740993}',input:'JSON document',result:'Formatted JSON',action:'Format JSON',href:'/json-minify/',link:'Open JSON tool'},
 timestamp:{source:'1700000000',input:'Unix seconds',result:'UTC date',action:'Convert timestamp',href:'/unix-timestamp-converter/',link:'Open timestamp tool'}
});
export async function quickConvert(mode,source){
 if(!Object.hasOwn(QUICK_MODES,mode))throw Error('Choose Base64, JSON or Timestamp.');
 if(typeof source!=='string'||source.length>8000)throw Error('Use up to 8,000 characters here. Open the full tool for larger inputs.');
 if(mode==='base64')return encodeText(source);
 if(mode==='timestamp')return timestamp(source,'seconds').iso;
 const {transformJson}=await import('./json-document.js');
 return transformJson(source,{mode:'format',indent:2}).output;
}

export function initHomeDemo(){
 const $=id=>document.getElementById(id),input=$('quick-input'),output=$('quick-output'),run=$('quick-run'),copy=$('quick-copy'),error=$('quick-error'),status=$('quick-status');
 const buttons=[...document.querySelectorAll('[data-quick-mode]')];
 const sources=Object.fromEntries(Object.entries(QUICK_MODES).map(([key,value])=>[key,value.source]));
 let mode='base64',revision=0;
 function invalidate(){revision++;sources[mode]=input.value;output.textContent='';copy.disabled=true;error.hidden=true;error.textContent='';run.disabled=false;status.textContent='Input changed. Convert to update the result.';}
 async function convert(){
  const ticket=++revision,current=mode,source=input.value;run.disabled=true;copy.disabled=true;output.textContent='';error.hidden=true;error.textContent='';status.textContent='Converting.';
  try{const value=await quickConvert(current,source);if(ticket!==revision)return;output.textContent=value;copy.disabled=!value;status.textContent='Conversion complete.';}
  catch(e){if(ticket!==revision)return;error.hidden=false;error.textContent=e.message;status.textContent='Check the input and try again.';}
  finally{if(ticket===revision)run.disabled=false;}
 }
 function select(next){
  if(next===mode)return;sources[mode]=input.value;revision++;mode=next;input.value=sources[mode];
  const config=QUICK_MODES[mode];$('quick-input-label').textContent=config.input;$('quick-result-label').textContent=config.result;run.textContent=config.action;
  const link=$('quick-full-tool');link.href=config.href;link.textContent=config.link;
  buttons.forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.quickMode===mode)));convert();
 }
 buttons.forEach(button=>{button.disabled=false;button.onclick=()=>select(button.dataset.quickMode);});
 input.disabled=false;input.oninput=invalidate;run.disabled=false;copy.disabled=false;
 $('quick-example').disabled=false;$('quick-example').onclick=()=>{input.value=QUICK_MODES[mode].source;sources[mode]=input.value;convert();};
 $('quick-form').onsubmit=event=>{event.preventDefault();sources[mode]=input.value;convert();};
}
