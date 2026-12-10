import test from 'node:test';
import assert from 'node:assert/strict';
import {generateJsonSchema as generate} from '../dist/assets/json-schema-generator-core.js';
import {validateJsonSchema as validate} from '../dist/assets/json-schema-core.js';

function inferred(raw,options){const r=generate(raw,options);assert.equal(r.state,'verified',JSON.stringify(r.report));assert.equal(r.report.validatedSamples,r.report.samples);return {schema:JSON.parse(r.output),raw:r.output,report:r.report};}
test('primitives and mathematical integer types, including exponent spellings',()=>{
 for(const [raw,type] of [['"001"','string'],['null','null'],['true','boolean'],['1.0','integer'],['10e-1','integer'],['1.25','number'],['-0','integer']])assert.equal(inferred(raw).schema.type,type);
 assert.equal(inferred('[1,1.5]').schema.items.type,'number');
});
test('all array items, nested objects, missing versus nullable and opt-in required',()=>{
 const source='[{"id":"001","name":"Ada","note":null},{"id":"002","note":"Ready"}]';
 const {schema,raw}=inferred(source,{required:'observed'});
 assert.equal(schema.type,'array');assert.deepEqual(schema.items.required,['id','note']);assert.equal(schema.items.properties.id.type,'string');assert.deepEqual(schema.items.properties.note.type,['null','string']);
 assert.equal(validate('[{"id":"003","note":null}]',raw).valid,true);
 assert.equal(validate('[{"id":"003"}]',raw).valid,false);
 assert.equal(validate('[{"id":3,"note":null}]',raw).valid,false);
 assert.equal(validate('[{"id":"003","note":null,"newField":true}]',raw).valid,true);
 assert.equal(inferred(source).schema.items.required,undefined);
 const mixed=inferred('[1,"two",null,{"ok":true},[false]]').schema.items;
 assert.deepEqual(mixed.type,['null','integer','string','array','object']);assert.equal(mixed.properties.ok.type,'boolean');assert.equal(mixed.items.type,'boolean');
});
test('empty containers do not manufacture constraints; absent objects do not require nested fields',()=>{
 assert.deepEqual(inferred('[]').schema,{$schema:'https://json-schema.org/draft/2020-12/schema',type:'array'});
 const {raw,schema}=inferred('[{}, {"nested":{"x":null}}, {"nested":{}}]',{required:'observed'});
 assert.equal(schema.items.required,undefined);assert.equal(schema.items.properties.nested.required,undefined);assert.equal(validate('[{"nested":{},"extra":4}]',raw).valid,true);
 assert.equal(schema.additionalProperties,undefined);
});
test('explicit JSONL merges roots and preserves arrays as roots, with complete sample verification',()=>{
 const source='{"id":"001","x":null}\r\n{"id":"002","x":1,"label":"b"}\r\n';
 for(const dialect of ['draft7','2020-12']){
  const {schema,report,raw}=inferred(source,{mode:'jsonl',required:'observed',dialect});
  assert.equal(schema.type,'object');assert.deepEqual(schema.required,['id','x']);assert.deepEqual(schema.properties.x.type,['null','integer']);assert.equal(report.samples,2);assert.equal(report.validatedSamples,2);assert.equal(validate('{"id":"003","x":null}',raw,{dialect}).valid,true);
 }
 assert.equal(inferred('[1]\n["x"]',{mode:'jsonl'}).schema.type,'array');
 assert.deepEqual(inferred('[1]\n["x"]',{mode:'jsonl'}).schema.items.type,['integer','string']);
});
test('strict syntax, duplicate decoded keys, BOMs and malformed Unicode never publish partial output',()=>{
 for(const raw of ['{"x":1,}','{"x":1,"\\u0078":2}',"{'x':1}",'{"x":', '"\\uD800"','\ufeff{}']){
  const r=generate(raw);assert.notEqual(r.state,'verified',raw);assert.equal(r.output,null);assert.equal(r.report.validatedSamples,0);
 }
 for(const source of ['{}\n\n{}','{}\n\ufeff{}','{}\n{"broken":']){
  const r=generate(source,{mode:'jsonl'});assert.equal(r.output,null);assert.equal(r.report.line,2);
 }
});
test('precision, compiler-scope keys and resource bounds fail explicitly',()=>{
 for(const raw of ['9007199254740993','1e500','1e-500','0.123456789012345678901']){
  const r=generate(raw);assert.equal(r.state,'precision-unsupported',raw);assert.equal(r.output,null);
 }
 assert.equal(generate('{"__proto__":{"admin":true}}').state,'unsupported');assert.equal({}.admin,undefined);
 const p=inferred('{"constructor":1,"toString":true,"valueOf":"x"}');assert.equal(p.schema.properties.constructor.type,'integer');
 for(const raw of [' '.repeat(900001), '['.repeat(17)+'0'+']'.repeat(17),JSON.stringify(Array(50000).fill(0))])assert.equal(generate(raw).output,null);
 assert.equal(generate(Array(101).fill('{}').join('\n'),{mode:'jsonl'}).output,null);
 const many=Object.fromEntries(Array.from({length:1500},(_,i)=>['field'+i,i]));assert.equal(generate(JSON.stringify(many)).output,null);
 assert.equal(generate('{}',{dialect:'constructor'}).output,null);
});
test('additional data and previously unseen business values stay unconstrained',()=>{
 const {schema,raw}=inferred('{"email":"a@example.com","price":10,"status":"open","date":"2026-12-10"}');
 assert.equal(schema.properties.email.format,undefined);assert.equal(schema.properties.status.enum,undefined);assert.equal(schema.properties.price.minimum,undefined);assert.equal(schema.examples,undefined);
 assert.equal(validate('{"email":"not-an-email","price":-30,"status":"unseen","date":"not-a-date","extra":[]}',raw).valid,true);
});
test('independent deterministic sample families satisfy the merged schema in both drafts',()=>{
 const values=[null,true,0,1.5,'001',[],{},[1,'a'],{a:null},{a:2,b:{ok:true}}];
 for(const dialect of ['draft7','2020-12'])for(let start=0;start<values.length;start++){
  const selected=values.slice(start,start+3),{raw}=inferred(selected.map(v=>JSON.stringify(v)).join('\n'),{mode:'jsonl',dialect,required:'observed'});
  for(const sample of selected)assert.equal(validate(JSON.stringify(sample),raw,{dialect}).valid,true);
 }
});
