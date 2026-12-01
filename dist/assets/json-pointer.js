import {requireUnicode} from './conversion-core.js';
export function pointerSegment(key){return String(key).replace(/~/g,'~0').replace(/\//g,'~1');}
export function parsePointer(path,{allowRoot=true}={}){
 if(typeof path!=='string'||path.length>4096)throw Error('A JSON Pointer must be text of at most 4,096 characters.');
 requireUnicode(path);
 if(path===''){if(allowRoot)return [];throw Error('Use a field/subtree pointer, not the document root.');}
 if(!path.startsWith('/')||/~(?:[^01]|$)/.test(path))throw Error('Use a JSON Pointer starting with /; escape ~ as ~0 and / inside a key as ~1. URI fragments and wildcards are not interpreted.');
 return path.slice(1).split('/').map(token=>token.replace(/~1/g,'/').replace(/~0/g,'~'));
}
export function resolvePointer(root,tokens){
 let node=root;
 for(const token of tokens){
  if(node?.type==='object')node=node.children?.find(property=>property.children[0].value===token)?.children[1];
  else if(node?.type==='array'&&/^(0|[1-9]\d*)$/.test(token)){const index=Number(token);node=Number.isSafeInteger(index)?node.children?.[index]:undefined;}
  else return undefined;
 }
 return node;
}
