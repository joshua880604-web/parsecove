import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {parse} from '../dist/assets/vendor/papaparse.js';
import {jsonToCsv,inspectJsonCsv} from '../dist/assets/csv-core.js';
import {parseCsvSelection} from '../dist/assets/json-csv-selection.js';
import {createJsonlCsvEncoder} from '../dist/assets/jsonl-csv-core.js';
const fixture=JSON.parse(readFileSync(new URL('../json-csv-case.json',import.meta.url),'utf8'));
const table=output=>parse(output,{header:false,skipEmptyLines:true}).data;
test('complete selected export retains numeric tokens, chosen order and headers with no final LF',()=>{
 const selection=parseCsvSelection(fixture.pointers,fixture.headers);assert.deepEqual(selection,fixture.selection);
 const r=jsonToCsv(fixture.input,{objectMode:'selected',selection,newline:'\n'});assert.equal(r.output,fixture.expected);assert.equal(r.rows,2);assert.equal(r.missingCells,0);
 assert.deepEqual(table(r.output)[1],['Ada','9007199254740993','A-1','1e+500']);
 assert.equal(jsonToCsv(fixture.input,{objectMode:'selected',selection,newline:'\n',headers:false}).output,fixture.expected.split('\n').slice(1).join('\n'));
});
test('top-level and positional array exports retain all number spellings and source field order',()=>{
 const raw='[{"2":9007199254740993,"1":1e+500,"n":-0,"s":"\\u0041"},{"new":1.2300}]';
 assert.equal(jsonToCsv(raw,{newline:'\n'}).output,'"2","1","n","s","new"\n"9007199254740993","1e+500","-0","A",""\n"","","","","1.2300"');
 assert.equal(jsonToCsv('[[9007199254740993,1e+500,-0,"\\u0041"]]',{newline:'\n'}).output,'"9007199254740993","1e+500","-0","A"');
 assert.throws(()=>jsonToCsv('[[{},1]]'),/Nested/);
 assert.equal(table(jsonToCsv('[[{"n":9007199254740993},[1e+500]]]',{nested:true}).output)[0][0],'{"n":9007199254740993}');
});
test('flattening escapes real path segments, preserves arrays/empty objects and never multiplies rows',()=>{
 const raw='[{"a/b":1,"a":{"b":2},"~":{},"items":[{"x":3}],"__proto__":"safe"},{"a":null}]';
 const result=jsonToCsv(raw,{objectMode:'flatten',newline:'\n'}),rows=table(result.output);
 assert.deepEqual(rows[0],['/a~1b','/a/b','/~0','/items','/__proto__','/a']);assert.equal(rows.length,3);
 assert.deepEqual(rows[1],['1','2','{}','[{"x":3}]','safe','']);assert.equal({}.polluted,undefined);
 assert.deepEqual(inspectJsonCsv(raw,{objectMode:'flatten'}).columns.map(c=>c.path),rows[0]);
 const source='[{"a/b":1,"":2,"a~1":3}]';assert.deepEqual(inspectJsonCsv(source).columns,[{path:'/a~1b',header:'a/b'},{path:'/',header:''},{path:'/a~01',header:'a~1'}]);
 assert.throws(()=>jsonToCsv('[[1]]',{objectMode:'flatten'}),/object records/);
});
test('selected pointers distinguish null/missing/empty counts and reject entirely unmatched paths',()=>{
 const selection=[{path:'/a',header:'a'}],r=jsonToCsv('[{"a":null},{},{"a":""}]',{objectMode:'selected',selection,newline:'\n'});
 assert.equal(r.nullCells,1);assert.equal(r.missingCells,1);assert.equal(r.output,'"a"\n""\n""\n""');assert.deepEqual(parse(r.output,{header:false,skipEmptyLines:false}).data,[['a'],[''],[''],['']]);
 assert.throws(()=>jsonToCsv('[{"a":1}]',{objectMode:'selected',selection:[{path:'/absent'}]}),/not found in any record/);
 assert.equal(jsonToCsv('[]',{objectMode:'selected',selection}).output,'');
 const nested=jsonToCsv('[{"items":[{"sku":"001"}]}]',{objectMode:'selected',selection:[{path:'/items/0/sku'}]});assert.equal(table(nested.output)[1][0],'001');
 assert.throws(()=>jsonToCsv('[{"items":[1]}]',{objectMode:'selected',selection:[{path:'/items/01'}]}),/not found/);
});
test('selection syntax supports escaped and JSON-quoted control-character paths without JSONPath evaluation',()=>{
 const selection=parseCsvSelection('"/a\\nb"\n/\n/a~1b','"line\\nheader"\nempty_key\nslash');
 assert.equal(table(jsonToCsv('[{"a\\nb":1,"":2,"a/b":3}]',{objectMode:'selected',selection}).output)[1].join(','),'1,2,3');
 for(const [paths,headers] of [['',''],['""',''],['#/a',''],['/a~2',''],['/a\n/a',''],['/a\n/b','same\nsame'],['/a\n/b','only_one'],['/a','"\\ud800"'],['/a','""']])assert.throws(()=>parseCsvSelection(paths,headers));
 assert.throws(()=>parseCsvSelection('/a'.repeat(3000)),/4,096/);
 assert.throws(()=>parseCsvSelection(Array.from({length:201},(_,i)=>'/k'+i).join('\n')),/200/);
 const many=Array.from({length:100},(_,i)=>'/'+i+'x'.repeat(110)).join('\n');assert.throws(()=>parseCsvSelection(many),/20,000/);
});
test('header protection is checked after aliases and numeric cells are not treated as formulas',()=>{
 const selection=[{path:'/a',header:'=header'},{path:'/n',header:'number'}];
 const safe=jsonToCsv('[{"a":" +CMD","n":-2}]',{objectMode:'selected',selection});assert.equal(safe.protectedCells,2);assert.deepEqual(table(safe.output),[["'=header",'number'],["' +CMD",'-2']]);
 const collide=[{path:'/a',header:'=x'},{path:'/n',header:"'=x"}];assert.throws(()=>jsonToCsv('[{"a":1,"n":2}]',{objectMode:'selected',selection:collide}),/duplicate CSV headers/);
 assert.equal(table(jsonToCsv('[{"a":1,"n":2}]',{objectMode:'selected',selection:collide,protect:false}).output).length,2);
 assert.equal(jsonToCsv('[{"x":"\\n=CMD"}]').protectedCells,1);
});
test('selection never skips syntax validation, record shape checks or export budgets',()=>{
 const selection=[{path:'/a'}],options={objectMode:'selected',selection};
 for(const raw of ['[{"a":1,"bad":1,"bad":2}]','[{"a":1},null]','[{"a":1,}]','[{"a":1,"bad":"\\ud800"}]'])assert.throws(()=>jsonToCsv(raw,options));
 const wide=JSON.stringify([Object.fromEntries(Array.from({length:201},(_,i)=>['k'+i,i]))]);assert.throws(()=>jsonToCsv(wide),/200 columns/);assert.equal(table(jsonToCsv(wide,{objectMode:'selected',selection:[{path:'/k200'}]}).output)[1][0],'200');
 assert.throws(()=>jsonToCsv(JSON.stringify(Array.from({length:2000},(_,i)=>({['k'+i%101]:i})))),/200,000/);
 const encoder=createJsonlCsvEncoder({selection:[{path:'/a'}]});assert.throws(()=>encoder.start(1),/not found/);
});
