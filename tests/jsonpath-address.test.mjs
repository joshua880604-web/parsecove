import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {jsonDocument} from '../dist/assets/json-document.js';
import {createJsonExplorerModel} from '../dist/assets/json-explorer-core.js';
import {queryJsonPath,JSONPATH_LIMITS} from '../dist/assets/jsonpath-core.js';
const model=raw=>createJsonExplorerModel(jsonDocument(raw),raw);
function roundTrip(raw){
 const m=model(raw);
 for(const entry of m.entries){
  const expression=m.jsonPath(entry.id);assert.notEqual(expression,null);
  const found=queryJsonPath(raw,expression);assert.equal(found.count,1,expression);
  assert.equal(found.matches[0].source,m.value(entry.id),expression);
  assert.equal(found.matches[0].start,m.range(entry.id).start,expression);
 }
 return m;
}
test('generated queries round-trip every node, retaining empty and numeric object keys versus array indexes',()=>{
 const raw='{"":{"0":[{"id":9007199254740993},null]},"0":"literal key","n":1e+500,"text":"\\u0041da","a/b":{"~key":-0}}';
 const m=roundTrip(raw);
 assert.equal(m.jsonPath(0),'$');assert.equal(m.jsonPath(m.resolve('/0')),'$["0"]');
 assert.equal(m.jsonPath(m.resolve('//0/0/id')),'$[""]["0"][0]["id"]');
 assert.equal(m.jsonPath(m.resolve('/a~1b/~0key')),'$["a/b"]["~key"]');
});
test('quoted names handle control characters, escapes, Unicode, selector-like text and prototype names as data',()=>{
 const keys=['a"b',"a'b",'a\\b','\n\t\r\u0000','😀','汉字','line\u2028separator','[*]','$..x','x] ?(@.admin)','__proto__','constructor','toString'];
 const raw='{'+keys.map((k,i)=>JSON.stringify(k)+':'+i).join(',')+'}';roundTrip(raw);
 for(const raw of ['null','true','9007199254740993','"\\u0041"','[]','[1,{"0":false}]','\ufeff{\r\n"x":[-0,1e500]\r\n}'])roundTrip(raw);
 assert.equal({}.admin,undefined);
});
test('query and source-location budgets are honored; no clipped query or guessed index is returned',()=>{
 const slash=model(JSON.stringify({['/'.repeat(3000)]:1}));assert.equal(slash.path(1),null);assert.equal(slash.jsonPath(1),null);assert.equal(slash.value(1),'1');
 const escaped=model(JSON.stringify({['\\'.repeat(2048)]:1}));assert.ok(escaped.path(1));assert.equal(escaped.jsonPath(1),null);
 const exact=model(JSON.stringify({['a'.repeat(JSONPATH_LIMITS.query-5)]:0}));assert.equal(exact.jsonPath(1).length,JSONPATH_LIMITS.query);
 assert.equal(queryJsonPath(exact.original,exact.jsonPath(1)).count,1);
 const tooLong=model(JSON.stringify({['a'.repeat(JSONPATH_LIMITS.query-4)]:0}));assert.equal(tooLong.jsonPath(1),null);
 const depth=65,deep=model('['.repeat(depth)+'0'+']'.repeat(depth));
 assert.ok(deep.jsonPath(64));assert.equal(deep.jsonPath(65),null);assert.ok(deep.path(65));
 assert.throws(()=>deep.jsonPath(-1));assert.throws(()=>deep.jsonPath(1000));
});
test('new complete public cases have independent expected source values and locations',()=>{
 const data=JSON.parse(readFileSync(new URL('../jsonpath-case.json',import.meta.url),'utf8'));
 for(const example of [data,...data.examples]){
  const r=queryJsonPath(example.input,example.query);assert.equal(r.output,example.expected.output);
  assert.deepEqual(r.matches.map(m=>m.pointer),example.expected.pointers);roundTrip(example.input);
 }
});
