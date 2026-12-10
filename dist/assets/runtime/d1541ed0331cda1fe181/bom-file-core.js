export const BOM_FILE_LIMITS=Object.freeze({file:256*1024*1024,chunk:512*1024,loadingMilliseconds:10000,checkingMilliseconds:30000});
const signatures=[
 {kind:'utf32le',label:'UTF-32LE signature',bytes:[255,254,0,0]},
 {kind:'utf32be',label:'UTF-32BE signature',bytes:[0,0,254,255]},
 {kind:'utf8',label:'UTF-8 BOM',bytes:[239,187,191]},
 {kind:'utf16le',label:'UTF-16LE signature',bytes:[255,254]},
 {kind:'utf16be',label:'UTF-16BE signature',bytes:[254,255]},
];
export function detectBom(bytes){
 const match=signatures.find(s=>s.bytes.length<=bytes.length&&s.bytes.every((byte,index)=>bytes[index]===byte));
 return match?{kind:match.kind,label:match.label,length:match.bytes.length}:{kind:'none',label:'No recognized BOM',length:0};
}
const hex=bytes=>Array.from(bytes,value=>value.toString(16).padStart(2,'0').toUpperCase()).join(' ');
export async function inspectBomFile(file,{onProgress=()=>{},chunkSize=BOM_FILE_LIMITS.chunk}={}){
 if(!file||!Number.isSafeInteger(file.size)||file.size<0||typeof file.slice!=='function')throw Error('Choose a readable local file.');
 if(file.size>BOM_FILE_LIMITS.file)throw Error('File exceeds the 256 MiB local-check limit.');
 if(!Number.isSafeInteger(chunkSize)||chunkSize<1||chunkSize>BOM_FILE_LIMITS.chunk)throw Error('Unsupported inspection chunk size.');
 const prefix=new Uint8Array(await file.slice(0,19).arrayBuffer()),bom=detectBom(prefix);
 const base={size:file.size,bom,prefixHex:hex(prefix.subarray(0,16)),repeatLeading:bom.kind==='utf8'&&detectBom(prefix.subarray(3)).kind==='utf8',utf8:'not-checked',readBytes:0,removable:false,copySize:null,outputPrefixHex:null};
 // A UTF-16/32 signature is not a claim that its payload is valid or convertible.
 if(!['none','utf8'].includes(bom.kind))return base;
 const decoder=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true});let readBytes=0;
 for(let offset=0;offset<file.size;offset+=chunkSize){
  const bytes=new Uint8Array(await file.slice(offset,Math.min(offset+chunkSize,file.size)).arrayBuffer());
  if(bytes.length!==Math.min(chunkSize,file.size-offset))throw Error('The complete file chunk could not be read.');
  readBytes=offset+bytes.length;
  try{decoder.decode(bytes,{stream:true});}catch{return {...base,utf8:'invalid',readBytes};}
  onProgress({readBytes,total:file.size});
 }
 try{decoder.decode();}catch{return {...base,utf8:'invalid',readBytes};}
 const removable=bom.kind==='utf8';
 return {...base,utf8:'valid',readBytes,removable,copySize:removable?file.size-3:null,outputPrefixHex:removable?hex(prefix.subarray(3,19)):null};
}
export function bomCopyName(name){
 let safe=String(name||'file').replace(/[\u0000-\u001f\u007f/\\]/g,'_');
 if(safe.length>180)safe=safe.slice(0,140)+safe.slice(-40);
 const dot=safe.lastIndexOf('.');return dot>0?safe.slice(0,dot)+'.minus-one-utf8-bom'+safe.slice(dot):safe+'.minus-one-utf8-bom';
}
