import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {applyJsonPatch,generateJsonPatch,PATCH_LIMITS} from '../dist/assets/json-patch-core.js';

for(const file of ['tests.json','spec_tests.json']){
 const cases=JSON.parse(readFileSync(new URL('./fixtures/json-patch-tests/'+file,import.meta.url),'utf8'));
 for(const [i,c] of cases.entries()){
  if(!Object.hasOwn(c,'doc')||!Object.hasOwn(c,'patch'))continue;
  test(`${file} ${i+1}: ${c.comment||c.error||'independent fixture'}`,{skip:!!c.disabled},()=>{
   const source=JSON.stringify(c.doc),patch=JSON.stringify(c.patch);
   if(c.error)assert.throws(()=>applyJsonPatch(source,patch));
   else{
    const result=applyJsonPatch(source,patch);
    if(Object.hasOwn(c,'expected')){assert.equal(result.resultExists,true);assert.deepEqual(JSON.parse(result.output),c.expected);}
   }
  });
 }
}
test('test and generated verification use exact decimals and decoded strings, not IEEE-754 values',()=>{
 assert.equal(applyJsonPatch('{"n":1e500}','[{"op":"test","path":"/n","value":10e499}]').output,'{"n":1e500}');
 assert.throws(()=>applyJsonPatch('{"id":9007199254740993}','[{"op":"test","path":"/id","value":9007199254740992}]'),/Test failed/);
 const r=generateJsonPatch('{"id":9007199254740992,"n":1.2300,"s":"\\u0041"}','{"id":9007199254740993,"n":1.23,"s":"A"}');
 assert.equal(r.verified,true);assert.equal(r.patch,'[{"op":"replace","path":"/id","value":9007199254740993}]');assert.equal(r.output,'{"id":9007199254740993,"n":1.2300,"s":"\\u0041"}');
});
test('root absence is distinct from a JSON null result and root can be re-added later',()=>{
 const removed=applyJsonPatch('{"a":1}','[{"op":"remove","path":""}]');assert.equal(removed.resultExists,false);assert.equal(removed.output,null);
 assert.equal(applyJsonPatch('1','[{"op":"remove","path":""},{"op":"add","path":"","value":null}]').output,'null');
 assert.throws(()=>applyJsonPatch('1','[{"op":"remove","path":""},{"op":"replace","path":"","value":null}]'),/missing document root/);
});
test('copy has independent containers and prototype-like keys remain ordinary JSON members',()=>{
 assert.equal(applyJsonPatch('{"a":{"n":1}}','[{"op":"copy","from":"/a","path":"/b"},{"op":"replace","path":"/b/n","value":2}]').output,'{"a":{"n":1},"b":{"n":2}}');
 assert.equal(applyJsonPatch('{}','[{"op":"add","path":"/__proto__","value":{"polluted":true}},{"op":"add","path":"/constructor","value":3}]').output,'{"__proto__":{"polluted":true},"constructor":3}');
 assert.equal({}.polluted,undefined);
});
test('strict complete-source generation is independent of truncated previews and preserves scalar tokens',()=>{
 const a='{"v":0,"array":[1,2,3],"gone":true}',b='{"v":"'+'x'.repeat(800)+'","array":[1],"new":-0}';
 const r=generateJsonPatch(a,b);assert.equal(r.verified,true);assert.ok(r.patch.includes('x'.repeat(800)));assert.ok(r.output.endsWith('"new":-0}'));
 assert.deepEqual(JSON.parse(r.output),JSON.parse(b));
 for(const rules of [{arrayMode:'unordered'},{ignorePaths:['/v']}])assert.throws(()=>generateJsonPatch(a,b,rules),/strict rules/);
 assert.equal(generateJsonPatch('{"a":1}','{"a":1.0}').patch,'[]');
});
test('failure is atomic and operation, shape, output and work budgets do not publish partial results',()=>{
 const original='{"a":1}';assert.throws(()=>applyJsonPatch(original,'[{"op":"replace","path":"/a","value":2},{"op":"test","path":"/a","value":3}]'),/Operation 2/);assert.equal(original,'{"a":1}');
 assert.throws(()=>applyJsonPatch('{}',JSON.stringify(Array.from({length:201},()=>({op:'test',path:'',value:{}})))),/200 operations/);
 assert.throws(()=>generateJsonPatch('{}','{'+Array.from({length:201},(_,i)=>'"k'+i+'":0').join(',')+'}'),/200 operations/);
 const token='x'.repeat(400000),source='{"a":"'+token+'"}';const copies=JSON.stringify(Array.from({length:8},(_,i)=>({op:'copy',from:'/a',path:'/k'+i})));
 assert.throws(()=>applyJsonPatch(source,copies),/3,000,000/);
 const deep='{"a":'+'['.repeat(78)+'0'+']'.repeat(78)+'}';assert.throws(()=>applyJsonPatch(deep,'[{"op":"copy","from":"/a","path":"/a/0/0/0"}]'),/80 levels/);
 assert.equal(PATCH_LIMITS.operations,200);
});
test('empty containers count toward nesting and generated patches stay within input nesting limits',()=>{
 const document='['.repeat(80)+']'.repeat(80),pointer='/0'.repeat(79);
 assert.equal(applyJsonPatch(document,'[]').output,document);
 assert.throws(()=>applyJsonPatch(document,JSON.stringify([{op:'copy',from:pointer,path:pointer+'/-'}])),/80 levels/);
 assert.throws(()=>generateJsonPatch('null','['.repeat(79)+']'.repeat(79)),/80 levels/);
 const generated=generateJsonPatch('null','['.repeat(78)+']'.repeat(78));
 assert.equal(applyJsonPatch('null',generated.patch).output,generated.output);
});
test('published complete patch case executes and generated values match the independent expected result',()=>{
 const c=JSON.parse(readFileSync(new URL('../json-patch-case.json',import.meta.url),'utf8'));
 assert.equal(applyJsonPatch(c.left,c.validPatch).output,c.expected);
 assert.equal(generateJsonPatch(c.left,c.right).output,c.expected);
});
