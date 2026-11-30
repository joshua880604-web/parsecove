import {textBytes,utf8Text} from './conversion-core.js';

export const BINARY_INPUT_LIMIT=2000000,BINARY_BYTE_LIMIT=200000;
const SEPARATORS={space:' ',lines:'\n',compact:''};
function byteLimit(bytes){
 if(bytes.length>BINARY_BYTE_LIMIT)throw Error('Use no more than 200,000 bytes per conversion.');
 return bytes;
}
export function binaryString(bytes,grouping='space'){
 if(!(bytes instanceof Uint8Array))throw Error('Binary formatting needs a byte array.');
 if(!Object.hasOwn(SEPARATORS,grouping))throw Error('Choose spaces, one byte per line or contiguous bits.');
 byteLimit(bytes);
 return Array.from(bytes,byte=>byte.toString(2).padStart(8,'0')).join(SEPARATORS[grouping]);
}
export function binaryBytes(input){
 if(typeof input!=='string')throw Error('Enter binary digits as text.');
 if(input.length>BINARY_INPUT_LIMIT)throw Error('Use no more than 2,000,000 binary input characters.');
 const invalid=input.match(/[^01 \t\r\n\v\f]/u);
 if(invalid){
  const point=invalid[0].codePointAt(0).toString(16).toUpperCase().padStart(4,'0');
  throw Error(`Invalid character U+${point} at character ${invalid.index+1}. Use 0, 1 and ASCII whitespace; no 0b prefixes or commas.`);
 }
 let count=0;
 for(const match of input.matchAll(/[01]+/g)){
  if(match[0].length%8)throw Error(`Bit segment at character ${match.index+1} has ${match[0].length} bits. Each segment needs a multiple of 8; no bits are padded or dropped.`);
  count+=match[0].length/8;
  if(count>BINARY_BYTE_LIMIT)throw Error('Use no more than 200,000 bytes per conversion.');
 }
 const bytes=new Uint8Array(count);let offset=0;
 for(const match of input.matchAll(/[01]+/g))for(let index=0;index<match[0].length;index+=8)bytes[offset++]=parseInt(match[0].slice(index,index+8),2);
 return bytes;
}
export function textToBinary(input,{grouping='space'}={}){
 if(typeof input!=='string')throw Error('Enter UTF-8 text to encode.');
 const bytes=byteLimit(textBytes(input));
 return {bytes,text:input,binary:binaryString(bytes,grouping),utf8Error:null};
}
export function binaryToText(input){
 const bytes=binaryBytes(input);
 try{return {bytes,text:utf8Text(bytes),utf8Error:null};}
 catch{return {bytes,text:null,utf8Error:'The binary bytes are valid, but they are not valid UTF-8 text. No replacement text was produced. Inspect or download the original bytes and check the source encoding.'};}
}
