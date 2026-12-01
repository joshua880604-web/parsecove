import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {csvToJson,inspectCsvColumns} from '../dist/assets/csv-core.js';
import {exactCsvNumber} from '../dist/assets/csv-columns-core.js';
const fixture=JSON.parse(readFileSync(new URL('../csv-column-case.json',import.meta.url),'utf8'));
const plain=value=>JSON.parse(JSON.stringify(value));
function config(raw,columns,options={}){const inspected=inspectCsvColumns(raw,options);return {signature:inspected.signature,columns:inspected.columns.map((column,index)=>({...column,...columns[index]}))};}
test('complete column contract preserves IDs, decodes one JSON cell, types values and drops a column',()=>{
 const columnConfig=config(fixture.input,fixture.columns,{delimiter:','});
 const result=csvToJson(fixture.input,{...fixture.options,columnConfig});
 assert.equal(result.output,fixture.expectedOutput);assert.deepEqual(plain(result.data),fixture.expected);
 assert.equal(result.mapping[0].header,'source_id');assert.equal(result.mapping[0].path,'/customer/id');assert.equal(result.mapping[3].column,4);
 assert.equal(result.columnRules.length,4);assert.equal(result.columnRules[2].empty,'null');
 const line=csvToJson(fixture.input,{...fixture.options,columnConfig,format:'jsonl'}).output;
 assert.equal(line,fixture.expected.map(row=>JSON.stringify(row)+'\n').join(''));
});
test('column signatures reject changed headers/count/mode and accept new values under the same header',()=>{
 const raw='id,qty\n001,2',columnConfig=config(raw,[{type:'string'},{type:'number'}]);
 assert.equal(csvToJson('id,qty\n002,3',{columnConfig}).data[0].qty,3);
 for(const changed of ['qty,id\n2,001','id,total\n001,2','id\n001',''])assert.throws(()=>csvToJson(changed,{columnConfig}),/headers or column count/);
 assert.throws(()=>csvToJson(raw,{headers:false,columnConfig}),/headers or column count/);
 assert.throws(()=>csvToJson(raw,{columnConfig:{...columnConfig,columns:[]}}),/every source column/);
 const headerOnly=config('id,qty',[{type:'string'},{type:'number'}]);assert.deepEqual(csvToJson('id,qty',{columnConfig:headerOnly}).data,[]);
});
test('explicit numbers require decimal-preserving serialization, finite values and safe integers',()=>{
 for(const [raw,value] of [['12.50',12.5],['-0',0],['10e-1',1],['1e-7',1e-7],['9007199254740991',9007199254740991],['0.1',0.1]])assert.equal(JSON.stringify(exactCsvNumber(raw)),JSON.stringify(value));
 for(const bad of ['001',' 2 ','','NaN','Infinity','1e500','1e-500','9007199254740993','1.0000000000000001','1e'+'9'.repeat(4096)])assert.throws(()=>exactCsvNumber(bad),undefined,bad);
 const raw='n\n1.0000000000000001';assert.throws(()=>csvToJson(raw,{columnConfig:config(raw,[{type:'number'}])}),/CSV record 2, column 1.*precision/);
 const inferred=csvToJson('n\n1.0000000000000001\n1e-500\n12.50',{infer:true});
 assert.deepEqual(plain(inferred.data),[{n:'1.0000000000000001'},{n:'1e-500'},{n:12.5}]);assert.match(inferred.note,/2 unsafe/);
});
test('empty and whitespace cells follow explicit global and per-column policies before typing',()=>{
 const raw='a,b,c\n,, ',columnConfig=config(raw,[{type:'number',empty:'null'},{empty:'string'},{type:'string'}]);
 assert.deepEqual(plain(csvToJson(raw,{columnConfig,emptyPolicy:'error'}).data),[{a:null,b:'',c:' '}]);
 assert.deepEqual(plain(csvToJson(raw,{emptyPolicy:'null'}).data),[{a:null,b:null,c:' '}]);
 assert.throws(()=>csvToJson(raw,{emptyPolicy:'error'}),/record 2, column 1.*Empty cell/);
 assert.throws(()=>csvToJson('x\n\ntrue',{skipEmpty:true,columnConfig:config('x\n\ntrue',[{type:'number'}],{skipEmpty:true})}),/record 3, column 1/);
 const blank='n\n""';assert.equal(csvToJson(blank,{columnConfig:config(blank,[{type:'number'}])}).data[0].n,'');
});
test('strict JSON cells reject duplicate keys, malformed Unicode and lossy numbers; booleans do not coerce',()=>{
 function one(value,type){const raw='x\n"'+value.replace(/"/g,'""')+'"';return csvToJson(raw,{columnConfig:config(raw,[{type}])}).data[0].x;}
 assert.deepEqual(one('{"x":[true,null,12.50]}','json'),{x:[true,null,12.5]});assert.equal(one('"\\u0041"','json'),'A');
 for(const bad of ['{"x":1,"x":2}','{"x":9007199254740993}','{"x":1.0000000000000001}','[1,]','"\\ud800"'])assert.throws(()=>one(bad,'json'),/CSV record 2, column 1/);
 for(const bad of ['TRUE','1','yes',' true '])assert.throws(()=>one(bad,'boolean'),/exact lowercase/);
 assert.equal(one('false','boolean'),false);assert.equal(one('true','string'),'true');
});
test('selection/renaming respects flat keys, nested conflicts, dense arrays and headerless rows',()=>{
 const raw='a,b,c\nx,y,z';
 assert.deepEqual(plain(csvToJson(raw,{columnConfig:config(raw,[{target:'a/b'},{include:false},{target:'__proto__'}])}).data),JSON.parse('[{"a/b":"x","__proto__":"z"}]'));
 assert.throws(()=>csvToJson(raw,{columnConfig:config(raw,[{target:'a'},{target:'a'},{include:false}])}),/duplicate targets/);
 assert.throws(()=>csvToJson(raw,{headerMode:'slash',columnConfig:config(raw,[{target:'a'},{target:'a/b'},{include:false}])}),/conflict/);
 assert.throws(()=>csvToJson(raw,{headerMode:'slash',columnConfig:config(raw,[{target:'items/1'},{include:false},{include:false}])}),/dense/);
 assert.throws(()=>csvToJson(raw,{columnConfig:config(raw,[{include:false},{include:false},{include:false}])}),/at least one/);
 assert.throws(()=>csvToJson(raw,{columnConfig:config(raw,[{target:'\ud800'},{},{}])}),/surrogate/);
 const nohead='001,true,3';assert.deepEqual(plain(csvToJson(nohead,{headers:false,columnConfig:config(nohead,[{type:'string'},{include:false},{type:'number'}],{headers:false})}).data),[['001',3]]);
 // All original columns still need valid CSV syntax and rectangular rows.
 assert.throws(()=>csvToJson('a,b,c\nx,y',{columnConfig:config(raw,[{},{include:false},{include:false}])}),/expected 3/);
});
test('nested JSON cells and aggregate selected output obey depth and value budgets',()=>{
 const object=JSON.stringify(Array(26000).fill(0)),raw='x\n"'+object+'"\n"'+object+'"';
 assert.throws(()=>csvToJson(raw,{columnConfig:config(raw,[{type:'json'}])}),/50,000/);
 const deep='['.repeat(79)+'0'+']'.repeat(79),value='x\n"'+deep+'"';
 assert.throws(()=>csvToJson(value,{columnConfig:config(value,[{type:'json'}])}),/80 levels/);
 assert.throws(()=>csvToJson('a,b\nx,y',{columnConfig:config('a,b\nx,y',[{target:'x'.repeat(4097)},{}])}),/4,096/);
});
