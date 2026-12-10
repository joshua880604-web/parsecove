import test from 'node:test';
import assert from 'node:assert/strict';
import {jsonSchemaLocation,jsonSampleLocation} from '../dist/assets/json-schema-locations.js';
import {reviewJsonSchema} from '../dist/assets/json-schema-review-core.js';
import {validateJsonSchema} from '../dist/assets/json-schema-core.js';
import {schemaSamples} from '../dist/assets/json-schema-samples.js';
const selected=(raw,range)=>raw.slice(range.start,range.end);

test('JSONL locations include previous Unicode/CRLF source text and normalized editor positions',()=>{
 const raw='{"id":"😀","quantity":1}\r\n {"id":"002","quantity":0}\r\n',schema='{"properties":{"quantity":{"minimum":1}}}';
 const samples=schemaSamples(raw,'jsonl');assert.equal(samples[1].start,raw.indexOf(' {'));assert.equal(raw.slice(samples[1].start,samples[1].end),samples[1].text);
 const report=reviewJsonSchema(raw,schema,{mode:'jsonl'}),record=report.records[1],issue=record.issues[0];
 const range=jsonSampleLocation(raw,{mode:'jsonl',line:record.line,target:issue.instanceTarget});assert.equal(selected(raw,range),'0');assert.equal(range.start,raw.lastIndexOf('0'));assert.equal(range.line,2);
 const editor=raw.replace(/\r\n?/g,'\n');assert.equal(editor.slice(range.editorStart,range.editorEnd),'0');assert.equal(selected(schema,jsonSchemaLocation(schema,issue.schemaTarget)),'1');
});
test('single-document roots, BOM schema roots and nested local-reference rules retain original tokens',()=>{
 const raw='{\r\n "id":"😀",\r\n "quantity":0\r\n}';const r=jsonSampleLocation(raw,{target:'/quantity'});assert.equal(selected(raw,r),'0');assert.equal(r.line,3);
 const schema='\ufeff{ "$schema":"https://json-schema.org/draft/2020-12/schema", "$defs":{"quantity":{"minimum":1}}, "$ref":"#/$defs/quantity" }';
 const issue=validateJsonSchema('0',schema).issues[0];assert.equal(issue.instanceTarget,'');assert.equal(issue.schemaTarget,'/$defs/quantity/minimum');assert.equal(selected(schema,jsonSchemaLocation(schema,issue.schemaTarget)),'1');assert.equal(selected('0',jsonSchemaLocation('0',issue.instanceTarget)),'0');
 assert.equal(selected('\ufefffalse',jsonSchemaLocation('\ufefffalse','')),'false');
});
test('missing members target their parent; additional-property paths escape literal keys',()=>{
 let schema='{"required":["missing"]}',issue=validateJsonSchema('{}',schema).issues[0];assert.equal(issue.instanceTarget,'');assert.equal(selected('{}',jsonSchemaLocation('{}',issue.instanceTarget)),'{}');assert.equal(selected(schema,jsonSchemaLocation(schema,issue.schemaTarget)),'["missing"]');
 const raw='{"a/b~":9007199254740993}';schema='{"additionalProperties":false}';
 // The validator refuses precision before assertions, but the exact numeric source is still locatable.
 issue=validateJsonSchema(raw,schema).issues[0];assert.equal(issue.keyword,'preflight');assert.equal(selected(raw,jsonSchemaLocation(raw,issue.instanceTarget)),'9007199254740993');
 issue=validateJsonSchema('{"a/b~":2}',schema).issues[0];assert.equal(issue.instanceTarget,'/a~1b~0');assert.equal(selected('{"a/b~":2}',jsonSchemaLocation('{"a/b~":2}',issue.instanceTarget)),'2');assert.equal(selected(schema,jsonSchemaLocation(schema,issue.schemaTarget)),'false');
});
test('clipped display paths never replace exact targets, even when a lookalike key exists',()=>{
 const key='k'.repeat(1200),decoy=key.slice(0,499)+'…',raw=JSON.stringify({[key]:0,[decoy]:42}),schema=JSON.stringify({properties:{[key]:{minimum:1}}});
 const issue=reviewJsonSchema(raw,schema).records[0].issues[0];assert.ok(issue.instancePath.endsWith('…'));assert.equal(issue.instanceTarget,'/'+key);
 assert.equal(selected(raw,jsonSchemaLocation(raw,issue.instanceTarget)),'0');assert.equal(selected(raw,jsonSchemaLocation(raw,issue.instancePath)),'42');
});
test('syntax, missing targets, oversized targets and wrong source lines do not guess locations',()=>{
 const issue=reviewJsonSchema('{}','{"type":}').records[0].issues[0];assert.equal(issue.schemaTarget,null);assert.equal(issue.instanceTarget,null);
 for(const target of [null,undefined,'x'.repeat(4097),'/missing','/a~2'])assert.throws(()=>jsonSchemaLocation('{}',target));
 assert.throws(()=>jsonSampleLocation('{}',{mode:'jsonl',line:2,target:''}));
 const key='x'.repeat(4096),raw=JSON.stringify({[key]:0}),schema=JSON.stringify({properties:{[key]:{minimum:1}}}),large=reviewJsonSchema(raw,schema).records[0].issues[0];assert.equal(large.instanceTarget,null);assert.equal(large.schemaTarget,null);
 assert.throws(()=>jsonSchemaLocation(raw,large.instanceTarget));
});
