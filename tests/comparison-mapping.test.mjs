import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {decodeHTML} from 'entities';
import {compareJson} from '../dist/assets/json-document.js';
import {csvToJson} from '../dist/assets/csv-core.js';
const CASES=JSON.parse(readFileSync(new URL('../comparison-mapping-cases.json',import.meta.url),'utf8'));
const cmp=(a,b,options)=>compareJson(a,b,options);
const data=(text,opts)=>JSON.parse(csvToJson(text,opts).output);
test('complete keyed review reports both original source pointers and selected rules',()=>{
 const c=CASES.compare,r=cmp(c.left,c.right,c.options);assert.equal(r.equal,c.expected.equal);
 assert.deepEqual(r.differences.map(d=>({beforePath:d.beforePath,afterPath:d.afterPath,change:d.change,before:d.before.json,after:d.after.json})),c.expected.differences);
 assert.deepEqual(r.rules.ignoreMatches,[{path:'/updatedAt',left:true,right:true}]);assert.equal(r.rules.arrayMode,'keyed');
});
test('ignored subtrees preserve syntax validation, exact escaping and unmatched-path evidence',()=>{
 const r=cmp('{"a/b":{"~key":1},"id":1}','{"a/b":{"~key":2},"id":1}',{ignorePaths:['/a~1b/~0key','/missing']});assert.equal(r.equal,true);assert.equal(r.textIdentical,false);assert.deepEqual(r.rules.ignoreMatches[1],{path:'/missing',left:false,right:false});
 assert.equal(cmp('{}','{"added":1}',{ignorePaths:['/added']}).equal,true);
 assert.throws(()=>cmp('{"ignore":{"x":1,"x":2}}','{}',{ignorePaths:['/ignore']}),/Duplicate/);
 for(const path of ['','#/a','a','/a~2','/a~'])assert.throws(()=>cmp('{}','{}',{ignorePaths:[path]}));
 assert.throws(()=>cmp('{}','{}',{ignorePaths:Array(101).fill('/x')}),/100/);
 assert.throws(()=>cmp('[1]','[2]',{arrayMode:'unordered',ignorePaths:['/0']}),/Per-index/);
});
test('unordered arrays are typed multisets including nested arrays and duplicate counts',()=>{
 assert.equal(cmp('[{"x":1.0,"a":[1,2]},"1",1]','[1,"1",{"a":[2,1],"x":1e0}]',{arrayMode:'unordered'}).equal,true);
 const r=cmp('[1,1,2]','[2,1]',{arrayMode:'unordered'});assert.deepEqual(r.differences.map(d=>[d.change,d.beforePath,d.afterPath]),[['removed','/1',null]]);
 assert.equal(cmp('["1"]','[1]',{arrayMode:'unordered'}).differences.length,2);
 assert.equal(cmp('[9007199254740992]','[9007199254740993]',{arrayMode:'unordered'}).equal,false);
 const capped=cmp('[1,2,3]','[4,5,6]',{arrayMode:'unordered',maxDifferences:1});assert.equal(capped.limited,true);assert.equal(capped.equal,false);
});
test('unordered policy agrees with independently counted values across permutations and deletions',()=>{
 const corpus=[null,true,false,0,-1,1,'1','a:b','[1,2]',[],[1,2],[2,1],{a:1,b:2},{b:2,a:1},{a:'1'},['x','x']];
 const canonical=value=>Array.isArray(value)?['array',value.map(canonical).sort((a,b)=>JSON.stringify(a).localeCompare(JSON.stringify(b)))]:value&&typeof value==='object'?['object',Object.keys(value).sort().map(key=>[key,canonical(value[key])])]:[typeof value,value];
 const signature=value=>JSON.stringify(canonical(value));
 for(let seed=0;seed<80;seed++){
  const left=Array.from({length:1+seed%9},(_,i)=>corpus[(seed*7+i*i*3+i)%corpus.length]);
  const right=left.slice().reverse();
  if(seed%3===0)right.pop();
  else if(seed%3===1)right.push(corpus[(seed+5)%corpus.length]);
  const counts=values=>{const m=new Map();for(const value of values){const key=signature(value);m.set(key,(m.get(key)||0)+1);}return m;};
  const a=counts(left),b=counts(right),equal=a.size===b.size&&[...a].every(([key,n])=>b.get(key)===n);
  assert.equal(cmp(JSON.stringify(left),JSON.stringify(right),{arrayMode:'unordered'}).equal,equal,`seed ${seed}`);
 }
});
test('keyed array rules validate keys, preserve nested ordering and support root arrays',()=>{
 const options={arrayMode:'keyed',arrayPath:'',arrayKey:'/id'};
 const r=cmp('[{"id":"a","n":1},{"id":"b","n":2}]','[{"id":"b","n":3},{"id":"a","n":1}]',options);assert.equal(r.differences[0].beforePath,'/1/n');assert.equal(r.differences[0].afterPath,'/0/n');
 assert.equal(cmp('[{"id":1}]','[{"id":"1"}]',options).differences.length,2);
 for(const input of ['[{"id":1},{"id":1.0}]','[{"id":null}]','[{}]','[1]'])assert.throws(()=>cmp(input,'[]',options));
 assert.throws(()=>cmp('{}','{}',{arrayMode:'keyed',arrayPath:'/typo',arrayKey:'/id'}),/not found/);
 assert.throws(()=>cmp('{"items":[]}','{"items":[]}',{arrayMode:'keyed',ignorePaths:['/items']}),/cannot also/);
 const nested=cmp('[{"id":"a","tags":[1,2]}]','[{"id":"a","tags":[2,1]}]',options);assert.equal(nested.differences.length,2);
});
test('nested CSV case matches the complete independent expectation in JSON and JSONL',()=>{
 const c=CASES.csv,r=csvToJson(c.input,c.options);assert.equal(r.output,c.expected);assert.equal(r.mapping[2].path,'/orders/0/sku');assert.equal(r.mapping[2].column,3);
 const line=csvToJson(c.input,{...c.options,format:'jsonl'}).output;assert.ok(line.endsWith('\n'));assert.deepEqual(JSON.parse(line),JSON.parse(c.expected)[0]);
});
test('flat mode stays literal; slash and pointer headers explicitly reconstruct containers',()=>{
 assert.deepEqual(data('a/b\nx\n'),[{'a/b':'x'}]);
 assert.deepEqual(data('/a~1b,/a/b,/~0\nx,y,z\n',{headerMode:'pointer',delimiter:','}),[{'a/b':'x',a:{b:'y'},'~':'z'}]);
 assert.deepEqual(data('items/1/name,items/0/name\nB,A\n',{headerMode:'slash',delimiter:','}),[{items:[{name:'A'},{name:'B'}]}]);
 assert.deepEqual(data('01\nx',{headerMode:'slash'}),[{'01':'x'}]);
});
test('nested inference remains opt-in; row grouping and null-filled holes are never guessed',()=>{
 const raw='user/id,active,qty\n001,false,2\n001,true,3\n';
 assert.equal(data(raw,{headerMode:'slash',delimiter:','}).length,2);
 const typed=data(raw,{headerMode:'slash',delimiter:',',infer:true});assert.equal(typed[0].user.id,'001');assert.equal(typed[0].active,false);assert.equal(typed[0].qty,2);
 assert.throws(()=>data('items/1/name\nx',{headerMode:'slash'}),/dense/);
 assert.throws(()=>data('items/0/name,items/key\nx,y',{headerMode:'slash',delimiter:','}),/mix/);
});
test('mapping conflicts, invalid paths and expansion budgets fail before output is built',()=>{
 for(const header of ['a,a/b','a/b,a','a/0,a/0/b'])assert.throws(()=>csvToJson(header+'\nx,y',{headerMode:'slash',delimiter:','}),/conflict/);
 assert.throws(()=>csvToJson('/a\nx',{headerMode:'slash'}),/relative/);
 assert.throws(()=>csvToJson('a\nx',{headerMode:'pointer'}),/Pointer/);
 assert.throws(()=>csvToJson('a\nx',{headerMode:'pointer',headers:false}),/requires/);
 assert.throws(()=>csvToJson(Array(21).fill('a').join('/')+'\nx',{headerMode:'slash'}),/20 segments/);
 const deep=Array(20).fill('a').join('/'),large=deep+'\n'+Array(2000).fill('x').join('\n');assert.throws(()=>csvToJson(large,{headerMode:'slash'}),/50,000/);
});
test('special property names stay data without modifying object prototypes',()=>{
 const r=data('__proto__/polluted,constructor/prototype/x\nyes,z',{headerMode:'slash',delimiter:','});assert.equal(r[0].__proto__.polluted,'yes');assert.equal({}.polluted,undefined);
 assert.equal(cmp('{"__proto__":1}','{"__proto__":2}',{ignorePaths:['/__proto__']}).equal,true);
});
test('rendered cases contain complete data and exact independently specified results',()=>{
 for(const [slug,pairs] of [['json-compare',[['compare-keyed-left',CASES.compare.left],['compare-keyed-right',CASES.compare.right],['compare-keyed-expected',JSON.stringify(CASES.compare.expected,null,2)]]],['csv-to-json',[['csv-nested-input',CASES.csv.input],['csv-nested-expected',CASES.csv.expected]]]]){
  const html=readFileSync(new URL(`../dist/${slug}/index.html`,import.meta.url),'utf8');
  for(const [id,value] of pairs){const match=html.match(new RegExp(`<pre id="${id}"[^>]*><code>([\\s\\S]*?)</code></pre>`));assert.ok(match,id);assert.equal(decodeHTML(match[1]),value);}
 }
});
