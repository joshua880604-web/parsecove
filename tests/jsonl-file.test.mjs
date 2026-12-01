import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {createFileScanner,scanJsonlFile,readIndexedRecord,createFileOutput,FILE_LIMITS} from '../dist/assets/jsonl-file-core.js';
import {createJsonlCsvEncoder,createJsonlCsvExport} from '../dist/assets/jsonl-csv-core.js';
import {inspectJsonl} from '../dist/assets/jsonl-core.js';
const CASE=JSON.parse(readFileSync(new URL('../jsonl-file-case.json',import.meta.url),'utf8'));
const bytes=text=>new TextEncoder().encode(text);
function inspectChunks(raw,size){const scan=createFileScanner();for(let i=0;i<raw.length;i+=size)scan.push(raw.subarray(i,i+size));return scan.finish();}
test('all byte chunk boundaries preserve Unicode, original source ranges, CRLF and error lines',()=>{
 const raw=CASE.input.replaceAll('\n','\r\n'),data=bytes(raw);
 for(const size of [1,2,3,7,11,32,262144]){
  const r=inspectChunks(data,size);assert.equal(r.total,4);assert.equal(r.valid,2);assert.equal(r.errors,2);assert.equal(r.records[0].type,'object');
  const lines=raw.split('\n');lines.pop();let offset=0;
  for(const [i,line] of lines.entries()){assert.equal(r.records[i].start,offset);assert.equal(r.records[i].end,offset+bytes(line).length);offset+=bytes(line).length+1;}
  assert.equal(r.records[1].error.column,7);assert.match(r.records[2].error.message,/Blank/);
 }
 const lf=inspectChunks(bytes(CASE.input),3);assert.deepEqual(lf.records.map(({number,start,end})=>({record:number,startByte:start,endByte:end})),CASE.expected.ranges);
});
test('one final LF is a terminator; extra blanks, BOM and malformed UTF-8 remain diagnostics',()=>{
 for(const [text,total,errors] of [['',0,0],['\n',1,1],['1\n',1,0],['1\n\n',2,1],['1\r\n2',2,0],['\ufeff{}\n',1,1],['{"text":"\ufeff"}\n',1,0]]){const r=inspectChunks(bytes(text),1);assert.equal(r.total,total);assert.equal(r.errors,errors);}
 const raw=new Uint8Array([0xc3,0x28,10,49,10]),r=inspectChunks(raw,1);assert.equal(r.errors,1);assert.equal(r.valid,1);assert.match(r.records[0].error.message,/UTF-8/);
 for(const text of ['{"a":1,"\\u0061":2}','"\\ud800"','['.repeat(81)+'0'+']'.repeat(81)])assert.equal(inspectChunks(bytes(text+'\n'),4).errors,1);
});
test('file reads are chunked and the index does not retain record source or syntax trees',async()=>{
 const file=new Blob([CASE.input]),progress=[],reads=[];
 const wrapped={size:file.size,slice(start,end){reads.push(end-start);return file.slice(start,end);}};
 const r=await scanJsonlFile(wrapped,{chunkSize:3,onProgress:p=>progress.push(p)});
 assert.equal(r.total,4);assert.ok(reads.every(n=>n<=3));assert.equal(progress.at(-1).bytes,file.size);
 for(const row of r.records){assert.equal(row.document,undefined);assert.equal(row.raw,undefined);assert.ok(row.preview.length<=141);}
 const detail=await readIndexedRecord(file,r.records[3]);assert.equal(detail.raw,CASE.expected.lastSource);assert.equal(detail.number,4);
 let checked=0;await assert.rejects(scanJsonlFile(file,{chunkSize:3,check(){if(++checked===3)throw Error('cancelled');}}),/cancelled/);
});
test('oversized lines remain errors without swallowing the next record; fatal file/line budgets do not create a complete index',async()=>{
 const raw=bytes('x'.repeat(FILE_LIMITS.recordBytes+1)+'\n1\n'),r=inspectChunks(raw,4096);assert.equal(r.errors,1);assert.equal(r.valid,1);assert.equal(r.records[1].number,2);
 const detail=await readIndexedRecord(new Blob([raw]),r.records[0]);assert.equal(detail.raw,null);assert.match(detail.display,/oversized/);
 await assert.rejects(scanJsonlFile({size:FILE_LIMITS.bytes+1,slice(){assert.fail('must not read oversized file');}}),/50 MB/);
 const scan=createFileScanner();scan.push(bytes('0\n'.repeat(FILE_LIMITS.records)));assert.throws(()=>scan.push(bytes('0\n')),/100,000/);
});
test('streaming CSV is byte-identical to the existing converter across schema union and escaping',()=>{
 for(const raw of [CASE.validInput,'{"=x":" +CMD","id":-0,"list":[9007199254740993]}\n{"other":"line\\r\\nwith,quote\\\""}\n','{"a/b":1,"a":{"b":2},"~":{}}\n'])for(const columns of ['top','flatten'])for(const newline of ['\n','\r\n']){
  const result=inspectJsonl(raw),options={columns,newline},encoder=createJsonlCsvEncoder(options);for(const row of result.records)encoder.collect(row);
  let output=encoder.start(result.total);for(const row of result.records)output+=encoder.row(row);assert.equal(output,createJsonlCsvExport(result,options).output);assert.equal(encoder.finish().rows,result.total);
 }
 const result=inspectJsonl(CASE.validInput),e=createJsonlCsvEncoder({columns:'flatten',newline:'\n'});result.records.forEach(e.collect);let output=e.start(2);result.records.forEach(row=>output+=e.row(row));e.finish();assert.equal(output,CASE.expectedCsv);
});
test('streaming CSV rejects incomplete rows, header collisions, nonobjects and sparse expansion budgets',()=>{
 const e=createJsonlCsvEncoder();e.collect(inspectJsonl('{"a":1}').records[0]);e.start(2);e.row(inspectJsonl('{"a":1}').records[0]);assert.throws(()=>e.finish(),/incomplete/);
 const sparse=createJsonlCsvEncoder();sparse.collect(inspectJsonl('{"a":1}').records[0]);sparse.start(1);assert.throws(()=>sparse.row(inspectJsonl('{"b":2}').records[0]),/changed/);
 const big=createJsonlCsvEncoder();big.collect(inspectJsonl('{"a":1,"b":2,"c":3}').records[0]);assert.throws(()=>big.start(100000),/200,000/);
 const collision=createJsonlCsvEncoder();collision.collect(inspectJsonl('{"=x":1,"\'=x":2}').records[0]);assert.throws(()=>collision.start(1),/duplicate CSV headers/);
});
test('UTF-8 output byte counts, complete blobs and bounded display preview remain distinct',async()=>{
 const sink=createFileOutput();sink.write('😀'.repeat(6000));const r=sink.finish('text/plain');assert.equal(r.bytes,24000);assert.equal(await r.blob.text(),'😀'.repeat(6000));assert.equal(r.previewOnly,false);
 const clipped=createFileOutput();clipped.write('x'.repeat(20001));const value=clipped.finish('text/plain');assert.equal(value.preview.length,20000);assert.equal(value.previewOnly,true);assert.equal(value.blob.size,20001);
 const capped=createFileOutput();for(let i=0;i<50;i++)capped.write('x'.repeat(1000000));assert.throws(()=>capped.write('x'.repeat(65536)),/50 MB/);
});
