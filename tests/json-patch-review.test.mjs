import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {applyJsonPatch,generateJsonPatch} from '../dist/assets/json-patch-core.js';
import {applyJsonMergePatch,generateJsonMergePatch} from '../dist/assets/json-merge-patch-core.js';
import {reviewPatchResult,PATCH_REVIEW_LIMITS} from '../dist/assets/json-patch-review.js';
import {createJsonValueContext} from '../dist/assets/json-value-model.js';
import {patchReviewMetadata} from '../dist/assets/json-patch-review-ui.js';

test('published examples have independent expected final change paths',()=>{
 for(const [name,generate] of [['json-patch-case',generateJsonPatch],['json-merge-patch-case',generateJsonMergePatch]]){
  const c=JSON.parse(readFileSync(new URL('../'+name+'.json',import.meta.url),'utf8')),r=generate(c.left,c.right).review;
  assert.equal(r.changedPaths,c.expectedReview.changedPaths);assert.deepEqual(r.rows.map(row=>[row.path,row.kind]),c.expectedReview.paths);
 }
});

test('initial-to-final paths distinguish removal, array changes, exact numbers, types and additions',()=>{
 const left='{"drop":{"a":1},"arr":[1,2],"number":9007199254740992,"nil":null}';
 const patch='[{"op":"remove","path":"/drop"},{"op":"replace","path":"/arr","value":[1,9,2]},{"op":"replace","path":"/number","value":9007199254740993},{"op":"replace","path":"/nil","value":"null"},{"op":"add","path":"/new","value":true}]';
 const r=applyJsonPatch(left,patch).review;
 assert.equal(r.comparisonComplete,true);assert.equal(r.changedPaths,5);
 assert.deepEqual(r.rows.map(x=>[x.path,x.kind]),[['/drop','removed'],['/arr','arrayChanged'],['/number','changed'],['/nil','typeChanged'],['/new','added']]);
 assert.equal(r.rows[0].after.exists,false);assert.equal(r.rows[2].after.preview,'9007199254740993');
 assert.deepEqual([r.rows[3].before.type,r.rows[3].before.preview,r.rows[3].after.type,r.rows[3].after.preview],['null','null','string','"null"']);
 assert.equal(r.rows[4].before.exists,false);
});
test('root removal leaves no document, while replacing the root with null creates a real JSON value',()=>{
 const removed=applyJsonPatch('{"x":1}','[{"op":"remove","path":""}]').review.rows[0];
 assert.equal(removed.path,'');assert.equal(removed.kind,'removed');assert.equal(removed.after.exists,false);
 const nulled=applyJsonMergePatch('{"x":1}','null').review.rows[0];
 assert.equal(nulled.path,'');assert.equal(nulled.kind,'typeChanged');assert.equal(nulled.after.exists,true);assert.equal(nulled.after.preview,'null');
 const emptyKey=applyJsonMergePatch('{"":1}','{"":2}').review.rows[0];assert.equal(emptyKey.path,'/');
});
test('intermediate writes, tests and semantic-equivalent spellings do not become false final changes',()=>{
 const operations='[{"op":"add","path":"/temp","value":true},{"op":"test","path":"/temp","value":true},{"op":"remove","path":"/temp"},{"op":"replace","path":"/n","value":1.0},{"op":"replace","path":"/s","value":"\\u0041"}]';
 const result=applyJsonPatch('{"n":1,"s":"A"}',operations);assert.equal(result.operations,5);assert.equal(result.review.changedPaths,0);assert.deepEqual(result.review.rows,[]);
 assert.equal(generateJsonMergePatch('{"n":-0}','{"n":0}').review.changedPaths,0);
});
test('both generators expose the same value review for the same complete desired state',()=>{
 const left='{"a/b":{"~key":1},"list":[1,2],"gone":true}',right='{"a/b":{"~key":2},"list":[2,1],"new":{"name":"Ada"}}';
 const a=generateJsonPatch(left,right).review,b=generateJsonMergePatch(left,right).review;
 assert.deepEqual(a.rows,b.rows);assert.equal(a.rows[0].path,'/a~1b/~0key');assert.equal(a.changedPaths,4);
});
test('complete comparison counts continue beyond the 200 listed paths',()=>{
 const patch=JSON.stringify(Object.fromEntries(Array.from({length:501},(_,i)=>['field'+i,i])));
 const r=applyJsonMergePatch('{}',patch).review;assert.equal(r.comparisonComplete,true);assert.equal(r.changedPaths,501);assert.equal(r.rows.length,200);assert.equal(r.rowsLimited,true);assert.equal(r.counts.added,501);
 assert.equal(r.rows.at(-1).path,'/field199');
});
test('serialized review rows have their own cap; full comparison and complete results remain available',()=>{
 const patch=JSON.stringify(Object.fromEntries(Array.from({length:150},(_,i)=>['x'.repeat(3900)+i,i])));
 const result=applyJsonMergePatch('{}',patch),r=result.review;
 assert.equal(r.comparisonComplete,true);assert.equal(r.changedPaths,150);assert.ok(r.rows.length<150);assert.equal(r.rowsLimited,true);
 assert.ok(JSON.stringify(r.rows).length<=PATCH_REVIEW_LIMITS.serializedRows);
 assert.deepEqual(JSON.parse(result.output),JSON.parse(patch));assert.equal(r.rows[0].path.length,3902);
});
test('value and path previews never truncate complete artifacts or split Unicode surrogate pairs',()=>{
 const token='x'.repeat(498)+'😀'+'z'.repeat(1000),raw='{"value":'+JSON.stringify(token)+'}';
 const result=applyJsonMergePatch('{}',raw),row=result.review.rows[0];assert.equal(row.after.previewClipped,true);assert.ok(row.after.preview.length<=500);assert.ok(!/[\uD800-\uDBFF]$/.test(row.after.preview));assert.equal(result.output,raw);
 const key='a'.repeat(5000),long=applyJsonMergePatch('{}',JSON.stringify({[key]:1}));assert.equal(long.review.rows[0].path,null);assert.equal(long.review.rows[0].pathPreview.length,160);assert.equal(long.review.comparisonComplete,true);assert.equal(JSON.parse(long.output)[key],1);
});
test('review reads the successful private result even when its complete output exceeds the 1M input limit',()=>{
 const value='x'.repeat(600000),left='{"before":"'+value+'"}',patch='{"after":"'+value+'"}';
 const r=applyJsonMergePatch(left,patch);assert.ok(r.output.length>1000000);assert.equal(r.review.comparisonComplete,true);assert.equal(r.review.changedPaths,1);assert.equal(r.review.rows[0].path,'/after');assert.equal(r.review.rows[0].after.previewClipped,true);
});
test('default action metadata omits value/path rows; explicit preview reports retain their clipped-data labels',()=>{
 const review=applyJsonMergePatch('{}','{"private":"DO_NOT_ADD_TO_ACTION_METADATA"}').review;
 assert.equal(JSON.stringify(patchReviewMetadata(review)).includes('DO_NOT_ADD_TO_ACTION_METADATA'),false);
 assert.ok(JSON.stringify(review).includes('DO_NOT_ADD_TO_ACTION_METADATA'));
 const c=createJsonValueContext(),incomplete=reviewPatchResult('invalid',c.parse('{}','Result'));
 assert.equal(incomplete.comparisonComplete,false);assert.equal(incomplete.changedPaths,null);assert.ok(incomplete.reason);
});
