// RFC 6902 over private token trees: source numbers never use parsed Number values.
import {createJsonValueContext,JSON_VALUE_LIMITS} from './json-value-model.js';
import {parsePointer,pointerSegment} from './json-pointer.js';
import {reviewPatchResult} from './json-patch-review.js';

export const PATCH_LIMITS=Object.freeze({...JSON_VALUE_LIMITS,operations:200,patch:JSON_VALUE_LIMITS.input});
const context=()=>createJsonValueContext();

const member=(object,key)=>object.members.get(key)?.value;
function textMember(object,key){const node=member(object,key);if(node?.type!=='string')throw Error(`Operation member ${JSON.stringify(key)} must be a string.`);return node.value;}
function indexFor(array,token,adding=false){
 if(adding&&token==='-')return array.items.length;
 if(!/^(0|[1-9]\d*)$/.test(token))throw Error('Array paths require an index without leading zeros; - is only valid for add destinations.');
 const value=Number(token);
 if(!Number.isSafeInteger(value)||value<0||value>(adding?array.items.length:array.items.length-1))throw Error('Array index is outside the current array.');
 return value;
}
function get(root,tokens,tick){
 let node=root;
 for(const token of tokens){
  tick();if(!node)throw Error('The document root does not exist.');
  if(node.type==='object'){if(!node.members.has(token))throw Error(`Path member ${JSON.stringify(token)} does not exist.`);node=node.members.get(token).value;}
  else if(node.type==='array')node=node.items[indexFor(node,token)];
  else throw Error('A path cannot descend through a scalar value.');
 }
 if(!node)throw Error('The document root does not exist.');return node;
}
function put(root,tokens,value,kind,tick){
 if(!tokens.length){if(kind==='replace'&&!root)throw Error('Cannot replace a missing document root.');return value;}
 const parent=get(root,tokens.slice(0,-1),tick),key=tokens.at(-1);
 if(parent.type==='object'){
  if(kind==='replace'&&!parent.members.has(key))throw Error('Replace requires an existing member.');
  parent.members.set(key,{key:parent.members.get(key)?.key??JSON.stringify(key),value});
 }else if(parent.type==='array'){
  const index=indexFor(parent,key,kind==='add');if(kind==='add')parent.items.splice(index,0,value);else parent.items[index]=value;
 }else throw Error('The destination parent must be an object or array.');
 return root;
}
function take(root,tokens,tick){
 const value=get(root,tokens,tick);if(!tokens.length)return {root:undefined,value};
 const parent=get(root,tokens.slice(0,-1),tick),key=tokens.at(-1);
 if(parent.type==='object')parent.members.delete(key);else parent.items.splice(indexFor(parent,key),1);
 return {root,value};
}
function applyModel(root,patch,c){
 if(patch.type!=='array')throw Error('A JSON Patch must be an array of operation objects.');
 if(patch.items.length>PATCH_LIMITS.operations)throw Error('A JSON Patch supports at most 200 operations.');
 const log=[];
 for(const [i,operation] of patch.items.entries()){
  let op;
  try{
   c.tick();if(operation.type!=='object')throw Error('Each patch operation must be an object.');
   op=textMember(operation,'op');if(!['add','remove','replace','move','copy','test'].includes(op))throw Error('Use add, remove, replace, move, copy or test.');
   const path=textMember(operation,'path'),tokens=parsePointer(path);let from=null,changed=true;
   if(['add','replace','test'].includes(op)&&!operation.members.has('value'))throw Error(`${op} requires a value, including an explicit null when intended.`);
   if(op==='add'||op==='replace')root=put(root,tokens,c.clone(member(operation,'value')),op,c.tick);
   else if(op==='remove')root=take(root,tokens,c.tick).root;
   else if(op==='test'){changed=false;if(!c.equal(get(root,tokens,c.tick),member(operation,'value')))throw Error('Test failed. The value differs under exact JSON value comparison.');}
   else{
    from=textMember(operation,'from');const source=parsePointer(from),value=get(root,source,c.tick);
    if(op==='move'){
     if(source.length<tokens.length&&source.every((part,index)=>part===tokens[index]))throw Error('A value cannot be moved into its own descendant.');
     if(source.length===tokens.length&&source.every((part,index)=>part===tokens[index]))changed=false;
     else{root=take(root,source,c.tick).root;root=put(root,tokens,value,'add',c.tick);}
    }else root=put(root,tokens,c.clone(value),'add',c.tick);
   }
   if(changed)c.budget(root);
   log.push({operation:i+1,op,path,...(from===null?{}:{from})});
  }catch(error){const detail=Error(`Operation ${i+1}${op?' ('+op+')':''}: ${error.message}`);detail.operation=i+1;throw detail;}
 }
 return {root,log};
}
function result(c,root,patch,log,original,extra={}){
 const stats=c.budget(root),output=root?c.render(root):null,patchOutput=c.render(patch);
 return {patch:patchOutput,output,resultExists:!!root,operations:log.length,operationLog:log,...stats,...extra,review:reviewPatchResult(original,root),work:c.work,policy:'RFC 6902 JSON value operations; object order is ignored by test, array order is significant, numbers compare exactly. Output is compact JSON with original scalar tokens. Removing the root leaves no JSON document. Inputs are not modified.'};
}
export function applyJsonPatch(raw,patchRaw){
 const c=context(),root=c.parse(raw,'Left document'),patch=c.parse(patchRaw,'Patch document');
 const applied=applyModel(root,patch,c);return result(c,applied.root,patch,applied.log,raw);
}
export function generateJsonPatch(leftRaw,rightRaw,{arrayMode='ordered',ignorePaths=[]}={}){
 if(arrayMode!=='ordered'||!Array.isArray(ignorePaths)||ignorePaths.length)throw Error('Patch generation requires ordered arrays and no ignored paths. Choose strict rules explicitly.');
 const c=context(),left=c.parse(leftRaw,'Left document'),right=c.parse(rightRaw,'Right document'),operations=[];
 const string=value=>({type:'string',value,token:JSON.stringify(value)});
 function emit(op,path,value){
  c.tick();parsePointer(path);if(operations.length===PATCH_LIMITS.operations)throw Error('Generated patch exceeds 200 operations. No partial patch is available.');
  const fields=[['op',string(op)],['path',string(path)]];if(value)fields.push(['value',c.clone(value)]);
  operations.push({type:'object',members:new Map(fields.map(([key,node])=>[key,{key:JSON.stringify(key),value:node}]))});
 }
 function walk(a,b,path){
  c.tick();
  if(a.type!==b.type){emit('replace',path,b);return;}
  if(a.type==='object'){
   for(const key of a.members.keys())if(!b.members.has(key))emit('remove',path+'/'+pointerSegment(key));
   for(const [key,entry] of b.members){const next=path+'/'+pointerSegment(key);if(a.members.has(key))walk(a.members.get(key).value,entry.value,next);else emit('add',next,entry.value);}
  }else if(a.type==='array'){
   for(let i=0;i<Math.min(a.items.length,b.items.length);i++)walk(a.items[i],b.items[i],path+'/'+i);
   for(let i=a.items.length-1;i>=b.items.length;i--)emit('remove',path+'/'+i);
   for(let i=a.items.length;i<b.items.length;i++)emit('add',path+'/-',b.items[i]);
  }else if(!c.equal(a,b))emit('replace',path,b);
 }
 walk(left,right,'');const patch={type:'array',items:operations};c.budget(patch);
 const encoded=c.render(patch);if(encoded.length>PATCH_LIMITS.patch)throw Error('Generated patch exceeds the 1,000,000-character patch input budget.');
 const applied=applyModel(left,patch,c);if(!c.equal(applied.root,right))throw Error('Generated patch verification failed. No result is available.');
 return result(c,applied.root,patch,applied.log,leftRaw,{verified:true,generation:'Strict complete-source comparison; add/remove/replace generation is deterministic, not necessarily a minimal edit sequence. Verification compares JSON values, not source text.'});
}
