import test from 'node:test';
import assert from 'node:assert/strict';
import {queryJsonPath,JSONPATH_LIMITS} from '../dist/assets/jsonpath-core.js';

const source='{"orders":[{"id":9007199254740993,"price":12.50,"status":"failed","tags":["a","b"]},{"id":2,"price":0,"status":"ok"},{"id":1e+500,"price":14,"status":"failed"}],"a/b":{"~key":-0},"empty":null}';
const values=(query,raw=source)=>queryJsonPath(raw,query).matches.map(m=>m.source);
test('selection returns exact source tokens and escaped JSON Pointer provenance',()=>{
 assert.deepEqual(values('$.orders[*].id'),['9007199254740993','2','1e+500']);
 assert.deepEqual(values('$..price'),['12.50','0','14']);
 const r=queryJsonPath(source,"$['a/b']['~key']");assert.equal(r.matches[0].pointer,'/a~1b/~0key');assert.equal(r.output,'[\n-0\n]');
 assert.deepEqual(values('$..id'),['9007199254740993','2','1e+500']);
 assert.deepEqual(values('$["orders"][0]["tags"][-1]'),['"b"']);
 assert.deepEqual(values('$.absent'),[]);assert.equal(queryJsonPath('false','$').output,'[\nfalse\n]');
});
test('array slices have explicit forward, backward and negative bound behavior',()=>{
 const raw='[0,1,2,3,4]';
 for(const [query,expected] of [['$[1:4]',['1','2','3']],['$[::-1]',['4','3','2','1','0']],['$[-3:]',['2','3','4']],['$[:-1]',['0','1','2','3']],['$[4:0:-2]',['4','2']],['$[100:200]',[]],['$[-100:2]',['0','1']],['$[1:1]',[]]])assert.deepEqual(values(query,raw),expected,query);
 assert.throws(()=>values('$[::0]',raw),/nonzero/);
});
test('scalar filters compare decimal numbers exactly, including huge exponents and negative zero',()=>{
 assert.deepEqual(values('$.orders[?(@.id > 9007199254740992)].id'),['9007199254740993','1e+500']);
 assert.deepEqual(values('$.orders[?(@.status == "failed" && @.price >= 13)].id'),['1e+500']);
 assert.deepEqual(values('$.orders[?(@.status == "ok" || @.price > 13)].id'),['2','1e+500']);
 assert.deepEqual(values('$[?(@ == 1.0)]','[1,1.0,10e-1,0.1,1e+500]'),['1','1.0','10e-1']);
 assert.deepEqual(values('$[?(@ < 0)]','[-1e+100000000000000000000,0,-0,1e-100000000000000000000]'),['-1e+100000000000000000000']);
 assert.deepEqual(values('$[?(@ == 0)]','[0,-0,0.000,1e-500]'),['0','-0','0.000']);
 assert.deepEqual(values('$[?(@.price > $.limit)].price','{"limit":10,"a":{"price":12},"b":{"price":9}}'),['12']);
});
test('existence means present, not truthy; null, missing, Unicode ordering and grouping are separate',()=>{
 const raw='[{"x":false},{"x":null},{"x":0},{"x":""},{}]';
 assert.equal(queryJsonPath(raw,'$[?(@.x)]').count,4);assert.equal(queryJsonPath(raw,'$[?(!@.x)]').count,1);
 assert.equal(queryJsonPath(raw,'$[?(@.x == null)]').count,1);assert.equal(queryJsonPath(raw,'$[?(@.x == @.absent)]').count,1);
 assert.deepEqual(values('$.orders[?((@.price == 0 || @.price > 13) && !@.tags)].id'),['2','1e+500']);
 assert.deepEqual(values('$[?(@ > "\\ue000")]','["\\ue000","😀"]'),['"😀"']);
 assert.deepEqual(values("$[?(@['a\\'b'] == 'x')]",'[{"a\'b":"x"}]'),['{"a\'b":"x"}']);
});
test('source ranges include BOM and account for original CRLF versus textarea positions',()=>{
 const raw='\ufeff{\r\n  "id": 9007199254740993,\r\n  "v": "\\u0041"\r\n}',r=queryJsonPath(raw,'$.v').matches[0];
 assert.equal(raw.slice(r.start,r.end),'"\\u0041"');assert.equal(r.line,3);assert.equal(r.column,8);
 assert.equal(raw.replace(/\r\n?/g,'\n').slice(r.editorStart,r.editorEnd),'"\\u0041"');
 assert.deepEqual(values("$['\\u0069d']",raw),['9007199254740993']);
});
test('invalid JSON, unsupported syntax and executable expressions fail without evaluating code',()=>{
 for(const query of ['$.x()', '$[0,1]','$[?(@.x =~ /x/)]','$[?((globalThis.bad=true))]','$[?(@.x + 1 > 2)]','$[(@.length-1)]','$["\\ud800"]','$[9007199254740993]','@.x','$...id'])assert.throws(()=>queryJsonPath(source,query),undefined,query);
 for(const raw of ['{"x":1,"\\u0078":2}','{"x":1,}','{"x":"\\ud800"}'])assert.throws(()=>queryJsonPath(raw,'$'));
 assert.equal(globalThis.bad,undefined);assert.throws(()=>values('$[?(@ == null)]','[{}]'),/scalar/);
 assert.throws(()=>values('$'.repeat(JSONPATH_LIMITS.query+1)),/4,096/);
});
test('complete outputs and intermediate matches have budgets rather than silent truncation',()=>{
 assert.throws(()=>values('$[*]','['+'0,'.repeat(10000)+'0]'),/10,000/);
 const raw='{"x":"'+'a'.repeat(600000)+'"}';
 assert.throws(()=>values('$'+'.x'.repeat(65),raw),/64 segments/);
 const keys=Array.from({length:1200},(_,i)=>'"k'+i+'":'+i).join(',');
 assert.throws(()=>values('$[?($.missing)]','{'+keys+'}'),/work budget/);
 const overlapping='{"x":'.repeat(6)+'"'+'a'.repeat(600000)+'"'+'}'.repeat(6);
 assert.throws(()=>values('$..*',overlapping),/output budget/);
});
