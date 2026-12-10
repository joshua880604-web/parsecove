import {parsePointer,resolvePointer,pointerSegment} from './json-pointer.js';
import {createScanner,SyntaxKind} from './vendor/jsonc-parser.js';
import {JSONPATH_LIMITS} from './jsonpath-limits.js';

export const EXPLORER_LIMITS=Object.freeze({children:50,visible:500,matches:100,query:256,pointer:4096,sourcePreview:20000,highlightTokens:2000});
function short(value,length=140){return value.length>length?value.slice(0,length).replace(/[\uD800-\uDBFF]$/,'')+'…':value;}
export function pointerInput(value){
 if(typeof value!=='string'||value.length>24578)throw Error('Use a JSON Pointer of at most 4,096 characters, plain or JSON-quoted.');
 let path=value;
 if(value.startsWith('"')){try{path=JSON.parse(value);}catch{throw Error('The quoted path must be one valid JSON string.');}}
 parsePointer(path);return path;
}
export function createJsonExplorerModel(document,original=document.source){
 if(original!==document.source&&original!=='\ufeff'+document.source)throw Error('The tree needs the current validated source.');
 const entries=[],nodeIds=new WeakMap(),bom=original.length-document.source.length;
 function add(node,parent=null,segment=null,key=null,position=0){
  const id=entries.length,entry={id,node,parent,segment,key,position,depth:parent===null?0:entries[parent].depth+1,children:[]};entries.push(entry);nodeIds.set(node,id);
  if(node.type==='object')for(const [index,property] of (node.children||[]).entries())entry.children.push(add(property.children[1],id,property.children[0].value,property.children[0],index));
  else if(node.type==='array')for(const [index,child] of (node.children||[]).entries())entry.children.push(add(child,id,String(index),null,index));
  return id;
 }
 add(document.root);
 const entry=id=>{if(!Number.isInteger(id)||id<0||id>=entries.length)throw Error('Select a current tree node.');return entries[id];};
 function path(id){
  const parts=[];let size=0,current=entry(id);
  while(current.parent!==null){if(current.segment.length>EXPLORER_LIMITS.pointer)return null;const part=pointerSegment(current.segment);size+=part.length+1;if(size>EXPLORER_LIMITS.pointer)return null;parts.push(part);current=entries[current.parent];}
  return parts.length?'/'+parts.reverse().join('/'):'';
 }
 function range(id){
  const node=entry(id).node,start=node.offset+bom,end=start+node.length;let line=1,column=1;
  for(let i=0;i<start;i++){if(original[i]==='\r'){if(original[i+1]==='\n'&&i+1<start)i++;line++;column=1;}else if(original[i]==='\n'){line++;column=1;}else column++;}
  return {start,end,line,column,editorStart:original.slice(0,start).replace(/\r\n?/g,'\n').length,editorEnd:original.slice(0,end).replace(/\r\n?/g,'\n').length};
 }
 function jsonPath(id){
  // This query engine also reports a bounded JSON Pointer for every match.
  if(path(id)===null)return null;
  const parts=[];let size=1,current=entry(id);
  while(current.parent!==null){
   if(parts.length===JSONPATH_LIMITS.segments||current.segment.length>JSONPATH_LIMITS.query)return null;
   const parent=entries[current.parent],part=parent.node.type==='array'?'['+current.segment+']':'['+JSON.stringify(current.segment)+']';
   size+=part.length;if(size>JSONPATH_LIMITS.query)return null;parts.push(part);current=parent;
  }
  return '$'+parts.reverse().join('');
 }
 function search(query){
  if(typeof query!=='string'||query.length>EXPLORER_LIMITS.query)throw Error('Search is limited to 256 characters.');
  if(query==='')return {count:0,ids:[]};const term=query.toLowerCase(),ids=[];let count=0;
  for(const item of entries){
   const node=item.node,key=item.key?.value??'',value=node.type==='string'?node.value:['object','array'].includes(node.type)?'':document.source.slice(node.offset,node.offset+node.length);
   if(key.toLowerCase().includes(term)||value.toLowerCase().includes(term)){count++;if(ids.length<EXPLORER_LIMITS.matches)ids.push(item.id);}
  }
  return {count,ids};
 }
 return {
  entries,entry,path,jsonPath,range,search,original,
  resolve(pointer){const node=resolvePointer(document.root,parsePointer(pointer));if(!node)throw Error('That JSON Pointer was not found in this document.');return nodeIds.get(node);},
  value(id){const node=entry(id).node;return document.source.slice(node.offset,node.offset+node.length);},
  label(id){const item=entry(id);return item.parent===null?'(root)':item.key?short(JSON.stringify(item.segment),100):'['+item.segment+']';},
  brief(id){const item=entry(id),type=item.node.type;return type==='object'?`{…} ${item.children.length} fields`:type==='array'?`[…] ${item.children.length} items`:short(document.source.slice(item.node.offset,item.node.offset+item.node.length));},
  visible(context,expanded,page=0){
   const rows=[],root=entry(context);let limited=false;
   function visit(id){if(rows.length>=EXPLORER_LIMITS.visible){limited=true;return;}rows.push(id);const item=entries[id];if(expanded.has(id)){const start=id===root.id?page*EXPLORER_LIMITS.children:0;for(const child of item.children.slice(start,start+EXPLORER_LIMITS.children))visit(child);}}
   visit(root.id);return {ids:rows,limited,pages:Math.ceil(root.children.length/EXPLORER_LIMITS.children)};
  }
 };
}
export function highlightedJson(source){
 let text=source.slice(0,EXPLORER_LIMITS.sourcePreview).replace(/[\uD800-\uDBFF]$/,''),scanner=createScanner(text,false),tokens=[],limited=false,end=0;
 for(let kind=scanner.scan();kind!==SyntaxKind.EOF;kind=scanner.scan()){
  if(tokens.length===EXPLORER_LIMITS.highlightTokens){limited=true;break;}
  const start=scanner.getTokenOffset(),length=scanner.getTokenLength();tokens.push({kind,start,end:start+length});end=start+length;
 }
 const segments=tokens.map((token,index)=>{
  let type='punctuation';
  if(token.kind===SyntaxKind.StringLiteral){let next=index+1;while(next<tokens.length&&[SyntaxKind.Trivia,SyntaxKind.LineBreakTrivia].includes(tokens[next].kind))next++;type=tokens[next]?.kind===SyntaxKind.ColonToken?'key':'string';}
  else if(token.kind===SyntaxKind.NumericLiteral)type='number';
  else if(token.kind===SyntaxKind.NullKeyword)type='null';
  else if([SyntaxKind.TrueKeyword,SyntaxKind.FalseKeyword].includes(token.kind))type='boolean';
  else if([SyntaxKind.Trivia,SyntaxKind.LineBreakTrivia].includes(token.kind))type='space';
  return {type,text:text.slice(token.start,token.end)};
 });
 if(end<text.length)segments.push({type:'plain',text:text.slice(end)});
 return {segments,clipped:source.length>text.length,limited,displayLength:text.length};
}
