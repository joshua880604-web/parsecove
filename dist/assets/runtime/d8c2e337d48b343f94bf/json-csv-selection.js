import {parsePointer} from './json-pointer.js';
import {requireUnicode} from './conversion-core.js';

export function validateCsvSelection(selection){
 if(selection===null)return null;
 if(!Array.isArray(selection)||!selection.length||selection.length>200)throw Error('Select 1 to 200 JSON Pointer columns.');
 const paths=new Set(),headers=new Set();let size=0;
 return selection.map((item,index)=>{
  if(!item||typeof item!=='object')throw Error(`Invalid selected CSV column ${index+1}.`);
  const path=item.path,tokens=parsePointer(path,{allowRoot:false}),header=item.header??path;
  if(typeof header!=='string'||!header.trim()||header.length>4096)throw Error('Selected CSV headers need nonempty text of at most 4,096 characters.');
  requireUnicode(header);size+=path.length+header.length;if(size>20000)throw Error('Selected CSV pointers and headers exceed 20,000 characters in total.');
  if(paths.has(path)||headers.has(header))throw Error('Selected CSV pointers and headers must be unique.');paths.add(path);headers.add(header);
  return {path,header,tokens};
 });
}
export function selectionLines(raw,label){
 if(typeof raw!=='string'||raw.length>20000)throw Error(`${label} must fit within 20,000 characters.`);
 return raw.split(/\r\n|\r|\n/).filter(line=>line.trim()!=='').map((line,index)=>{
  if(!line.startsWith('"'))return line;
  let decoded;try{decoded=JSON.parse(line);}catch{throw Error(`${label}, line ${index+1}: use one plain value or a JSON-quoted string.`);}
  if(typeof decoded!=='string')throw Error(`${label} requires text values.`);return decoded;
 });
}
export function parseCsvSelection(paths,headers=''){
 const selected=selectionLines(paths,'JSON Pointers'),names=selectionLines(headers,'CSV headers');
 if(names.length&&names.length!==selected.length)throw Error('Provide one custom header per selected pointer, or leave custom headers empty.');
 const validated=validateCsvSelection(selected.map((path,index)=>({path,header:names[index]??path})));
 return validated.map(({path,header})=>({path,header}));
}
