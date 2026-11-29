import test from 'node:test';
import assert from 'node:assert/strict';
import {inspectJsonl,recordText,filterRecords,createJsonlExport,JSONL_LIMITS} from '../dist/assets/jsonl-core.js';
import {jsonDocument} from '../dist/assets/json-document.js';
import {decodeFile} from '../dist/assets/data-common.js';

test('JSONL LF/CRLF, optional final terminator and blank records remain distinct',()=>{
 for(const source of ['1\n2','1\n2\n','1\r\n2\r\n']){const r=inspectJsonl(source);assert.equal(r.total,2);assert.equal(r.errors,0);assert.equal(createJsonlExport(r),'[1,2]\n');}
 for(const [source,total,bad] of [['',0,0],['\n',1,1],['\r\n',1,1],['1\n\n',2,1],['1\n \t\r\n3',3,1],[' \t ',1,1]]){
  const r=inspectJsonl(source);assert.equal(r.total,total);assert.equal(r.errors,bad);if(bad)assert.throws(()=>createJsonlExport(r),/every invalid/);
 }
 const empty=inspectJsonl('');assert.equal(createJsonlExport(empty),'[]\n');assert.equal(createJsonlExport(empty,'jsonl'),'');
});
test('JSONL accepts every JSON value type and does not guess array input',()=>{
 const r=inspectJsonl('{}\n[]\n"one\\ntwo"\n9007199254740993\ntrue\nfalse\nnull\n');
 assert.equal(r.total,7);assert.equal(r.errors,0);assert.deepEqual(r.records.map(x=>x.type),['object','array','string','number','boolean','boolean','null']);
 assert.equal(inspectJsonl('[1,2]').total,1);
 assert.equal(inspectJsonl('[1,2]',{mode:'array'}).total,2);
 assert.throws(()=>inspectJsonl('{}',{mode:'array'}),/top-level array/);
 assert.throws(()=>inspectJsonl('1',{mode:'auto'}));
});
test('source lines, offsets and syntax columns remain authoritative after errors',()=>{
 const r=inspectJsonl('{"ok":true}\r\n{"id":}\n\nnull\n');
 assert.equal(r.total,4);assert.equal(r.valid,2);assert.equal(r.errors,2);
 assert.deepEqual(r.records.map(x=>x.line),[1,2,3,4]);assert.equal(r.records[1].offset,13);
 assert.equal(r.records[1].error.column,7);assert.match(r.records[1].error.message,/ValueExpected/);
 const cr=inspectJsonl('1\r2');assert.equal(cr.records[0].line,1);assert.equal(cr.records[0].error.column,3);
 const a=inspectJsonl('[\n  {"id":1}, null,\n  [2]\n]',{mode:'array'});
 assert.deepEqual(a.records.map(x=>[x.number,x.line]),[[1,2],[2,2],[3,3]]);
 assert.throws(()=>inspectJsonl('[0,\r invalid]',{mode:'array'}),/source line 1, column/);
});
test('BOM and UTF-8 policies cannot be silently normalized by the shared parser',()=>{
 const bytes=new TextEncoder().encode('\uFEFF{}\n{}\n'),raw=decodeFile(bytes);
 assert.equal(raw.charCodeAt(0),0xfeff);const r=inspectJsonl(raw);
 assert.equal(r.total,2);assert.equal(r.errors,1);assert.match(r.records[0].error.message,/BOM/);
 assert.equal(inspectJsonl('{}\n\uFEFF{}').records[1].error.column,1);
 assert.equal(inspectJsonl(' \uFEFF{}').errors,1);
 assert.throws(()=>inspectJsonl('\uFEFF[]',{mode:'array'}),/BOM/);
 assert.equal(inspectJsonl('"\uFEFF"').errors,0);
 assert.throws(()=>decodeFile(Uint8Array.from([0xc3,0x28])),/UTF-8/);
});
test('lossless exports preserve large numeric tokens, string escapes, order and negative zero',()=>{
 const source=' { "big":9007199254740993,"huge":1e+500,"tiny":1e-500,"zero":-0,"s":"\\u0041\\/\\n" }\r\nnull\r\n';
 const r=inspectJsonl(source),compact='{"big":9007199254740993,"huge":1e+500,"tiny":1e-500,"zero":-0,"s":"\\u0041\\/\\n"}';
 assert.equal(recordText(r.records[0],'source'),source.split('\n')[0]);
 assert.match(recordText(r.records[0]),/9007199254740993/);assert.match(recordText(r.records[0]),/1e\+500/);
 assert.equal(createJsonlExport(r,'jsonl'),compact+'\nnull\n');assert.equal(createJsonlExport(r),'['+compact+',null]\n');
 const a=inspectJsonl(createJsonlExport(r),{mode:'array'});assert.equal(createJsonlExport(a,'jsonl'),compact+'\nnull\n');
 assert.equal(createJsonlExport(inspectJsonl('[]',{mode:'array'}),'jsonl'),'');
});
test('syntax, duplicate decoded keys and invalid Unicode never become a partial success',()=>{
 for(const value of ['{"a":1,"\\u0061":2}','{"x":1,}','//comment','"\\uD800"','"\udfff"','01','NaN','{"x":"a\nb"}']){
  const r=inspectJsonl(value+'\n{}\n');assert.ok(r.errors>=1,value);assert.throws(()=>createJsonlExport(r,'jsonl'),/every invalid/);
 }
 const duplicate=inspectJsonl('{"a":1,"\\u0061":2}');assert.equal(duplicate.records[0].error.column,8);
 const docError=(()=>{try{jsonDocument('{"x":}');}catch(e){return e;}})();assert.equal(docError.offset,5);assert.equal(docError.syntaxCode,'ValueExpected');
});
test('record filters preserve stable numbers, search raw text and never shrink full export',()=>{
 const source='{"name":"Ada"}\n{"name":"Lin"}\nnull\n',r=inspectJsonl(source),before=createJsonlExport(r);
 assert.deepEqual(filterRecords(r,{query:'ADA'}),[0]);assert.deepEqual(filterRecords(r,{query:'no-match'}),[]);
 assert.deepEqual(filterRecords(r,{status:'errors'}),[]);assert.equal(createJsonlExport(r),before);assert.equal(r.total,3);
 const encoded=inspectJsonl('"\\u0061"');assert.deepEqual(filterRecords(encoded,{query:'\\u0061'}),[0]);assert.deepEqual(filterRecords(encoded,{query:'a'}),[]);
 assert.throws(()=>filterRecords(r,{query:'x'.repeat(257)}));assert.throws(()=>filterRecords(r,{status:'unknown'}));
});
test('dataset-wide limits bound lines, characters and syntax nodes before unbounded work',()=>{
 assert.throws(()=>inspectJsonl('x'.repeat(JSONL_LIMITS.input+1)),/1,000,000/);
 assert.throws(()=>inspectJsonl('0\n'.repeat(10001)),/10,000/);
 const maximum=inspectJsonl('0\n'.repeat(10000));assert.equal(maximum.total,10000);assert.equal(maximum.errors,0);
 const many='['+Array(30000).fill('0').join(',')+']';assert.throws(()=>inspectJsonl(many+'\n'+many),/complete input exceeds 50,000/);
 assert.throws(()=>inspectJsonl('['+Array(10001).fill('0').join(',')+']',{mode:'array'}),/10,000/);
});
test('array wrapping respects extra depth and node budgets without disabling JSONL export',()=>{
 const deep='['.repeat(80)+'0'+']'.repeat(80),r=inspectJsonl(deep);
 assert.equal(r.errors,0);assert.equal(r.maxDepth,80);assert.throws(()=>createJsonlExport(r),/Wrapping/);assert.equal(createJsonlExport(r,'jsonl'),deep+'\n');
 const tooDeep=inspectJsonl('['.repeat(81)+'0'+']'.repeat(81));assert.equal(tooDeep.errors,1);
 const nodes=inspectJsonl('['+Array(49999).fill('0').join(',')+']');assert.equal(nodes.totalNodes,50000);assert.equal(nodes.errors,0);assert.throws(()=>createJsonlExport(nodes),/Wrapping/);
 assert.throws(()=>createJsonlExport(inspectJsonl('"'+'a'.repeat(999998)+'"')),/1,000,000/);
 assert.throws(()=>createJsonlExport(r,'xml'));
});
