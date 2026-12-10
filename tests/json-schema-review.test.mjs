import test from 'node:test';
import assert from 'node:assert/strict';
import {reviewJsonSchema as review} from '../dist/assets/json-schema-review-core.js';
import {generateJsonSchema as generate} from '../dist/assets/json-schema-generator-core.js';

test('edited constraints distinguish sample failures without mutating or reinferring the draft',()=>{
 const raw='{"id":"001","quantity":1}\n{"id":"002","quantity":0}',schema='{"type":"object","properties":{"id":{"type":"string"},"quantity":{"type":"integer","minimum":1}},"required":["id","quantity"]}';
 const r=review(raw,schema,{mode:'jsonl'});assert.equal(r.complete,true);assert.equal(r.allSamplesMatch,false);assert.equal(r.passed,1);assert.equal(r.failed,1);assert.equal(r.records[1].line,2);assert.equal(r.records[1].issues[0].keyword,'minimum');assert.equal(r.records[1].issues[0].instancePath,'/quantity');assert.equal(schema.includes('minimum'),true);
 const inferred=generate('{"quantity":0}');assert.equal(JSON.parse(inferred.output).properties.quantity.minimum,undefined);
});
test('complete root schemas retain local refs, both dialects and primitive/boolean roots',()=>{
 for(const [draft,uri] of [['draft7','http://json-schema.org/draft-07/schema#'],['2020-12','https://json-schema.org/draft/2020-12/schema']]){
  const schema=JSON.stringify({$schema:uri,$defs:{value:{type:'integer',minimum:1}},$ref:'#/$defs/value'});
  const r=review('1\n0\n2',schema,{mode:'jsonl'});assert.equal(r.dialect,draft);assert.equal(r.passed,2);assert.equal(r.failed,1);assert.equal(r.checkedSamples,3);
 }
 assert.equal(review('null\nfalse\n[]','true',{mode:'jsonl'}).passed,3);
 const falseSchema=review('null\nfalse','false',{mode:'jsonl'});assert.equal(falseSchema.complete,true);assert.equal(falseSchema.failed,2);
});
test('explicit formats, required and nullable semantics remain separate',()=>{
 const schema='{"type":"object","properties":{"email":{"type":"string","format":"email"},"note":{"type":["null","string"]}},"required":["note"]}';
 assert.equal(review('{"email":"bad","note":null}',schema).passed,1);
 assert.equal(review('{"email":"bad","note":null}',schema,{formats:true}).records[0].issues[0].keyword,'format');
 assert.equal(review('{}',schema).failed,1);assert.equal(review('{"note":null}',schema).passed,1);
});
test('invalid schemas, source syntax, precision and unsupported features issue no complete verdict',()=>{
 for(const [raw,schema,state] of [['{}','{"type":"object",}','schema-error'],['{}','{"type":"integer","type":"object"}','schema-error'],['9007199254740993','{}','precision-unsupported'],['{}','{"$ref":"https://example.test/never-fetch"}','unsupported'],['{"x":1,"x":2}','{}','instance-error']]){
  const r=review(raw,schema);assert.equal(r.complete,false);assert.equal(r.allSamplesMatch,null);assert.equal(r.records[0].state,state);assert.equal(r.checkedSamples,0);
 }
 const stopped=review('{}\n9007199254740993\n{}','{}',{mode:'jsonl'});assert.equal(stopped.checkedSamples,1);assert.equal(stopped.complete,false);assert.equal(stopped.records.length,2);
 for(const raw of ['{}\n\n{}','{}\n\ufeff{}',Array(101).fill('{}').join('\n')])assert.equal(review(raw,'{}',{mode:'jsonl'}).complete,false);
 assert.equal(review('x'.repeat(900001),'{}').complete,false);
});
test('100 samples preserve physical line identity and reports omit source content and schema',()=>{
 const samples=Array.from({length:100},(_,i)=>JSON.stringify({id:'PRIVATE_SAMPLE_'+i,count:i})).join('\r\n')+'\r\n',schema='{"type":"object","properties":{"count":{"minimum":50}}}';
 const r=review(samples,schema,{mode:'jsonl'});assert.equal(r.complete,true);assert.equal(r.checkedSamples,100);assert.equal(r.passed,50);assert.equal(r.failed,50);assert.equal(r.records[99].line,100);assert.ok(!JSON.stringify(r).includes('PRIVATE_SAMPLE_'));assert.ok(!Object.hasOwn(r,'schema'));assert.ok(JSON.stringify(r).length<100000);
});
test('diagnostic clipping and the total preview budget never change completed pass/fail counts',()=>{
 const key='x'.repeat(1500),raw=Array(100).fill(JSON.stringify({[key]:'a'})).join('\n'),schema=JSON.stringify({properties:{[key]:{minLength:2}}});
 const r=review(raw,schema,{mode:'jsonl'});assert.equal(r.complete,true);assert.equal(r.checkedSamples,100);assert.equal(r.failed,100);assert.equal(r.issuesLimited,true);assert.ok(JSON.stringify(r).length<100000);assert.ok(r.records.some(record=>record.pathsOrMessagesClipped));assert.ok(r.records.some(record=>record.issues.length===0));
});
