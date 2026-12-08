import {jsonDocument,numberIdentity} from './json-document.js';
import {parsePointer,resolvePointer,pointerSegment} from './json-pointer.js';
import {createSchemaValidator} from './vendor/json-schema.js';

import {SCHEMA_LIMITS,SCHEMA_STRING_FORMATS} from './json-schema-limits.js';
export {SCHEMA_LIMITS};
const dialectUris={draft7:new Set(['http://json-schema.org/draft-07/schema#','https://json-schema.org/draft-07/schema#','http://json-schema.org/draft-07/schema','https://json-schema.org/draft-07/schema']),'2020-12':new Set(['https://json-schema.org/draft/2020-12/schema','https://json-schema.org/draft/2020-12/schema#','http://json-schema.org/draft/2020-12/schema','http://json-schema.org/draft/2020-12/schema#'])};
const unsupported=new Set(['$async','$data','$anchor','$dynamicAnchor','$dynamicRef','$recursiveAnchor','$recursiveRef','$vocabulary','nullable','discriminator']);
const single=['additionalProperties','additionalItems','contains','if','then','else','not','propertyNames','unevaluatedProperties','unevaluatedItems'];
const maps=['properties','patternProperties','$defs','definitions','dependentSchemas'];
const arrays=['allOf','anyOf','oneOf','prefixItems'];
const commonKeywords=new Set(['$id','$schema','$ref','$comment','title','description','default','examples','readOnly','writeOnly','deprecated','type','enum','const','multipleOf','maximum','exclusiveMaximum','minimum','exclusiveMinimum','maxLength','minLength','pattern','format','maxItems','minItems','uniqueItems','contains','maxProperties','minProperties','required','properties','patternProperties','additionalProperties','propertyNames','items','definitions','$defs','allOf','anyOf','oneOf','not','if','then','else','contentEncoding','contentMediaType']);
const newerKeywords=new Set(['prefixItems','minContains','maxContains','dependentRequired','dependentSchemas','unevaluatedProperties','unevaluatedItems','contentSchema']);
const oldKeywords=new Set(['additionalItems','dependencies']);
function problem(state,message,source,path=''){const error=Error(message);Object.assign(error,{state,source,path});throw error;}
function clipped(value,max=500){return value.length>max?value.slice(0,max).replace(/[\uD800-\uDBFF]$/,'')+'…':value;}
function issue({instancePath=null,schemaPath=null,keyword='preflight',message,instanceTarget=instancePath,schemaTarget=schemaPath}){
 const bound=path=>typeof path==='string'&&path.length<=SCHEMA_LIMITS.path?path:null;
 return {instancePath:instancePath===null?null:clipped(instancePath,SCHEMA_LIMITS.path),schemaPath:schemaPath===null?null:clipped(schemaPath,SCHEMA_LIMITS.path),instanceTarget:bound(instanceTarget),schemaTarget:bound(schemaTarget),keyword:clipped(keyword,80),message:clipped(message)};
}
export function validateJsonSchema(instanceRaw,schemaRaw,{dialect='auto',formats=false}={}){
 let selected=null;const base={engine:'Ajv 8.20.0 with JSON-only equality/uniqueness and exact decimal multipleOf adapters',valid:null,dialect:null,formatsChecked:formats,issues:[],issuesLimited:false,policy:'Local synchronous validation runs only in a disposable browser worker. No type coercion, defaults, removal of fields, remote schema fetching or source mutation. First failing route only; alternatives can report multiple issues. Format assertions are optional. Resource/dynamic-reference features are excluded. Numbers must round-trip through the validator representation without decimal-value changes.'};
 function result(state,extra={}){return {...base,dialect:selected,state,...extra};}
 try{
  if(!['auto','draft7','2020-12'].includes(dialect)||typeof formats!=='boolean')problem('unsupported','Choose a supported dialect and explicit format-check setting.','schema');
  if(typeof schemaRaw!=='string'||schemaRaw.length>SCHEMA_LIMITS.schema)problem('limit','Schema input is limited to 128,000 UTF-16 code units.','schema');
  let schemaDocument,instanceDocument;
  try{schemaDocument=jsonDocument(schemaRaw);}catch(error){problem('schema-error','Schema syntax: '+error.message,'schema');}
  try{instanceDocument=jsonDocument(instanceRaw);}catch(error){problem('instance-error','JSON instance syntax: '+error.message,'instance');}
  let schemaNodes=0;const schemaLocations=new WeakMap();
  function read(node,document,source,path='',depth=0){
   if(source==='schema'&&(++schemaNodes>SCHEMA_LIMITS.schemaNodes||(depth>SCHEMA_LIMITS.schemaDepth||(['object','array'].includes(node.type)&&depth>=SCHEMA_LIMITS.schemaDepth))))problem('limit','Schema exceeds 5,000 values/fields or 40 levels.','schema',path);
   if(node.type==='object'){
    const value={};if(source==='schema')schemaLocations.set(value,path);for(const property of node.children||[]){if(source==='schema'&&++schemaNodes>SCHEMA_LIMITS.schemaNodes)problem('limit','Schema exceeds 5,000 values/fields.','schema',path);const key=property.children[0].value;Object.defineProperty(value,key,{enumerable:true,configurable:true,writable:true,value:read(property.children[1],document,source,path+'/'+pointerSegment(key),depth+1)});}return value;
   }
   if(node.type==='array')return (node.children||[]).map((child,i)=>read(child,document,source,path+'/'+i,depth+1));
   if(node.type==='number'){
    const token=document.source.slice(node.offset,node.offset+node.length),value=Number(token);
    if(token.length>4096||!Number.isFinite(value)||numberIdentity(token)!==numberIdentity(JSON.stringify(value)))problem('precision-unsupported',`Cannot validate a number without changing its exact decimal value at ${clipped(JSON.stringify(path||'(root)'),220)}. The original source is retained; no validity verdict is issued. Use a string for an identifier when its contract permits it.`,source,path);
    return value;
   }
   return node.value;
  }
  const schema=read(schemaDocument.root,schemaDocument,'schema'),instance=read(instanceDocument.root,instanceDocument,'instance');
  if(typeof schema!=='boolean'&&(schema===null||Array.isArray(schema)||typeof schema!=='object'))problem('schema-error','A JSON Schema must be an object or a boolean.','schema');
  const declared=typeof schema==='object'?schema.$schema:undefined;
  let declaredDialect=null;
  if(declared!==undefined){declaredDialect=Object.keys(dialectUris).find(key=>dialectUris[key].has(declared));if(!declaredDialect)problem('unsupported','Only Draft 7 and Draft 2020-12 dialect declarations are supported.','schema','/$schema');}
  selected=dialect==='auto'?(declaredDialect||'2020-12'):dialect;
  if(declaredDialect&&declaredDialect!==selected)problem('unsupported','The selected dialect disagrees with $schema. Choose Auto or its declared dialect.','schema','/$schema');
  const visited=new Set();let branches=0;
  function inspect(node,path=''){
   if(!node||visited.has(node)||typeof node!=='object'||Array.isArray(node))return;visited.add(node);
   for(const key of unsupported)if(Object.hasOwn(node,key))problem('unsupported',`Schema feature ${key} is outside this local validator scope. No verdict is issued.`,'schema',path+'/'+pointerSegment(key));
   for(const key of Object.keys(node))if(!commonKeywords.has(key)&&!(selected==='draft7'?oldKeywords:newerKeywords).has(key))problem('unsupported',`Unrecognized or out-of-dialect schema keyword ${key}. No verdict is issued.`,'schema',path+'/'+pointerSegment(key));
   for(const map of ['properties','patternProperties','dependencies'])if(node[map]&&typeof node[map]==='object'&&Object.hasOwn(node[map],'__proto__'))problem('unsupported','An explicit __proto__ rule in this property/pattern/legacy-dependency map is outside the compiler scope. No verdict is issued; source data is unchanged.','schema',path+'/'+map+'/__proto__');
   if(formats&&typeof node.format==='string'&&!SCHEMA_STRING_FORMATS.includes(node.format))problem('unsupported','This string format assertion is not supported. Disable format assertions to treat format as annotation.','schema',path+'/format');
   if(path&&Object.hasOwn(node,'$id'))problem('unsupported','Nested $id resources are not supported. Use one root schema with local JSON Pointer references.','schema',path+'/$id');
   if(path&&Object.hasOwn(node,'$schema'))problem('unsupported','Nested dialect declarations are not supported.','schema',path+'/$schema');
   if(Object.hasOwn(node,'$ref')){
    const ref=node.$ref;
    if(typeof ref!=='string'||(ref!=='#'&&!ref.startsWith('#/'))||ref.length>24578)problem('unsupported','References must be same-document JSON Pointers (# or #/...). Remote and anchor references are not loaded.','schema',path+'/$ref');
    let tokens;try{tokens=parsePointer(decodeURIComponent(ref.slice(1)));}catch{problem('schema-error','The local $ref is not a valid JSON Pointer fragment.','schema',path+'/$ref');}
    const target=resolvePointer(schemaDocument.root,tokens);
    if(!target)problem('schema-error','The local $ref target does not exist.','schema',path+'/$ref');
    // Inspect referenced schema locations even when reached through an annotation or other JSON value.
    let value=schema;for(const token of tokens)value=value?.[token];inspect(value,tokens.length?'/'+tokens.map(pointerSegment).join('/'):'');
   }
   for(const key of single)inspect(node[key],path+'/'+key);
   if(Array.isArray(node.items)){branches+=node.items.length;if(node.items.length>32||branches>128)problem('limit','Tuple schemas exceed the grouped branch limit.','schema',path+'/items');for(let i=0;i<node.items.length;i++)inspect(node.items[i],path+'/items/'+i);}else inspect(node.items,path+'/items');
   for(const key of maps)if(node[key]&&typeof node[key]==='object'&&!Array.isArray(node[key]))for(const [name,child] of Object.entries(node[key]))inspect(child,path+'/'+key+'/'+pointerSegment(name));
   if(node.dependencies&&typeof node.dependencies==='object')for(const [name,child] of Object.entries(node.dependencies))if(!Array.isArray(child))inspect(child,path+'/dependencies/'+pointerSegment(name));
   for(const key of arrays)if(Array.isArray(node[key])){branches+=node[key].length;if(node[key].length>SCHEMA_LIMITS.branchItems||branches>SCHEMA_LIMITS.branches)problem('limit','Schema exceeds 32 entries in one branch group or 128 branch entries in total.','schema',path+'/'+key);for(let i=0;i<node[key].length;i++)inspect(node[key][i],path+'/'+key+'/'+i);}
  }
  inspect(schema);
  const ajv=createSchemaValidator(selected,formats);
  function bounded(errors,schemaErrors=false){
   const values=[];let size=2;
   for(const error of errors||[]){
    let item;
    if(schemaErrors)item=issue({schemaPath:error.instancePath||'',keyword:error.keyword,message:error.message||'Invalid schema'});
    else{
     let target=error.instancePath||'';
     if(error.keyword==='additionalProperties'&&typeof error.params?.additionalProperty==='string')target+='/'+pointerSegment(error.params.additionalProperty);
     let schemaTarget=null;
     if(error.parentSchema&&typeof error.parentSchema==='object'&&schemaLocations.has(error.parentSchema)){
      const parent=schemaLocations.get(error.parentSchema),candidate=parent+'/'+pointerSegment(error.keyword);
      schemaTarget=Object.hasOwn(error.parentSchema,error.keyword)?candidate:parent;
     }else if(typeof schema==='boolean')schemaTarget='';
     const display=schemaTarget===null?(error.schemaPath||null):'#'+schemaTarget;
     item=issue({instancePath:error.instancePath||'',schemaPath:display,instanceTarget:target,schemaTarget,keyword:error.keyword,message:error.message||'Schema assertion failed'});
    }
    const length=JSON.stringify(item).length+(values.length?1:0);if(values.length===SCHEMA_LIMITS.issues||size+length>SCHEMA_LIMITS.issueCharacters)break;size+=length;values.push(item);
   }
   return {issues:values,issuesLimited:(errors?.length||0)>values.length};
  }
  if(!ajv.validateSchema(schema))return result('schema-error',bounded(ajv.errors,true));
  let validate;try{validate=ajv.compile(schema);}catch(error){return result('schema-error',{issues:[issue({schemaPath:'',message:error.message})]});}
  const valid=validate(instance);
  if(typeof valid!=='boolean')return result('unavailable',{issues:[issue({message:'The validator did not return a synchronous verdict.'})]});
  return result(valid?'valid':'invalid',{valid,...bounded(validate.errors)});
 }catch(error){const syntax=/^(Schema|JSON instance) syntax:/.test(error.message);return result(error.state||'unavailable',{issues:[issue({instancePath:error.source==='instance'?error.path:null,schemaPath:error.source==='schema'?error.path:null,...(syntax?{instanceTarget:null,schemaTarget:null}:{}),message:error.message||'Validation could not complete.'})]});}
}
