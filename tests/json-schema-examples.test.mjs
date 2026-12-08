import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {EXAMPLES} from '../dist/assets/json-schema-examples.js';
import {validateJsonSchema} from '../dist/assets/json-schema-core.js';
import {jsonDocument} from '../dist/assets/json-document.js';
import {createJsonExplorerModel} from '../dist/assets/json-explorer-core.js';

const fixtures=JSON.parse(readFileSync(new URL('../json-schema-examples.json',import.meta.url),'utf8')).cases;
test('published examples match their source fixtures with unique stable IDs',()=>{
 assert.deepEqual(EXAMPLES,fixtures);assert.equal(new Set(fixtures.map(c=>c.id)).size,6);
});
for(const example of fixtures){
 test(`${example.id}: independently specified verdict and exact source pointers`,()=>{
  const before=JSON.stringify(example),bad=validateJsonSchema(example.invalid,example.schema,example.options),good=validateJsonSchema(example.valid,example.schema,example.options);
  assert.equal(bad.valid,false);assert.equal(good.valid,true);assert.equal(bad.issuesLimited,false);
  const issue=bad.issues[0];
  for(const key of ['keyword','instancePath','instanceTarget','schemaPath','schemaTarget'])assert.equal(issue[key],example.expected[key],`${example.id} ${key}`);
  for(const [source,pointer,expected] of [[example.invalid,issue.instanceTarget,example.expected.selectedInstance],[example.schema,issue.schemaTarget,example.expected.selectedSchema]]){
   const model=createJsonExplorerModel(jsonDocument(source),source),range=model.range(model.resolve(pointer));assert.equal(source.slice(range.start,range.end),expected,example.id);
  }
  assert.equal(JSON.stringify(example),before);
 });
}
test('email example explicitly changes only optional format behavior',()=>{
 const example=fixtures.find(c=>c.id==='email-format');
 assert.equal(validateJsonSchema(example.invalid,example.schema,{dialect:'auto',formats:false}).valid,true);
 assert.equal(validateJsonSchema(example.invalid,example.schema,example.options).dialect,'draft7');
});
test('examples demonstrate strict types, presence, null, and pointer escaping without coercion',()=>{
 const type=fixtures.find(c=>c.id==='field-types');assert.equal(JSON.parse(type.invalid).active,'true');assert.equal(JSON.parse(type.valid).active,true);assert.equal(JSON.parse(type.valid).userId,'0042');
 const extra=fixtures.find(c=>c.id==='extra-field');assert.equal(extra.expected.instanceTarget,'/debug~1trace');assert.equal(JSON.parse(extra.invalid)['debug/trace'],true);
 const nullable=fixtures.find(c=>c.id==='nullable-required');assert.equal(Object.hasOwn(JSON.parse(nullable.invalid),'nickname'),false);assert.equal(JSON.parse(nullable.valid).nickname,null);
});
