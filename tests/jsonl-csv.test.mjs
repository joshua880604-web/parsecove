import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {decodeHTML} from 'entities';
import {parse} from '../dist/assets/vendor/papaparse.js';
import {inspectJsonl} from '../dist/assets/jsonl-core.js';
import {createJsonlCsvExport} from '../dist/assets/jsonl-csv-core.js';
const convert=(raw,options)=>createJsonlCsvExport(inspectJsonl(raw),options);
test('complete published flattened case retains exact numeric tokens and quotes',()=>{
 const input='{"id":"001","user":{"name":"Ada"},"amount":9007199254740993}\n{"id":"002","user":{"name":"Lin, Mei"},"active":true}\n';
 const expected='"/id","/user/name","/amount","/active"\n"001","Ada","9007199254740993",""\n"002","Lin, Mei","","true"\n';
 const r=convert(input,{columns:'flatten',newline:'\n'});assert.equal(r.output,expected);assert.equal(r.missingCells,2);assert.deepEqual(r.columns,['/id','/user/name','/amount','/active']);
 const html=readFileSync(new URL('../dist/jsonl-viewer/index.html',import.meta.url),'utf8');
 for(const [id,value] of [['jsonl-csv-case-input',input],['jsonl-csv-case-result',expected]]){const match=html.match(new RegExp(`<pre id="${id}"[^>]*><code>([\\s\\S]*?)</code></pre>`));assert.ok(match);assert.equal(decodeHTML(match[1]),value);}
});
test('CSV parsing independently recovers Unicode, quotes, control line endings and long number spellings',()=>{
 const raw='{"id":9007199254740993,"n":1e+500,"minus":-0,"text":"one\\r\\ntwo, \\"ok\\" 😀"}\n';
 const r=convert(raw),p=parse(r.output,{header:false,skipEmptyLines:true});assert.equal(p.errors.length,0);assert.deepEqual(p.data[1],['9007199254740993','1e+500','-0','one\r\ntwo, "ok" 😀']);
});
test('flattening escapes path keys, retains arrays and empty objects and resists property collisions',()=>{
 const r=convert('{"a/b":1,"a":{"b":2},"~":{},"list":[9007199254740993],"__proto__":"x"}\n',{columns:'flatten'});
 assert.deepEqual(r.columns,['/a~1b','/a/b','/~0','/list','/__proto__']);assert.deepEqual(parse(r.output,{skipEmptyLines:true}).data[1],['1','2','{}','[9007199254740993]','x']);assert.equal({}.polluted,undefined);
});
test('array-mode source offsets still select each object and its nested tokens correctly',()=>{
 const r=createJsonlCsvExport(inspectJsonl('[\n {"id":9007199254740993,"x":{"n":1e+500}},\n {"id":"002","x":{"n":-0}}\n]',{mode:'array'}),{columns:'flatten',newline:'\n'});
 assert.equal(r.output,'"/id","/x/n"\n"9007199254740993","1e+500"\n"002","-0"\n');
});
test('null, missing and blank values are counted and explicit; empty objects do not disappear',()=>{
 const r=convert('{"a":null}\n{}\n{"a":""}\n');assert.equal(r.rows,3);assert.equal(r.nullCells,1);assert.equal(r.missingCells,1);assert.equal(r.output,'"a"\r\n""\r\n""\r\n""\r\n');
 assert.equal(convert('').output,'');assert.throws(()=>convert('{}\n{}\n'),/zero-column/);
});
test('every record must be a valid object even if the browser filter would hide another row',()=>{
 for(const raw of ['{}\nnull\n','{}\n[1]\n','{}\nfalse\n'])assert.throws(()=>convert(raw),/requires object records/);
 for(const raw of ['{"id":1}\n\n','{"a":1,"a":2}\n','{"x":}\n'])assert.throws(()=>convert(raw),/every invalid record/);
});
test('protection, delimiter and endings are explicit and do not mutate numeric cells',()=>{
 const input='{"=header":"=SUM(1,2)","space":" +CMD","number":-2}\n';
 const safe=convert(input,{delimiter:';',newline:'\n'});assert.equal(safe.protectedCells,3);assert.deepEqual(parse(safe.output,{delimiter:';',skipEmptyLines:true}).data,[["'=header",'space','number'],["'=SUM(1,2)","' +CMD",'-2']]);
 const original=convert(input,{protect:false});assert.equal(original.protectedCells,0);assert.ok(original.output.includes('"=header"'));
 const collision=JSON.stringify({'=x':'one',"'=x":'two'});assert.throws(()=>convert(collision),/duplicate CSV headers/);assert.equal(convert(collision,{protect:false}).columns.length,2);
 for(const options of [{columns:'magic'},{delimiter:':'},{newline:'x'},{protect:'yes'}])assert.throws(()=>convert('{"a":1}',options));
});
test('column and table-cell budgets block sparse expansions instead of truncating them',()=>{
 const wide=JSON.stringify(Object.fromEntries(Array.from({length:201},(_,i)=>['f'+i,i])));assert.throws(()=>convert(wide),/200 columns/);
 const rows=Array.from({length:2000},(_,i)=>JSON.stringify({['k'+(i%101)]:i})).join('\n');assert.throws(()=>convert(rows),/200,000 table cells/);
});
