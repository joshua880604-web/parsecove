import {requireUnicode} from './conversion-core.js';
export const ENCODING_INPUT_LIMIT=250000,ENCODING_OUTPUT_LIMIT=3000000;
export function encodingInput(value){
 const raw=String(value);
 if(raw.length>ENCODING_INPUT_LIMIT)throw Error('Use no more than 250,000 UTF-16 code units of input.');
 return requireUnicode(raw);
}
export function encodingOutput(value){
 if(value.length>ENCODING_OUTPUT_LIMIT)throw Error('The result exceeds the 3,000,000-character output limit.');
 return value;
}
function checkPercent(raw){
 for(let i=0;i<raw.length;i++)if(raw[i]==='%'){
  if(!/^[\da-f]{2}$/i.test(raw.slice(i+1,i+3)))throw Error(`Invalid percent escape at character ${i+1}. Each % needs two hexadecimal digits.`);
  i+=2;
 }
}
export function urlTransform(value,{operation='encode',context='component'}={}){
 const raw=encodingInput(value);
 if(!['encode','decode'].includes(operation)||!['component','uri','form'].includes(context))throw Error('Choose a URL operation and encoding context.');
 if(operation==='encode'){
  return encodingOutput(context==='uri'?encodeURI(raw):context==='form'?new URLSearchParams([['v',raw]]).toString().slice(2):encodeURIComponent(raw));
 }
 checkPercent(raw);
 try{return encodingOutput(context==='uri'?decodeURI(raw):decodeURIComponent(context==='form'?raw.replace(/\+/g,' '):raw));}
 catch(e){if(e instanceof URIError)throw Error('Percent escapes do not form valid UTF-8. Check the original bytes; this tool does not replace malformed sequences.');throw e;}
}
