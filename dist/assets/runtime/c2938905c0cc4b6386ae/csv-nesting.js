import {parsePointer,pointerSegment} from './json-pointer.js';

export function compileCsvMapping(headers,mode){
 if(!['slash','pointer'].includes(mode))throw Error('Choose slash paths or JSON Pointer headers.');
 const root={children:new Map(),column:null},mapping=[];
 headers.forEach((header,index)=>{
  if(mode==='slash'&&header.startsWith('/'))throw Error('Slash-path headers are relative. Use JSON Pointer mode for headers beginning with /.');
  const tokens=parsePointer(mode==='slash'?'/'+header:header,{allowRoot:false});
  if(tokens.length>20)throw Error('CSV nested paths support at most 20 segments.');
  const path='/'+tokens.map(pointerSegment).join('/');let node=root;
  for(const token of tokens){
   if(node.column!==null)throw Error(`CSV column ${index+1} conflicts with an existing parent field at ${path}.`);
   if(!node.children.has(token))node.children.set(token,{children:new Map(),column:null});node=node.children.get(token);
  }
  if(node.column!==null||node.children.size)throw Error(`CSV column ${index+1} duplicates or conflicts with a parent/child target at ${path}.`);
  node.column=index;mapping.push({column:index+1,header,path});
 });
 function finalize(node){
  if(node.column!==null){node.weight=1;return;}
  const entries=[...node.children.entries()],numeric=entries.some(([key])=>/^(0|[1-9]\d*)$/.test(key));
  if(numeric){
   if(entries.some(([key])=>!/^(0|[1-9]\d*)$/.test(key)))throw Error('Nested mapping cannot mix array indexes and object keys at the same parent.');
   entries.sort(([a],[b])=>BigInt(a)<BigInt(b)?-1:BigInt(a)>BigInt(b)?1:0);
   if(entries.some(([key],i)=>BigInt(key)!==BigInt(i)))throw Error('Nested array indexes must be dense from 0. Sparse or oversized indexes are not filled automatically.');
  }
  node.kind=numeric?'array':'object';node.entries=entries;node.weight=1;
  for(const [,child] of entries){finalize(child);node.weight+=child.weight+(numeric?0:1);}
 }
 finalize(root);
 function build(node,row,cell){
  if(node.column!==null)return cell(row[node.column]);
  if(node.kind==='array')return node.entries.map(([,child])=>build(child,row,cell));
  const result=Object.create(null);for(const [key,child] of node.entries)result[key]=build(child,row,cell);return result;
 }
 return {mapping,weight:root.weight,build:(row,cell)=>build(root,row,cell)};
}
