import {textToBinary,binaryToText} from './binary-core.js';

const SAMPLE='Hi 👋',SAMPLE_BITS='01001000 01101001 00100000 11110000 10011111 10010001 10001011';
const EXAMPLES={
 ascii:{direction:'encode',text:'Hello'},
 unicode:{direction:'encode',text:SAMPLE},
 compact:{direction:'decode',text:'0100100001101001'},
 controls:{direction:'decode',text:'11101111 10111011 10111111 01000001 00001101 00001010 00000000'},
 invalid:{direction:'decode',text:'11000011 00101000'},
};
export function initBinaryTool({$,showError,download}){
 const input=$('#binary-input'),output=$('#binary-output'),exact=$('#binary-copy');
 const direction=$('#binary-direction'),grouping=$('#binary-grouping');
 const copy=$('[data-copy="binary-copy"]'),save=$('#binary-download'),bytesSave=$('#binary-bytes-download');
 const drafts={encode:SAMPLE,decode:SAMPLE_BITS};let mode='encode',current=null;
 function clear(message='Input or grouping changed. Convert again for a current result.'){
  current=null;output.value='';exact.textContent='';copy.disabled=save.disabled=bytesSave.disabled=true;
  $('#binary-inspection').hidden=true;$('#binary-rows').replaceChildren();$('#binary-text-preview').textContent='';
  $('#binary-status').textContent=message;showError('#binary-error',null);
 }
 function labels(){
  const encode=mode==='encode';grouping.disabled=!encode;
  $('#binary-input-label').textContent=encode?'Text to encode as UTF-8 bytes':'Binary digits to decode';
  $('#binary-output-label').textContent=encode?'Binary — 8 bits per byte':'Decoded UTF-8 text';
  $('#binary-run').textContent=encode?'Convert to binary':'Decode UTF-8';
  $('#binary-input-note').textContent=encode?'Up to 250,000 UTF-16 code units and 200,000 UTF-8 bytes. The editor normalizes pasted CR/CRLF line breaks to LF; encoding uses the text currently shown.':'Up to 2,000,000 input characters and 200,000 bytes. Use 0/1 and ASCII whitespace. Each separated segment must contain complete 8-bit bytes; contiguous bytes are accepted. No 0b prefixes or commas.';
  $('#binary-output-note').textContent=encode?'Output contains complete zero-padded bytes, with your chosen grouping. No final newline is added.':'Copy and TXT download retain decoded CR, LF, NUL and a leading U+FEFF. This editor displays CR/CRLF line breaks as LF; inspect the quoted preview and bytes for exact content.';
 }
 function run(){
  clear('Converting locally…');
  try{
   current=mode==='encode'?textToBinary(input.value,{grouping:grouping.value}):binaryToText(input.value);
   const value=mode==='encode'?current.binary:current.text;
   output.value=value??'';exact.textContent=value??'';copy.disabled=save.disabled=!value;bytesSave.disabled=!current.bytes.length;
   $('#binary-inspection').hidden=false;
   $('#binary-count-bytes').textContent=String(current.bytes.length);$('#binary-count-bits').textContent=String(current.bytes.length*8);
   $('#binary-count-text').textContent=current.text===null?'Unavailable':String(current.text.length);
   const preview=$('#binary-text-preview');preview.hidden=current.text===null;
   if(current.text!==null){const points=Array.from(current.text);preview.textContent='Text preview (JSON-quoted, first 200 code points): '+JSON.stringify(points.slice(0,200).join(''))+(points.length>200?' …':'');}
   $('#binary-bom-note').hidden=!current.text?.startsWith('\uFEFF');
   const fragment=document.createDocumentFragment();
   for(let index=0;index<Math.min(128,current.bytes.length);index++){
    const byte=current.bytes[index],tr=document.createElement('tr');
    for(const part of [index,byte.toString(2).padStart(8,'0'),byte.toString(16).toUpperCase().padStart(2,'0'),byte]){
     const td=document.createElement('td');td.textContent=String(part);tr.append(td);
    }
    fragment.append(tr);
   }
   $('#binary-rows').replaceChildren(fragment);
   $('#binary-byte-note').textContent=`Showing ${Math.min(128,current.bytes.length)} of ${current.bytes.length} bytes. The byte download and available text output retain all bytes.`;
   $('#binary-status').textContent=current.utf8Error?`${current.bytes.length} bytes parsed · UTF-8 decoding failed.`:`${current.bytes.length} bytes · ${current.bytes.length*8} bits · ${current.text.length} UTF-16 code units of text.`;
   if(current.utf8Error)showError('#binary-error',Error(current.utf8Error));
  }catch(error){clear('No current result. Correct the input or options and convert again.');showError('#binary-error',error);}
 }
 input.addEventListener('input',()=>clear());grouping.addEventListener('change',()=>clear());
 direction.addEventListener('change',()=>{drafts[mode]=input.value;mode=direction.value;input.value=drafts[mode];clear('Direction changed. Convert the current input to inspect its bytes.');labels();});
 $('#binary-run').addEventListener('click',run);
 $('#binary-clear').addEventListener('click',()=>{input.value='';drafts[mode]='';clear('Enter input or load a complete example.');input.focus();});
 for(const button of document.querySelectorAll('[data-binary-example]'))button.addEventListener('click',()=>{
  drafts[mode]=input.value;const example=EXAMPLES[button.dataset.binaryExample];mode=example.direction;direction.value=mode;input.value=example.text;drafts[mode]=example.text;grouping.value='space';labels();run();
 });
 save.addEventListener('click',()=>{if(current&&exact.textContent)download(exact.textContent,mode==='encode'?'parsecove-text-binary.txt':'parsecove-decoded-text.txt','text/plain;charset=utf-8');});
 bytesSave.addEventListener('click',()=>{if(current?.bytes.length)download(current.bytes,'parsecove-utf8-bytes.bin','application/octet-stream');});
 for(const control of [input,direction,$('#binary-run'),$('#binary-clear'),...document.querySelectorAll('[data-binary-example]')])control.disabled=false;
 labels();run();
}
