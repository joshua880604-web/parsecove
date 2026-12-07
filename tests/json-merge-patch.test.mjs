import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {applyJsonMergePatch,generateJsonMergePatch} from '../dist/assets/json-merge-patch-core.js';
import {applyJsonPatch} from '../dist/assets/json-patch-core.js';
import {formatPatchForEditing} from '../dist/assets/json-value-model.js';

const fixtures=JSON.parse(readFileSync(new URL('./fixtures/rfc7396-appendix-a.json',import.meta.url),'utf8'));
for(const [i,[original,patch,expected]] of fixtures.cases.entries())test(`RFC 7396 Appendix A case ${i+1}: apply and independently expected generation`,()=>{
 const left=JSON.stringify(original),right=JSON.stringify(expected);
 assert.deepEqual(JSON.parse(applyJsonMergePatch(left,JSON.stringify(patch)).output),expected);
 const generated=generateJsonMergePatch(left,right);assert.equal(generated.verified,true);
 assert.deepEqual(JSON.parse(applyJsonMergePatch(left,generated.patch).output),expected);
});
test('the complete published case retains a large ID, an existing null and the full replacement array',()=>{
 const c=JSON.parse(readFileSync(new URL('../json-merge-patch-case.json',import.meta.url),'utf8'));
 const generated=generateJsonMergePatch(c.left,c.right);assert.equal(generated.patch,c.patch);assert.equal(generated.output,c.expected);
 assert.equal(applyJsonMergePatch(c.left,c.patch).output,c.expected);assert.equal(generated.summary.deletedMembers,1);assert.equal(generated.summary.arrayReplacements,1);
 assert.throws(()=>generateJsonMergePatch(c.nullLeft,c.nullRight),/JSON null at "\/status"/);
});
test('null is deletion only as a merge-object member; existing null and array null values remain JSON values',()=>{
 assert.equal(applyJsonMergePatch('{"e":null,"a":1}','{}').output,'{"e":null,"a":1}');
 assert.equal(applyJsonMergePatch('{"a":1}','null').output,'null');
 assert.equal(applyJsonMergePatch('{"a":1}','{"a":null,"absent":null}').output,'{}');
 assert.equal(applyJsonMergePatch('{"a":1}','{"a":[null,{"v":null}]}').output,'{"a":[null,{"v":null}]}');
 assert.equal(generateJsonMergePatch('{"e":null,"a":1}','{"e":null,"a":2}').patch,'{"a":2}');
 assert.equal(generateJsonMergePatch('{"e":{"v":null,"a":1}}','{"e":{"v":null,"a":2}}').patch,'{"e":{"a":2}}');
 for(const [left,right] of [['{}','{"x":null}'],['{"x":1}','{"x":null}'],['null','{"x":{"v":null}}'],['{"x":{"v":1}}','{"x":{"v":null}}']])assert.throws(()=>generateJsonMergePatch(left,right),/Use JSON Patch instead/);
});
test('empty object coerces non-objects; empty object leaves an existing object unchanged',()=>{
 for(const raw of ['null','false','[]','3','"text"'])assert.equal(applyJsonMergePatch(raw,'{}').output,'{}');
 assert.equal(applyJsonMergePatch('{"keep":1}','{}').output,'{"keep":1}');
 assert.equal(generateJsonMergePatch('null','{}').patch,'{}');
 assert.equal(generateJsonMergePatch('{"x":[1]}','{"x":{}}').patch,'{"x":{}}');
 assert.equal(applyJsonMergePatch('null','{"a":{"b":null}}').output,'{"a":{}}');
});
test('full arrays replace; an RFC 6902-looking array is literal data, without automatic format detection',()=>{
 const operations='[{"op":"remove","path":"/a"}]';
 assert.equal(applyJsonMergePatch('{"a":1}',operations).output,operations);
 assert.equal(applyJsonPatch('{"a":1}',operations).output,'{}');
 assert.equal(applyJsonMergePatch('{"list":[1,2]}','{"list":[9]}').output,'{"list":[9]}');
});
test('source number tokens, escapes, empty and prototype-like keys stay exact and distinct',()=>{
 assert.equal(applyJsonMergePatch('{"id":9007199254740993}','{"n":1e+500,"s":"\\u0041","":-0}').output,'{"id":9007199254740993,"n":1e+500,"s":"\\u0041","":-0}');
 assert.equal(generateJsonMergePatch('{"v":1e500}','{"v":10e499}').patch,'{}');
 assert.equal(generateJsonMergePatch('{"v":9007199254740992}','{"v":9007199254740993}').output,'{"v":9007199254740993}');
 assert.equal(applyJsonMergePatch('{}','{"__proto__":{"polluted":true},"constructor":2}').output,'{"__proto__":{"polluted":true},"constructor":2}');assert.equal({}.polluted,undefined);
 assert.throws(()=>generateJsonMergePatch('{}','{"a/b":{"~key":null}}'),/a~1b\/~0key/);
});
test('invalid inputs and custom comparison rules never produce partial patches',()=>{
 for(const raw of ['{"a":1,"a":2}','{"a":1,}','{"v":"\\ud800"}',''])assert.throws(()=>applyJsonMergePatch('{}',raw));
 for(const rules of [{arrayMode:'unordered'},{arrayMode:'keyed'},{ignorePaths:['/x']}])assert.throws(()=>generateJsonMergePatch('{}','{}',rules),/strict rules/);
 assert.throws(()=>applyJsonMergePatch('{}','"'+'x'.repeat(1000000)+'"'),/1,000,000/);
 assert.throws(()=>applyJsonMergePatch('['.repeat(81)+']'.repeat(81),'{}'),/80 levels/);
 const deep='['.repeat(80)+']'.repeat(80);assert.equal(applyJsonMergePatch('null',deep).output,deep);
 const token='x'.repeat(600000),left='{"before":"'+token+'"}',patch='{"after":"'+token+'"}';
 assert.equal(applyJsonMergePatch(left,patch).output.length,1200024);
});
test('a valid patch stays editable when indentation would exceed document or output limits',()=>{
 const raw='['.repeat(40)+Array(40000).fill('0').join(',')+']'.repeat(40);
 assert.equal(formatPatchForEditing(raw),raw);
 assert.match(formatPatchForEditing('{"n":9007199254740993}'),/\n  "n": 9007199254740993\n/);
});
