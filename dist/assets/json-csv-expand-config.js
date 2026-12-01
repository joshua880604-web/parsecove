import {parsePointer} from './json-pointer.js';
import {requireUnicode} from './conversion-core.js';
import {selectionLines} from './json-csv-selection.js';

export const EXPANSION_HEADERS=Object.freeze(['source_record','item_index']);
export function expansionPath(raw){
 if(typeof raw!=='string'||raw.length>24578)throw Error('Use one array JSON Pointer of at most 4,096 decoded characters.');
 let path=raw;
 if(raw.startsWith('"')){try{path=JSON.parse(raw);}catch{throw Error('The array path must be a plain pointer or one JSON-quoted string.');}}
 parsePointer(path,{allowRoot:false});return path;
}
export function validateExpansion(config){
 if(!config||typeof config!=='object')throw Error('Configure one array path and its parent/item columns.');
 const path=expansionPath(config.path),empty=config.empty??'keep',absent=config.absent??'error';
 if(!['keep','skip','error'].includes(empty)||!['keep','skip','error'].includes(absent))throw Error('Choose keep, skip or error for empty and missing/null arrays.');
 if(!Array.isArray(config.columns)||!config.columns.length||config.columns.length>198)throw Error('Choose 1 to 198 parent/item columns; two provenance columns are always included.');
 const seen=new Set(),headers=new Set(EXPANSION_HEADERS);let size=0;
 const columns=config.columns.map((column,index)=>{
  if(!column||!['parent','item'].includes(column.scope))throw Error('CSV expansion column '+(index+1)+' needs a parent or item scope.');
  const tokens=parsePointer(column.path,{allowRoot:column.scope==='item'});
  const header=column.header??column.scope+':'+(column.path||'(root)');
  if(typeof header!=='string'||!header.trim()||header.length>4096)throw Error('Expansion headers need nonempty text of at most 4,096 characters.');
  requireUnicode(header);size+=column.path.length+header.length;if(size>20000)throw Error('Expansion column pointers and headers exceed 20,000 decoded characters in total.');
  const key=column.scope+':'+column.path;
  if(seen.has(key)||headers.has(header))throw Error('Expansion columns need unique scoped paths and unique headers; source_record and item_index are reserved.');
  seen.add(key);headers.add(header);return {scope:column.scope,path:column.path,header,tokens};
 });
 return {path,tokens:parsePointer(path,{allowRoot:false}),empty,absent,columns};
}
export function parseExpansionFields({path='/items',empty='keep',absent='error',parentPaths='',parentHeaders='',itemPaths='',itemHeaders=''}={}){
 const columns=[];
 for(const [scope,raw,namesRaw] of [['parent',parentPaths,parentHeaders],['item',itemPaths,itemHeaders]]){
  const paths=selectionLines(raw,scope+' pointers'),names=selectionLines(namesRaw,scope+' headers');
  if(names.length&&names.length!==paths.length)throw Error('Provide one '+scope+' header per pointer, or leave that header list empty.');
  paths.forEach((pointer,index)=>columns.push({scope,path:pointer,header:names[index]??scope+':'+(pointer||'(root)')}));
 }
 const validated=validateExpansion({path,empty,absent,columns});
 return {path:validated.path,empty:validated.empty,absent:validated.absent,columns:validated.columns.map(({scope,path,header})=>({scope,path,header}))};
}
