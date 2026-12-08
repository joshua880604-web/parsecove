// Private exact-token JSON trees shared by both patch formats.
import {jsonDocument,numberIdentity,renderJson} from './json-document.js';

export const JSON_VALUE_LIMITS=Object.freeze({input:1000000,work:3000000,output:3000000,nodes:50000,depth:80,preview:20000});
export function formatPatchForEditing(raw){
 try{const pretty=renderJson(jsonDocument(raw),2);return pretty.length<=JSON_VALUE_LIMITS.input?pretty:raw;}
 catch(error){if(error.message.startsWith('Result exceeds 3,000,000'))return raw;throw error;}
}
export function createJsonValueContext(label='JSON Patch'){
 let work=0;
 const tick=(n=1)=>{work+=n;if(work>JSON_VALUE_LIMITS.work)throw Error(`${label} exceeds its 3,000,000-step work budget. Use a smaller document.`);};
 function fromAst(node,source){
  tick();
  if(node.type==='object')return {type:'object',members:new Map((node.children||[]).map(p=>[p.children[0].value,{key:source.slice(p.children[0].offset,p.children[0].offset+p.children[0].length),value:fromAst(p.children[1],source)}]))};
  if(node.type==='array')return {type:'array',items:(node.children||[]).map(child=>fromAst(child,source))};
  const token=source.slice(node.offset,node.offset+node.length);
  if(node.type==='number'){tick(token.length);return {type:'number',token,identity:numberIdentity(token)};}
  return {type:node.type,token,value:node.value};
 }
 function parse(raw,label){try{const doc=jsonDocument(raw);return fromAst(doc.root,doc.source);}catch(error){throw Error(`${label}: ${error.message}`);}}
 function clone(node){
  tick();
  if(node.type==='object')return {type:'object',members:new Map([...node.members].map(([key,entry])=>[key,{key:entry.key,value:clone(entry.value)}]))};
  if(node.type==='array')return {type:'array',items:node.items.map(clone)};
  return node; // scalar token nodes are never mutated
 }
 function equal(a,b){
  tick();if(!a||!b||a.type!==b.type)return false;
  if(a.type==='number')return a.identity===b.identity;
  if(a.type==='array')return a.items.length===b.items.length&&a.items.every((value,i)=>equal(value,b.items[i]));
  if(a.type==='object'){if(a.members.size!==b.members.size)return false;for(const [key,value] of a.members){tick();if(!b.members.has(key)||!equal(value.value,b.members.get(key).value))return false;}return true;}
  return a.value===b.value;
 }
 function budget(root){
  let nodes=0,size=0;
  const add=n=>{size+=n;if(size>JSON_VALUE_LIMITS.output)throw Error('Result exceeds 3,000,000 UTF-16 code units. No partial result is available.');};
  function visit(node,depth){
   tick();if(++nodes>JSON_VALUE_LIMITS.nodes)throw Error('Result exceeds 50,000 values and fields.');if(depth>JSON_VALUE_LIMITS.depth||(['object','array'].includes(node.type)&&depth>=JSON_VALUE_LIMITS.depth))throw Error('Result nesting exceeds 80 levels.');
   if(node.type==='object'){add(2+Math.max(0,node.members.size-1));for(const entry of node.members.values()){tick();if(++nodes>JSON_VALUE_LIMITS.nodes)throw Error('Result exceeds 50,000 values and fields.');add(entry.key.length+1);visit(entry.value,depth+1);}}
   else if(node.type==='array'){add(2+Math.max(0,node.items.length-1));for(const item of node.items)visit(item,depth+1);}
   else add(node.token.length);
  }
  if(root)visit(root,0);return {nodes,codeUnits:size};
 }
 function render(node){
  const parts=[];let length=0;
  function add(value){length+=value.length;if(length>JSON_VALUE_LIMITS.output)throw Error('Result exceeds 3,000,000 code units.');parts.push(value);}
  function write(value){
   tick();
   if(value.type==='object'){add('{');let i=0;for(const entry of value.members.values()){if(i++)add(',');add(entry.key+':');write(entry.value);}add('}');}
   else if(value.type==='array'){add('[');value.items.forEach((item,i)=>{if(i)add(',');write(item);});add(']');}
   else add(value.token);
  }
  write(node);return parts.join('');
 }
 return {parse,clone,equal,budget,render,tick,get work(){return work;}};
}
