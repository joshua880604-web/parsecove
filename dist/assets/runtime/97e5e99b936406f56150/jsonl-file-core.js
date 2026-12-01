import {inspectJsonl,recordText} from './jsonl-core.js';

export const FILE_LIMITS=Object.freeze({bytes:50_000_000,records:100_000,recordBytes:1_000_000,chunk:262144,outputBytes:50_000_000,preview:20000,recordPreview:100000});
const decoder=()=>new TextDecoder('utf-8',{fatal:true,ignoreBOM:true});
export function decodeFileRecord(bytes,number,start,end){
 let raw;
 try{raw=decoder().decode(bytes);}catch{return {number,line:number,start,end,type:null,error:{column:null,message:'Invalid UTF-8 bytes in this record. No replacement text was used.'},raw:null,document:null};}
 let record;
 if(/^[\t\r ]*$/.test(raw))record={type:null,error:{column:null,message:'Blank record. Every physical line must contain one JSON value.'}};
 else{try{record=inspectJsonl(raw).records[0];}catch(error){record={type:null,error:{column:null,message:error.message.slice(0,300)}};}}
 return {...record,number,line:number,start,end,raw};
}
export function createFileScanner({onRecord=()=>{},keepIndex=true}={}){
 const records=[];let consumed=0,start=0,parts=[],length=0,count=0,errors=0,objects=0,done=false;
 function append(part){length+=part.length;if(length<=FILE_LIMITS.recordBytes)parts.push(part);else parts=[];}
 function finishLine(end){
  if(++count>FILE_LIMITS.records)throw Error('File exceeds 100,000 physical record lines. No complete index was created.');
  let record;
  if(length>FILE_LIMITS.recordBytes)record={number:count,line:count,start,end,type:null,error:{column:null,message:'Record exceeds 1,000,000 UTF-8 bytes. Split or reduce this record before exporting.'},raw:null,document:null};
  else{
   const bytes=new Uint8Array(length);let offset=0;for(const part of parts){bytes.set(part,offset);offset+=part.length;}
   record=decodeFileRecord(bytes,count,start,end);
  }
  if(record.error)errors++;else if(record.type==='object')objects++;
  const raw=record.raw,preview=raw===null?'(byte or record-size error)':raw.replace(/[\r\t]/g,' ').slice(0,140).replace(/[\uD800-\uDBFF]$/,'')+(raw.length>140?'…':'');
  const metadata={number:count,line:count,start,end,type:record.type,error:record.error,preview};
  if(keepIndex)records.push(metadata);onRecord(record,metadata);
  start=end+1;parts=[];length=0;
 }
 return {
  push(chunk){
   if(done||!(chunk instanceof Uint8Array))throw Error('Feed byte chunks before finishing the file scan.');
   if(consumed+chunk.length>FILE_LIMITS.bytes)throw Error('File exceeds 50 MB (50,000,000 bytes).');
   let cursor=0,next;
   while((next=chunk.indexOf(10,cursor))!==-1){append(chunk.subarray(cursor,next));finishLine(consumed+next);cursor=next+1;}
   append(chunk.subarray(cursor));consumed+=chunk.length;
  },
  finish(){if(done)throw Error('File scan already finished.');done=true;if(length||start<consumed)finishLine(consumed);return {records,total:count,valid:count-errors,errors,objects,bytes:consumed,complete:true};},
  get total(){return count;}
 };
}
export async function scanJsonlFile(file,{onProgress=()=>{},onRecord,keepIndex=true,check=()=>{},chunkSize=FILE_LIMITS.chunk}={}){
 if(!file||!Number.isInteger(file.size)||file.size<0||file.size>FILE_LIMITS.bytes)throw Error('Choose a JSONL file of at most 50 MB (50,000,000 bytes).');
 if(!Number.isInteger(chunkSize)||chunkSize<1||chunkSize>FILE_LIMITS.chunk)throw Error('Invalid reader chunk size.');
 const scan=createFileScanner({onRecord,keepIndex});
 for(let offset=0;offset<file.size;offset+=chunkSize){check();const bytes=new Uint8Array(await file.slice(offset,Math.min(file.size,offset+chunkSize)).arrayBuffer());check();scan.push(bytes);onProgress({bytes:Math.min(file.size,offset+chunkSize),totalBytes:file.size,records:scan.total});}
 check();const result=scan.finish();onProgress({bytes:file.size,totalBytes:file.size,records:result.total});return result;
}
export async function readIndexedRecord(file,metadata){
 if(metadata.end-metadata.start>FILE_LIMITS.recordBytes)return {...metadata,raw:null,display:'This oversized record is not loaded into the editor. Reduce it in the original file.',clipped:false};
 const record=decodeFileRecord(new Uint8Array(await file.slice(metadata.start,metadata.end).arrayBuffer()),metadata.number,metadata.start,metadata.end);
 let display=record.raw??'Invalid UTF-8. Use the byte offsets to inspect this record in the original file.';
 if(record.document&&!record.error){try{display=recordText(record);}catch{display=record.raw;}}
 const clipped=display.length>FILE_LIMITS.recordPreview;
 if(clipped)display=display.slice(0,FILE_LIMITS.recordPreview).replace(/[\uD800-\uDBFF]$/,'')+'\n… Display preview truncated. Copy original record retains the complete source.';
 return {...metadata,raw:record.raw,display,clipped};
}
export function createFileOutput(){
 const chunks=[],encoder=new TextEncoder();let pending='',size=0,preview='';
 function flush(){if(!pending)return;const bytes=encoder.encode(pending);if(size+bytes.length>FILE_LIMITS.outputBytes)throw Error('Export exceeds 50 MB of UTF-8 output. No partial download was created.');chunks.push(bytes);size+=bytes.length;pending='';}
 return {write(value){if(preview.length<FILE_LIMITS.preview)preview+=value.slice(0,FILE_LIMITS.preview-preview.length);pending+=value;if(pending.length>=65536)flush();},finish(type){flush();preview=preview.replace(/[\uD800-\uDBFF]$/,'');return {blob:new Blob(chunks,{type}),bytes:size,preview,previewOnly:size>encoder.encode(preview).length};}};
}
