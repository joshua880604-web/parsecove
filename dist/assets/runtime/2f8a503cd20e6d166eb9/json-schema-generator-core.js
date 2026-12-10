import {jsonDocument,numberIdentity} from './json-document.js';
import {validateJsonSchema,SCHEMA_LIMITS} from './json-schema-core.js';
import {pointerSegment} from './json-pointer.js';
import {GENERATOR_LIMITS} from './json-schema-generator-limits.js';

export {GENERATOR_LIMITS};
const uris={draft7:'http://json-schema.org/draft-07/schema#','2020-12':'https://json-schema.org/draft/2020-12/schema'};
const order=['null','boolean','integer','number','string','array','object'];
const state=()=>({types:new Set(),objects:0,properties:new Map(),items:null});
function failure(message,extra={}){throw Object.assign(Error(message),extra);}

// Infer observations, never business constraints. No source value is embedded in the schema.
export function generateJsonSchema(raw,{mode='json',dialect='2020-12',required='none'}={}){
 const report={state:'unavailable',samples:0,validatedSamples:0,dialect,mode,required,formatsInferred:false,examplesIncluded:false,additionalPropertiesConstrained:false};
 try{
  if(typeof raw!=='string'||raw.length>GENERATOR_LIMITS.input)failure('Input is limited to 900,000 UTF-16 code units.');
  if(!['json','jsonl'].includes(mode)||!Object.hasOwn(uris,dialect)||!['none','observed'].includes(required))failure('Choose JSON or JSONL, a supported draft and an explicit required-field policy.');
  if(raw.charCodeAt(0)===0xfeff)failure('Remove the leading BOM before generating a schema.');
  let sources=[{text:raw,line:1}];
  if(mode==='jsonl'){
   const lines=raw.split('\n');if(lines.at(-1)==='')lines.pop();
   if(!lines.length||lines.length>GENERATOR_LIMITS.samples)failure('JSONL accepts 1–100 samples, one complete JSON value per physical line.');
   sources=lines.map((line,i)=>{const text=line.endsWith('\r')?line.slice(0,-1):line;if(!text.trim())failure(`JSONL line ${i+1} is blank. Remove blank records.`,{line:i+1});return {text,line:i+1};});
  }
  const root=state();let visited=0;
  function observe(target,node,document,depth=0,path=''){
   if(++visited>GENERATOR_LIMITS.nodes)failure('Samples exceed 50,000 total values and fields.');
   if(depth>GENERATOR_LIMITS.depth)failure('Schema inference supports at most 16 nested value levels.');
   let type=node.type;
   if(type==='number'){
    const token=document.source.slice(node.offset,node.offset+node.length),value=Number(token);
    if(!Number.isFinite(value)||numberIdentity(token)!==numberIdentity(JSON.stringify(value)))failure(`A number at ${JSON.stringify(path||'(root)')} cannot be validated without changing its exact decimal value. No schema was published.`,{state:'precision-unsupported',path});
    type=Number.isInteger(value)?'integer':'number';
   }
   target.types.add(type);
   if(type==='object'){
    target.objects++;
    for(const property of node.children||[]){
     if(++visited>GENERATOR_LIMITS.nodes)failure('Samples exceed 50,000 total values and fields.');
     const key=property.children[0].value;
     if(key==='__proto__')failure('An explicit __proto__ property is outside this schema compiler scope. Source data is retained; no schema was published.',{state:'unsupported'});
     if(!target.properties.has(key))target.properties.set(key,{seen:0,value:state()});
     const member=target.properties.get(key);member.seen++;observe(member.value,property.children[1],document,depth+1,path+'/'+pointerSegment(key));
    }
   }else if(type==='array'){
    for(const [index,child] of (node.children||[]).entries()){target.items??=state();observe(target.items,child,document,depth+1,path+'/'+index);}
   }
  }
  for(const source of sources){
   try{if(source.text.charCodeAt(0)===0xfeff)failure('A sample must not start with a BOM.');const document=jsonDocument(source.text);observe(root,document.root,document);}
   catch(error){if(mode==='jsonl')Object.assign(error,{line:source.line,message:`JSONL line ${source.line}: ${error.message}`});throw error;}
  }
  function schemaFor(observed){
   const types=order.filter(type=>observed.types.has(type)&&!(type==='integer'&&observed.types.has('number')));
   const schema={type:types.length===1?types[0]:types};
   if(observed.types.has('object')){
    const properties=Object.create(null),requiredKeys=[];
    for(const [key,member] of observed.properties){properties[key]=schemaFor(member.value);if(required==='observed'&&member.seen===observed.objects)requiredKeys.push(key);}
    schema.properties=properties;if(requiredKeys.length)schema.required=requiredKeys;
   }
   if(observed.items)schema.items=schemaFor(observed.items);
   return schema;
  }
  const inferred=schemaFor(root),schema={$schema:uris[dialect],...inferred},output=JSON.stringify(schema,null,2)+'\n';
  if(output.length>SCHEMA_LIMITS.schema)failure('The generated schema exceeds 128,000 UTF-16 code units. Reduce sample shape complexity.');
  // One Ajv compilation checks every observed root against the same inferred schema.
  // Root arrays remain intact as individual roots inside this temporary local wrapper.
  const combined='['+sources.map(source=>source.text).join(',')+']';
  const checkSchema=JSON.stringify({$schema:uris[dialect],type:'array',items:inferred});
  const check=validateJsonSchema(combined,checkSchema,{dialect,formats:false});
  if(check.valid!==true)failure('Generation could not be fully verified: '+(check.issues[0]?.message||check.state)+'. No schema was published.',{state:check.state});
  Object.assign(report,{state:'verified',samples:sources.length,validatedSamples:sources.length,valuesAndFields:visited,engine:check.engine,policy:'All supported samples satisfy this inferred draft. Observation does not establish a business contract. Additional properties stay allowed; no format, example, enum, range or pattern inference.'});
  return {state:'verified',output,report};
 }catch(error){return {state:error.state||'error',output:null,report:{...report,state:error.state||'error',message:error.message.slice(0,1200),...(error.line?{line:error.line}:{}),...(error.path!==undefined?{path:error.path.slice(0,500)}:{})}};}
}
