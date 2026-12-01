import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {parse} from '../dist/assets/vendor/papaparse.js';
import {jsonToCsv} from '../dist/assets/csv-core.js';
import {parseExpansionFields,validateExpansion} from '../dist/assets/json-csv-expand-config.js';
const fixture=JSON.parse(readFileSync(new URL('../json-csv-expand-case.json',import.meta.url),'utf8'));
const columns=[{scope:'parent',path:'/id',header:'id'},{scope:'item',path:'',header:'value'}];
const exportRows=(raw,changes={},csv={})=>jsonToCsv(raw,{objectMode:'expand',expansion:{path:'/items',empty:'keep',absent:'error',columns,...changes},newline:'\n',...csv});
const table=text=>parse(text,{skipEmptyLines:false}).data;

test('complete order fixture preserves parent provenance, source tokens and explicitly retained blank rows',()=>{
 const config=parseExpansionFields(fixture);assert.deepEqual(config.columns,fixture.columns);
 const result=jsonToCsv(fixture.input,{objectMode:'expand',expansion:config,newline:'\n'});
 assert.equal(result.output,fixture.expected);
 for(const [key,value] of Object.entries(fixture.expectedCounts))assert.equal(result.expansion[key],value,key);
 assert.equal(result.missingCells,0);assert.equal(result.nullCells,0);
 assert.deepEqual(result.columns,['source_record','item_index','order_id','customer','sku','quantity','unit_price']);
 assert.equal(jsonToCsv(fixture.input,{objectMode:'expand',expansion:config,newline:'\r\n',headers:false}).output,fixture.expected.split('\n').slice(1).join('\r\n'));
});
test('missing/null/empty policies are distinct and non-arrays never become items',()=>{
 const raw='[{"id":"a","items":[]},{"id":"b"},{"id":"c","items":null},{"id":"d","items":[1]}]';
 assert.throws(()=>exportRows(raw),/record 2: missing/);
 const kept=exportRows(raw,{absent:'keep'});assert.equal(kept.rows,4);
 assert.deepEqual(kept.expansion,{sourceRecords:4,actualItems:1,outputRows:4,emptyArrays:1,missingArrays:1,nullArrays:1,keptBlankRows:3,skippedParents:0,blankItemCells:3,path:'/items',emptyPolicy:'keep',absentPolicy:'keep',unverifiedItemPaths:[]});
 assert.deepEqual(table(kept.output).slice(1),[['1','','a',''],['2','','b',''],['3','','c',''],['4','0','d','1']]);
 const skipped=exportRows(raw,{empty:'skip',absent:'skip'});assert.equal(skipped.rows,1);assert.equal(skipped.expansion.skippedParents,3);assert.equal(table(skipped.output)[1][0],'4');
 assert.throws(()=>exportRows(raw,{empty:'error',absent:'keep'}),/record 1: empty/);
 for(const value of ['1','false','"text"','{}'])assert.throws(()=>exportRows('[{"id":1,"items":'+value+'}]',{empty:'skip',absent:'skip'}),/not an array/);
});
test('actual primitive/null items retain real indexes while other arrays remain JSON cells',()=>{
 const r=exportRows('[{"id":9007199254740993,"items":[null,-0,1e+500,"=SUM(1,2)",[1,2],{"n":1.2300}],"other":[1,2,3]}]');
 assert.equal(r.rows,6);assert.equal(r.nullCells,1);assert.equal(r.expansion.keptBlankRows,0);
 assert.deepEqual(table(r.output).slice(1).map(row=>row.slice(1)),[['0','9007199254740993',''],['1','9007199254740993','-0'],['2','9007199254740993','1e+500'],['3','9007199254740993',"'=SUM(1,2)"],['4','9007199254740993','[1,2]'],['5','9007199254740993','{"n":1.2300}']]);
 assert.equal(r.protectedCells,1);
 const other=exportRows('[{"id":1,"items":[1,2],"other":[3,4,5]}]',{columns:[{scope:'parent',path:'/other'}]});
 assert.equal(other.rows,2);assert.equal(table(other.output)[1][2],'[3,4,5]');
});
test('scoped paths and aliases handle escaped/control keys without collisions or source mutation',()=>{
 const raw='[{"a/b":[{"id":"item","x\\ny":2}],"id":"parent"}]';
 const config=parseExpansionFields({path:'"/a~1b"',parentPaths:'/id',parentHeaders:'parent_id',itemPaths:'/id\n"/x\\ny"',itemHeaders:'item_id\nnumber'});
 const r=exportRows(raw,config);assert.deepEqual(table(r.output)[1],['1','0','parent','item','2']);
 for(const columns of [[{scope:'parent',path:''}],[{scope:'item',path:'/x~2'}],[{scope:'item',path:'',header:'source_record'}],[{scope:'item',path:'/a',header:'x'},{scope:'parent',path:'/a',header:'x'}],[{scope:'item',path:'/a'},{scope:'item',path:'/a'}]])assert.throws(()=>validateExpansion({path:'/items',columns}));
 assert.throws(()=>parseExpansionFields({parentPaths:'/id',parentHeaders:'a\nb'}),/one parent header/);
 assert.throws(()=>validateExpansion({path:'',columns}),/root/);
 assert.throws(()=>validateExpansion({path:'#/items',columns}),/Pointer/);
 assert.throws(()=>validateExpansion({path:'/items',empty:'guess',columns}),/keep, skip or error/);
 assert.throws(()=>validateExpansion({path:'/items',columns:[{scope:'item',path:'',header:'\ud800'}]}),/surrogate/);
});
test('unmatched field typos block real data exports and zero-item outputs disclose unverified paths',()=>{
 const child=[{scope:'item',path:'/sku'}];
 assert.throws(()=>exportRows('[{"items":[1]}]',{columns:child}),/selected item pointer/);
 assert.throws(()=>exportRows('[{"items":[1]}]',{columns:[{scope:'parent',path:'/missing'}]}),/selected parent pointer/);
 const empty=exportRows('[{"items":[]}]',{columns:child});assert.equal(empty.rows,1);assert.deepEqual(empty.expansion.unverifiedItemPaths,['/sku']);
 const skipped=exportRows('[{"items":[]}]',{columns:child,empty:'skip'});assert.equal(skipped.output,'');assert.equal(skipped.protectedCells,0);
 assert.equal(exportRows('[]').output,'');
 assert.throws(()=>exportRows('[{"id":1,"items":[1],"bad":1,"bad":2}]'),/Duplicate/);
 assert.throws(()=>exportRows('[{"id":1,"items":[1]},null]',{absent:'skip'}),/object parent/);
});
test('protection validates custom header collisions and preserves exact delimiters/endings',()=>{
 const cols=[{scope:'parent',path:'/id',header:'=x'},{scope:'item',path:'',header:"'=x"}];
 assert.throws(()=>exportRows('[{"id":1,"items":[2]}]',{columns:cols}),/duplicate CSV headers/);
 const text=exportRows('[{"id":" +CMD","items":["a\\r\\nb"]}]',{}, {delimiter:';',newline:'\r\n'}).output;
 assert.equal(text,'"source_record";"item_index";"id";"value"\r\n"1";"0";"\' +CMD";"a\r\nb"');
 assert.equal(exportRows('[{"id":1,"items":[2]}]',{columns:cols},{protect:false}).rows,1);
});
test('row, table, column and repeated-output limits reject without partial results',()=>{
 const tooMany='[{"id":1,"items":['+Array(10001).fill('0').join(',')+']}]';
 assert.throws(()=>exportRows(tooMany),/10,000 output rows/);
 const manyColumns=Array.from({length:198},(_,index)=>({scope:'parent',path:'/p'+index}));
 const source=Object.fromEntries(Array.from({length:198},(_,i)=>['p'+i,i]));source.items=Array(1001).fill(0);
 assert.throws(()=>exportRows(JSON.stringify([source]),{columns:manyColumns}),/200,000/);
 assert.throws(()=>validateExpansion({path:'/items',columns:[...manyColumns,{scope:'item',path:''}]}),/198/);
 const repeated=JSON.stringify([{id:'x'.repeat(100000),items:Array(31).fill(0)}]);
 assert.throws(()=>exportRows(repeated),/3,000,000/);
 assert.throws(()=>validateExpansion({path:'/items',columns:[{scope:'item',path:'/'+ 'x'.repeat(4096)}]}),/4,096/);
 const paths=Array.from({length:100},(_,i)=>({scope:'item',path:'/'+i+'x'.repeat(110)}));assert.throws(()=>validateExpansion({path:'/items',columns:paths}),/20,000/);
});
