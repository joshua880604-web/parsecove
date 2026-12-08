import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {parseTree} from '../dist/assets/vendor/jsonc-parser.js';
import {validateJsonSchema} from '../dist/assets/json-schema-core.js';

const fixtures=JSON.parse(readFileSync(new URL('./fixtures/json-schema-official.json',import.meta.url),'utf8'));
const property=(node,name)=>node.children?.find(p=>p.children[0].value===name)?.children[1];
function compatible(text,version){
 if(!text)return true;let minimum=null;const ranges=[];
 for(const constraint of text.split(',')){
  if(constraint.startsWith('=')){const n=Number(constraint.slice(1));ranges.push([n,n]);}
  else if(constraint.startsWith('<=')){ranges.push([minimum??-Infinity,Number(constraint.slice(2))]);minimum=null;}
  else{if(minimum!==null)ranges.push([minimum,Infinity]);minimum=Number(constraint);}
 }
 if(minimum!==null)ranges.push([minimum,Infinity]);return ranges.some(([a,b])=>version>=a&&version<=b);
}
for(const file of fixtures.files){
 const ast=parseTree(file.raw),groups=property(ast,'tests').children;
 for(const [index,group] of groups.entries()){
  const schemaNode=property(group,'schema'),compat=property(group,'compatibility')?.value,description=property(group,'description').value;
  const schema=file.raw.slice(schemaNode.offset,schemaNode.offset+schemaNode.length);
  for(const [dialect,version] of [['draft7',7],['2020-12',2020]]){
   if(!compatible(compat,version))continue;
   for(const [n,example] of property(group,'tests').children.entries())test(`official ${file.name} ${index+1}.${n+1} ${dialect}: ${description}`,t=>{
    if(property(group,'externalSchemas')){t.skip('external schemas are outside the app scope');return;}
    const dataNode=property(example,'data'),expected=property(example,'valid').value,data=file.raw.slice(dataNode.offset,dataNode.offset+dataNode.length);
    const result=validateJsonSchema(data,schema,{dialect});
    if(result.valid===null&&(['unsupported','precision-unsupported','limit'].includes(result.state)||result.issues.some(x=>/unknown keyword|unpaired|Unicode/.test(x.message)))){t.skip('explicit app scope: '+result.state);return;}
    assert.equal(result.valid,expected,JSON.stringify({data,schema,result}));
   });
  }
 }
}
const c=JSON.parse(readFileSync(new URL('../json-schema-case.json',import.meta.url),'utf8'));
test('published order case has independent exact failure and source schema locations',()=>{
 assert.equal(validateJsonSchema(c.valid,c.schema).valid,true);const r=validateJsonSchema(c.invalid,c.schema);assert.equal(r.valid,false);
 assert.equal(r.issues[0].instancePath,c.expected.instancePath);assert.equal(r.issues[0].schemaPath,c.expected.schemaPath);assert.equal(r.issues[0].keyword,c.expected.keyword);
});
test('numeric preflight and exact multipleOf avoid rounded or approximate verdicts',()=>{
 for(const token of ['9007199254740993','1e500','1e-500','1.0000000000000001']){const r=validateJsonSchema('{"n":'+token+'}','{}');assert.equal(r.valid,null);assert.equal(r.state,'precision-unsupported');assert.equal(r.issues[0].instanceTarget,'/n');}
 assert.equal(validateJsonSchema('0.3','{"multipleOf":0.1}').valid,true);assert.equal(validateJsonSchema('0.30000000000000004','{"multipleOf":0.1}').valid,false);
 assert.equal(validateJsonSchema('9007199254740992','{"type":"integer"}').valid,true);
 assert.equal(validateJsonSchema('1','{"enum":[9007199254740993]}').valid,null);
});
test('format assertions are explicit; remote resources and async/mixed dialects never silently pass',()=>{
 assert.equal(validateJsonSchema('"bad"','{"type":"string","format":"email"}').valid,true);
 assert.equal(validateJsonSchema('"bad"','{"type":"string","format":"email"}',{formats:true}).valid,false);
 assert.equal(validateJsonSchema('"x"','{"format":"unknown-format"}',{formats:true}).valid,null);
 assert.equal(validateJsonSchema('"ada@example.org"','{"type":"string","format":"email"}',{formats:true}).valid,true);
 for(const s of [{'$ref':'https://example.test/schema'},{'$async':true},{'$anchor':'node'},{'$defs':{x:{$id:'nested'}}},{'$schema':'http://json-schema.org/draft-04/schema#'}])assert.equal(validateJsonSchema('{}',JSON.stringify(s)).valid,null);
 assert.equal(validateJsonSchema('{}','{"$schema":"http://json-schema.org/draft-07/schema#"}').dialect,'draft7');
 for(const uri of ['https://json-schema.org/draft-07/schema#','http://json-schema.org/draft/2020-12/schema'])assert.equal(validateJsonSchema('1',JSON.stringify({$schema:uri,type:'integer'})).valid,true);
 assert.equal(validateJsonSchema('{}','{"$schema":"http://json-schema.org/draft-07/schema#"}',{dialect:'2020-12'}).valid,null);
});
test('JSON-only object members and uniqueness never invoke user data as methods or prototypes',()=>{
 for(const key of ['valueOf','toString','constructor','__proto__']){
  const raw=JSON.stringify({[key]:1});assert.equal(validateJsonSchema(raw,'{"const":'+raw+'}').valid,true);
  assert.equal(validateJsonSchema('['+raw+','+raw+']','{"uniqueItems":true}').valid,false);
 }
 assert.equal(validateJsonSchema('["__proto__","__proto__"]','{"type":"array","items":{"type":"string"},"uniqueItems":true}').valid,false);
 for(const keyword of ['properties','patternProperties','dependencies'])assert.equal(validateJsonSchema('{"__proto__":"bad"}',JSON.stringify({[keyword]:Object.fromEntries([['__proto__',{type:'integer'}]])}),{dialect:keyword==='dependencies'?'draft7':'2020-12'}).valid,null);
 assert.equal(validateJsonSchema('{"x":"bad"}','{"$defs":{"__proto__":{"type":"integer"}},"properties":{"x":{"$ref":"#/$defs/__proto__"}}}').valid,false);
 assert.equal({}.polluted,undefined);
});
test('unsupported schemas, bounds and data syntax issue no validity verdict and reports omit verbose source values',()=>{
 for(const s of ['[]','null','{"type":"bad"}','{"unknownKeyword":true}'])assert.equal(validateJsonSchema('{}',s).valid,null);
 assert.equal(validateJsonSchema('{"a":1,"a":2}','{}').valid,null);assert.equal(validateJsonSchema('{}',' '.repeat(128001)).state,'limit');
 const r=validateJsonSchema('{"private":"PRIVATE_SCHEMA_SENTINEL"}','{"properties":{"private":{"type":"number"}}}');assert.equal(r.valid,false);assert.equal(JSON.stringify(r).includes('PRIVATE_SCHEMA_SENTINEL'),false);
});
