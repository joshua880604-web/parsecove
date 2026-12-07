import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {previewJsonRepair} from '../dist/assets/json-repair-core.js';

test('the complete published repair case retains exact scalar tokens and independent expected output',()=>{
 const c=JSON.parse(readFileSync(new URL('../json-repair-case.json',import.meta.url),'utf8'));
 const result=previewJsonRepair(c.input);assert.equal(result.valid,true);assert.equal(result.candidate,c.expected);assert.equal(result.edits.length,c.edits);
});

test('one whole Markdown JSON fence and real trailing commas are removed without changing source tokens',()=>{
 const raw=' \r\n```json\r\n{"id":9007199254740993,"n":1e+500,"s":"keep  two spaces",}\r\n```\r\n';
 const r=previewJsonRepair(raw);assert.equal(r.valid,true);assert.equal(r.candidate,'{"id":9007199254740993,"n":1e+500,"s":"keep  two spaces"}');assert.equal(r.edits.length,3);
 for(const change of r.edits)assert.ok(raw.slice(change.start,change.end).length>0);
 assert.equal(raw.includes('9007199254740993'),true);
 for(const bad of ['Intro\n```json\n{}\n```','```json\n{}\n```\nMore','```python\n{}\n```','```json\n{}\n```\n```json\n{}\n```'])assert.equal(previewJsonRepair(bad).valid,false,bad);
});
test('comments become separating whitespace; strings, escaped quotes, URLs and CRLF survive',()=>{
 const source='/*head\r\nend*/{"url":"https://x.test/a/*b*/","escaped":"a\\\"//b","v":1,//note\r\n"array":[true,null,],}';
 const r=previewJsonRepair(source);assert.equal(r.valid,true);assert.equal(r.candidate,' \r\n{"url":"https://x.test/a/*b*/","escaped":"a\\\"//b","v":1, \r\n"array":[true,null]}');
 assert.equal(previewJsonRepair('1/*note*/2').valid,false);assert.equal(previewJsonRepair('{"n":1/*never closed}').valid,false);
});
test('missing values, duplicate keys, ambiguous syntax and truncation are never guessed away',()=>{
 for(const raw of ['[,]','[1,,]','{,}','{"a":,}','{"a":}','{"note":"abc','{"a":1','{"a":1,"\\u0061":2,}',"{'a':1}",'{a:1}','{"a":1 "b":2}','{"a":NaN}']){
  const r=previewJsonRepair(raw);assert.equal(r.valid,false,raw);assert.ok(r.error);
 }
});
test('rules are explicit; BOM removal is one prefix only and valid unchanged JSON stays unchanged',()=>{
 assert.equal(previewJsonRepair('{"x":1}').changed,false);
 assert.equal(previewJsonRepair('{"x":1,}',{trailingCommas:false}).valid,false);
 assert.equal(previewJsonRepair('{/*c*/"x":1}',{comments:false}).valid,false);
 assert.equal(previewJsonRepair('```\n{}\n```',{fence:false}).valid,false);
 const r=previewJsonRepair('\ufeff{"x":"\ufeff"}');assert.equal(r.candidate,'{"x":"\ufeff"}');assert.equal(r.edits[0].rule,'bom');
 assert.equal(previewJsonRepair('\ufeff{}',{bom:false}).valid,false);assert.equal(previewJsonRepair('\ufeff\ufeff{}').valid,false);
 assert.throws(()=>previewJsonRepair('{}',{comments:'yes'}),/boolean/);
});
test('edits retain original UTF-16 positions, controls render as data and budgets never return partial candidates',()=>{
 const raw='{"s":"😀",\r\n"x":1,\r\n}';const r=previewJsonRepair(raw),change=r.edits[0];assert.equal(change.start,raw.lastIndexOf(','));assert.equal(change.line,2);assert.equal(change.column,6);
 assert.equal(previewJsonRepair('{"html":"<img src=x onerror=bad()>" ,}').candidate,'{"html":"<img src=x onerror=bad()>" }');
 assert.throws(()=>previewJsonRepair('x'.repeat(1000001)),/1,000,000/);
 assert.throws(()=>previewJsonRepair('/*x*/'.repeat(1001)+'{}'),/1,000 edits/);
 assert.throws(()=>previewJsonRepair(' '.repeat(3)+'\ud800'),/Unicode/);
});
