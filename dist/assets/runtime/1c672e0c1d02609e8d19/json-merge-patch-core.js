// RFC 7396: object members merge recursively; every other patch replaces a value.
import {createJsonValueContext,JSON_VALUE_LIMITS} from './json-value-model.js';
import {pointerSegment} from './json-pointer.js';
import {reviewPatchResult} from './json-patch-review.js';

export const MERGE_PATCH_LIMITS=JSON_VALUE_LIMITS;
const emptyObject=()=>({type:'object',members:new Map()});
const nullValue=()=>({type:'null',token:'null',value:null});
function summary(){return {deletedMembers:0,absentDeletionRequests:0,newMembers:0,createdObjects:0,arrayReplacements:0,valueReplacements:0};}
function merge(target,patch,c,counts){
 c.tick();
 if(patch.type!=='object'){
  counts.valueReplacements++;if(patch.type==='array')counts.arrayReplacements++;
  return c.clone(patch);
 }
 let result=target;
 if(result?.type!=='object'){result=emptyObject();counts.createdObjects++;}
 for(const [name,entry] of patch.members){
  c.tick();const exists=result.members.has(name);
  if(entry.value.type==='null'){
   if(exists){result.members.delete(name);counts.deletedMembers++;}else counts.absentDeletionRequests++;
  }else{
   const value=merge(result.members.get(name)?.value,entry.value,c,counts);
   if(!exists)counts.newMembers++;
   result.members.set(name,{key:result.members.get(name)?.key??entry.key,value});
  }
 }
 return result;
}
function completed(c,root,patch,counts,original,extra={}){
 const stats=c.budget(root);
 return {format:'RFC 7396 JSON Merge Patch',patch:c.render(patch),output:c.render(root),summary:counts,...stats,...extra,review:reviewPatchResult(original,root),work:c.work,policy:'Object null members request deletion; absent members remain untouched. Arrays and all non-object patches replace complete values. Root null is a JSON value. Exact scalar tokens are retained; equality checks JSON values, not source layout. Inputs remain unchanged.'};
}
export function applyJsonMergePatch(leftRaw,patchRaw){
 const c=createJsonValueContext('JSON Merge Patch'),left=c.parse(leftRaw,'Left document'),patch=c.parse(patchRaw,'Merge Patch document'),counts=summary();
 const output=merge(left,patch,c,counts);return completed(c,output,patch,counts,leftRaw);
}
export function generateJsonMergePatch(leftRaw,rightRaw,{arrayMode='ordered',ignorePaths=[]}={}){
 if(arrayMode!=='ordered'||!Array.isArray(ignorePaths)||ignorePaths.length)throw Error('Merge Patch generation requires ordered arrays and no ignored paths. Choose strict rules explicitly.');
 const c=createJsonValueContext('JSON Merge Patch'),left=c.parse(leftRaw,'Left document'),right=c.parse(rightRaw,'Right document');
 function difference(before,after,path){
  c.tick();
  if(after.type!=='object')return c.clone(after);
  const patch=emptyObject(),old=before?.type==='object'?before.members:new Map();
  for(const [name,entry] of old){c.tick();if(!after.members.has(name))patch.members.set(name,{key:entry.key,value:nullValue()});}
  for(const [name,entry] of after.members){
   c.tick();const previous=old.get(name)?.value;
   if(previous&&c.equal(previous,entry.value))continue;
   const next=path+'/'+pointerSegment(name);c.tick(next.length);
   if(entry.value.type==='null'){
    const location=JSON.stringify(next.length>4096?next.slice(0,4096)+'… [path truncated]':next);
    throw Error(`Cannot generate a Merge Patch that creates or sets an object member to JSON null at ${location}. Null in a Merge Patch object means deletion. Use JSON Patch instead; no partial patch is available.`);
   }
   patch.members.set(name,{key:entry.key,value:difference(previous,entry.value,next)});
  }
  return patch;
 }
 const patch=difference(left,right,'');c.budget(patch);
 const encoded=c.render(patch);
 if(encoded.length>MERGE_PATCH_LIMITS.input)throw Error('Generated Merge Patch exceeds the 1,000,000-code-unit patch input budget. No partial patch is available.');
 const counts=summary(),output=merge(left,patch,c,counts);
 if(!c.equal(output,right))throw Error('Generated Merge Patch verification failed. No result is available.');
 return completed(c,output,patch,counts,leftRaw,{verified:true,generation:'Complete-source JSON value comparison under strict rules. Applies and verifies the generated Merge Patch. Unchanged existing null members can be omitted; creating or changing an object member to null is not representable. Arrays replace in full. No minimal-size or identical-layout claim.'});
}
