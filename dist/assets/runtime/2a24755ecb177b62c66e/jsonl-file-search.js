import {FILE_LIMITS} from './jsonl-file-core.js';
import {requireUnicode} from './conversion-core.js';

export const FILE_SEARCH_LIMIT=256;
function options(query,caseSensitive){
 if(typeof query!=='string'||!query.length||query.length>FILE_SEARCH_LIMIT||/[\r\n]/.test(query))throw Error('Enter 1–256 characters of literal, single-line source text.');
 if(typeof caseSensitive!=='boolean')throw Error('Choose whether source-text search matches case.');
 requireUnicode(query);return caseSensitive?query:query.toLowerCase();
}
function boundary(raw,offset,end){
 let source=0,folded=0;
 for(const character of raw){
  if(folded===offset)return source;
  const next=folded+character.toLowerCase().length;
  if(offset<next)return end?source+character.length:source;
  folded=next;source+=character.length;
 }
 return raw.length;
}
export function sourceTextMatch(raw,query,{caseSensitive=false}={}){
 const needle=options(query,caseSensitive),haystack=caseSensitive?raw:raw.toLowerCase(),index=haystack.indexOf(needle);
 if(index<0)return null;
 const start=caseSensitive?index:boundary(raw,index,false),end=caseSensitive?index+needle.length:boundary(raw,index+needle.length,true);
 let snippetStart=Math.max(0,start-80),snippetEnd=Math.min(raw.length,end+160);
 if(snippetStart&&/[\uDC00-\uDFFF]/.test(raw[snippetStart]))snippetStart--;
 if(snippetEnd<raw.length&&/[\uD800-\uDBFF]/.test(raw[snippetEnd-1]))snippetEnd++;
 return {start,end,snippetStart,snippet:raw.slice(snippetStart,snippetEnd),before:snippetStart>0,after:snippetEnd<raw.length};
}
export async function searchIndexedFile(file,records,{query,caseSensitive=false,check=()=>{},onProgress=()=>{},chunkSize=FILE_LIMITS.chunk}={}){
 const needle=options(query,caseSensitive);
 if(!file||!Number.isInteger(file.size)||file.size<0||file.size>FILE_LIMITS.bytes||!Array.isArray(records)||records.length>FILE_LIMITS.records)throw Error('Use a complete JSONL file index within the file limits.');
 if(!Number.isInteger(chunkSize)||chunkSize<1||chunkSize>FILE_LIMITS.chunk)throw Error('Invalid search chunk size.');
 let nextStart=0;
 for(const [index,row] of records.entries()){
  if(row.number!==index+1||row.start!==nextStart||!Number.isInteger(row.end)||row.end<row.start||row.end>file.size)throw Error('The search index has invalid original record ranges.');
  nextStart=row.end+1;
 }
 if(records.length?(nextStart!==file.size&&nextStart!==file.size+1):file.size!==0)throw Error('Search requires a complete file index.');
 let cursor=0,parts=[],length=0,searched=0,invalidUtf8=0,oversized=0,chunks=0;
 const numbers=[];
 function finish(row){
  if(row.end-row.start>FILE_LIMITS.recordBytes)oversized++;
  else{
   const bytes=new Uint8Array(length);let offset=0;for(const part of parts){bytes.set(part,offset);offset+=part.length;}
   let raw;
   try{raw=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(bytes);}catch{invalidUtf8++;}
   if(raw!==undefined){searched++;if((caseSensitive?raw:raw.toLowerCase()).includes(needle))numbers.push(row.number);}
  }
  parts=[];length=0;cursor++;
 }
 for(let offset=0;offset<file.size;offset+=chunkSize){
  check();const bytes=new Uint8Array(await file.slice(offset,Math.min(file.size,offset+chunkSize)).arrayBuffer());check();
  if(bytes.length!==Math.min(chunkSize,file.size-offset))throw Error('The indexed file could not be read completely.');
  const chunkEnd=offset+bytes.length;
  while(cursor<records.length&&records[cursor].start<chunkEnd){
   const row=records[cursor],from=Math.max(row.start,offset),to=Math.min(row.end,chunkEnd);
   if(to>from&&row.end-row.start<=FILE_LIMITS.recordBytes){const part=bytes.subarray(from-offset,to-offset);parts.push(part);length+=part.length;}
   if(row.end<=chunkEnd)finish(row);else break;
  }
  onProgress({bytes:chunkEnd,totalBytes:file.size,records:cursor});
  if(++chunks%8===0){await new Promise(resolve=>setTimeout(resolve,0));check();}
 }
 check();if(cursor!==records.length)throw Error('Search did not cover every indexed source record.');
 onProgress({bytes:file.size,totalBytes:file.size,records:cursor});
 return {query,caseSensitive,numbers,total:records.length,matched:numbers.length,searched,invalidUtf8,oversized};
}
