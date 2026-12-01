import {jsonDocument,numberIdentity} from './json-document.js';
import {treeBudget} from './data-common.js';
import {requireUnicode} from './conversion-core.js';

export const COLUMN_TYPES=Object.freeze(['default','string','number','boolean','json']);
export const EMPTY_POLICIES=Object.freeze(['default','string','null','error']);
const numeric=/^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?$/;
export function exactCsvNumber(token){
 if(typeof token!=='string'||token.length>4096||!numeric.test(token))throw Error('Expected strict JSON number syntax without surrounding spaces (up to 4,096 characters).');
 const value=Number(token);
 if(!Number.isFinite(value)||(Number.isInteger(value)&&!Number.isSafeInteger(value))||numberIdentity(token)!==numberIdentity(JSON.stringify(value)))throw Error('Number would lose precision or exceed the supported finite/safe-integer range. Keep this column as String.');
 return value;
}
function structuredCell(raw){
 const document=jsonDocument(raw);
 function check(node){if(node.type==='number')exactCsvNumber(document.source.slice(node.offset,node.offset+node.length));for(const child of node.children||[])check(child);}
 check(document.root);return JSON.parse(document.source);
}
export function compileColumnRules(config,{keys,width},emptyPolicy='string'){
 if(!['string','null','error'].includes(emptyPolicy))throw Error('Choose empty strings, null or an error for empty cells.');
 const signature={headers:keys??null,width};
 if(config!==null&&config!==undefined){
  if(typeof config!=='object'||config.signature?.width!==width||JSON.stringify(config.signature.headers)!==JSON.stringify(signature.headers))throw Error('CSV headers or column count changed. Reload columns to review the rules for the current input.');
  if(!Array.isArray(config.columns)||config.columns.length!==width)throw Error('Column rules must describe every source column exactly once.');
 }
 const columns=Array.from({length:width},(_,index)=>{
  const rule=config?.columns[index]??{},type=rule.type??'default',empty=rule.empty??'default',include=rule.include??true,target=rule.target??keys?.[index];
  if(!COLUMN_TYPES.includes(type)||!EMPTY_POLICIES.includes(empty)||typeof include!=='boolean')throw Error(`Invalid settings for CSV column ${index+1}.`);
  if(keys&&include&&(typeof target!=='string'||!target.trim()||(config!=null&&target.length>4096)))throw Error(`CSV column ${index+1} needs a nonempty target of at most 4,096 characters.`);
  if(keys&&include)requireUnicode(target);
  return {index,include,type,empty:empty==='default'?emptyPolicy:empty,target};
 });
 const selected=columns.filter(c=>c.include);
 if(!selected.length)throw Error('Keep at least one source column.');
 const seen=new Set();for(const column of selected)if(keys){if(seen.has(column.target))throw Error('Selected columns have duplicate targets. Give each field a unique name/path.');seen.add(column.target);}
 return {columns:selected,signature,custom:config!=null||emptyPolicy!=='string',convert(value,column,infer,record){
  try{
   if(value===''){if(column.empty==='null')return null;if(column.empty==='error')throw Error('Empty cell is not allowed by this column policy.');return '';}
   if(column.type==='default')return infer(value);
   if(column.type==='string')return value;
   if(column.type==='number')return exactCsvNumber(value);
   if(column.type==='boolean'){if(value==='true')return true;if(value==='false')return false;throw Error('Boolean columns require exact lowercase true or false.');}
   return structuredCell(value);
  }catch(e){throw Error(`CSV record ${record}, column ${column.index+1}: ${e.message}`);}
 }};
}
export function validateColumnOutput(data){
 const check=treeBudget();function visit(value,depth){check(depth);if(value&&typeof value==='object'){if(Array.isArray(value)){for(const child of value)visit(child,depth+1);}else for(const key of Object.keys(value)){check(depth+1);visit(value[key],depth+1);}}}
 visit(data,0);
}
