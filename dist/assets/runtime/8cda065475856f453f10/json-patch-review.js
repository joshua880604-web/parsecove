// Initial-to-final value review, independent of operation history and its work budget.
import {createJsonValueContext} from './json-value-model.js';
import {pointerSegment} from './json-pointer.js';

export const PATCH_REVIEW_LIMITS=Object.freeze({rows:200,value:500,path:4096,pathPreview:160,serializedRows:500000});
export function reviewPatchResult(original,after){
 const c=createJsonValueContext('Patch change review'),rows=[],counts={added:0,removed:0,changed:0,typeChanged:0,arrayChanged:0};
 let observed=0,serialized=2,comparisonComplete=false,reason=null,previewsClipped=false,capture=true;
 function preview(node){
  if(!node)return {exists:false,type:null,preview:null,previewClipped:false};
  const parts=[];let length=0,complete=true;
  function add(text){
   if(!complete)return false;
   const remaining=PATCH_REVIEW_LIMITS.value-length;
   if(text.length>remaining){parts.push(text.slice(0,remaining));length+=remaining;complete=false;return false;}
   parts.push(text);length+=text.length;return true;
  }
  function write(value){
   c.tick();
   if(value.type==='object'){
    if(!add('{'))return;let i=0;
    for(const entry of value.members.values()){c.tick();if(i++&&!add(','))return;if(!add(entry.key)||!add(':'))return;write(entry.value);if(!complete)return;}add('}');
   }else if(value.type==='array'){
    if(!add('['))return;let i=0;
    for(const item of value.items){if(i++&&!add(','))return;write(item);if(!complete)return;}add(']');
   }else add(value.token);
  }
  write(node);let text=parts.join('');
  if(/[\uD800-\uDBFF]$/.test(text)){text=text.slice(0,-1);complete=false;}
  return {exists:true,type:node.type,preview:text,previewClipped:!complete};
 }
 function pathFor(parent,name){
  c.tick(name.length+1);
  if(parent.path===null)return {path:null,pathPreview:parent.pathPreview,pathClipped:true};
  const next=parent.path+'/'+pointerSegment(name),clipped=next.length>PATCH_REVIEW_LIMITS.path;
  return {path:clipped?null:next,pathPreview:next.slice(0,PATCH_REVIEW_LIMITS.pathPreview).replace(/[\uD800-\uDBFF]$/,''),pathClipped:clipped||next.length>PATCH_REVIEW_LIMITS.pathPreview};
 }
 function record(kind,before,after,path){
  observed++;counts[kind]++;
  if(!capture||rows.length===PATCH_REVIEW_LIMITS.rows)return;
  const row={kind,...path,before:preview(before),after:preview(after)};
  const size=JSON.stringify(row).length+(rows.length?1:0);
  if(serialized+size>PATCH_REVIEW_LIMITS.serializedRows){capture=false;return;}
  serialized+=size;rows.push(row);previewsClipped ||= row.before.previewClipped||row.after.previewClipped||row.pathClipped;
 }
 function walk(before,after,path){
  c.tick();
  if(!before){record('added',before,after,path);return;}
  if(!after){record('removed',before,after,path);return;}
  if(before.type!==after.type){record('typeChanged',before,after,path);return;}
  if(before.type==='object'){
   for(const [name,entry] of before.members){c.tick();walk(entry.value,after.members.get(name)?.value,pathFor(path,name));}
   for(const [name,entry] of after.members){c.tick();if(!before.members.has(name))walk(undefined,entry.value,pathFor(path,name));}
  }else if(!c.equal(before,after))record(before.type==='array'?'arrayChanged':'changed',before,after,path);
 }
 try{walk(c.parse(original,'Original left document'),after,{path:'',pathPreview:'',pathClipped:false});comparisonComplete=true;}
 catch(error){reason=error.message;}
 return {comparisonComplete,changedPaths:comparisonComplete?observed:null,observedChangedPaths:observed,counts,rows,rowsLimited:observed>rows.length,previewsClipped,reason,work:c.work,policy:'Initial-to-final JSON values; object order and equivalent numeric/string spellings are ignored. Arrays are reviewed as complete values. Added/removed subtrees count as one path. Intermediate operations and tests are not listed. Rows and value previews are bounded review data, not executable patches or complete documents. An incomplete review never changes a successful patch result.'};
}
