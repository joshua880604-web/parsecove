import test from 'node:test';
import assert from 'node:assert/strict';
import {scanJsonlFile,FILE_LIMITS} from '../dist/assets/jsonl-file-core.js';
import {searchIndexedFile,sourceTextMatch} from '../dist/assets/jsonl-file-search.js';
import {createJsonlFileClient} from '../dist/assets/jsonl-file-client.js';
import {readFileSync} from 'node:fs';

test('source search covers full records across byte boundaries, including invalid JSON and literal escapes',async()=>{
 const raw='{"name":"Åda","note":"Alpha"}\r\n{"note":"alpha"}\r\n{"note":"Alpha","bad":}\r\n{"note":"\\u0041lpha"}\r\n\r\n',file=new Blob([raw]),index=await scanJsonlFile(file);
 for(const chunkSize of [1,2,3,7,19,262144]){
  const progress=[],r=await searchIndexedFile(file,index.records,{query:'Alpha',chunkSize,onProgress:p=>progress.push(p)});
  assert.deepEqual(r.numbers,[1,2,3]);assert.equal(r.total,5);assert.equal(r.searched,5);assert.equal(r.invalidUtf8,0);assert.equal(progress.at(-1).bytes,file.size);
  assert.deepEqual((await searchIndexedFile(file,index.records,{query:'Alpha',caseSensitive:true,chunkSize})).numbers,[1,3]);
 }
 assert.deepEqual((await searchIndexedFile(file,index.records,{query:'\\u0041lpha'})).numbers,[4]);
 assert.deepEqual((await searchIndexedFile(file,index.records,{query:'Åda'})).numbers,[1]);
 assert.equal(index.errors,2);
});
test('search is literal, one record at a time and does not normalize Unicode or match decoded JSON strings',async()=>{
 const file=new Blob(['"a.*[b]"\n"two  spaces"\n"é"\n"e\u0301"\n']),index=await scanJsonlFile(file);
 for(const [query,expected] of [['.*[',[1]],['two  spaces',[2]],['é',[3]],['e\u0301',[4]],['missing',[]]])assert.deepEqual((await searchIndexedFile(file,index.records,{query})).numbers,expected);
 for(const query of ['', 'x'.repeat(257), 'a\nb','a\rb','\ud800'])await assert.rejects(searchIndexedFile(file,index.records,{query}));
 await assert.rejects(searchIndexedFile(file,index.records,{query:'x',caseSensitive:'yes'}));
 assert.equal((await searchIndexedFile(new Blob([]),[],{query:'x'})).total,0);
});
test('unreadable UTF-8 and oversized source records are disclosed instead of counted as ordinary nonmatches',async()=>{
 const file=new Blob([new Uint8Array([0xc3,0x28,10]),'x'.repeat(FILE_LIMITS.recordBytes+1)+'\n{"hit":"Needle"}\n']),index=await scanJsonlFile(file);
 const r=await searchIndexedFile(file,index.records,{query:'needle',chunkSize:4096});
 assert.deepEqual(r.numbers,[3]);assert.equal(r.invalidUtf8,1);assert.equal(r.oversized,1);assert.equal(r.searched,1);assert.equal(r.total,3);
});
test('reads stay chunked and cancellation never returns a partial match list',async()=>{
 const file=new Blob(['{"hit":"yes"}\n'.repeat(1000)]),index=await scanJsonlFile(file),reads=[];
 const wrapped={size:file.size,slice(start,end){reads.push(end-start);return file.slice(start,end);}};
 const result=await searchIndexedFile(wrapped,index.records,{query:'hit',chunkSize:73});
 assert.equal(result.matched,1000);assert.ok(reads.every(n=>n<=73));
 let checked=0;await assert.rejects(searchIndexedFile(file,index.records,{query:'hit',chunkSize:32,check(){if(++checked===5)throw Error('cancelled');}}),/cancelled/);
 await assert.rejects(searchIndexedFile(file,index.records.slice(0,-1),{query:'hit'}),/complete/);
 await assert.rejects(searchIndexedFile(file,[{number:1,start:1,end:file.size}],{query:'hit'}),/ranges/);
});
test('match snippets retain original source offsets through case-fold expansion and supplementary Unicode',()=>{
 const raw='İ 😀 X'.repeat(30)+' NEEDLE '+ '𐐀'.repeat(50),r=sourceTextMatch(raw,'needle');
 assert.equal(raw.slice(r.start,r.end),'NEEDLE');assert.equal(r.start,raw.indexOf('NEEDLE'));assert.equal(r.snippet,raw.slice(r.snippetStart,r.snippetStart+r.snippet.length));
 assert.equal(r.before,true);assert.equal(r.after,false);
 const expansion=sourceTextMatch('İstanbul','i');assert.deepEqual([expansion.start,expansion.end],[0,1]);
 assert.equal(sourceTextMatch('ΣΟΣ','σος').start,0);assert.equal(sourceTextMatch('x😀y','😀').start,1);
 assert.equal(sourceTextMatch('Alpha','alpha',{caseSensitive:true}),null);
 const end=sourceTextMatch('x'.repeat(200)+'hit'+'😀'.repeat(200),'hit');assert.equal(end.after,true);assert.ok(!/[\uD800-\uDBFF]$/.test(end.snippet));
});
test('cancel also invalidates requests queued before the worker-ready await completes',async()=>{
 const OriginalWorker=globalThis.Worker;let fake;
 globalThis.Worker=class{constructor(){fake=this;this.messages=[];}postMessage(message){this.messages.push(message);}terminate(){}};
 let client;
 try{
  client=createJsonlFileClient();const beforeReady=client.request('search',{query:'private'});client.cancel();fake.onmessage({data:{type:'ready'}});
  await assert.rejects(beforeReady,/cancelled/);assert.deepEqual(fake.messages.map(m=>m.type),['cancel']);
  const afterReady=client.request('search',{query:'private'});client.cancel();await assert.rejects(afterReady,/cancelled/);
  assert.ok(!fake.messages.some(m=>m.type==='search'));
 }finally{client?.close();globalThis.Worker=OriginalWorker;}
});
test('published search fixture retains invalid-record diagnostics and independently specified result numbers',async()=>{
 const c=JSON.parse(readFileSync(new URL('../jsonl-search-case.json',import.meta.url),'utf8')),file=new Blob([c.input]),index=await scanJsonlFile(file);
 assert.deepEqual([index.total,index.valid,index.errors],[c.expected.total,c.expected.valid,c.expected.errors]);
 const result=await searchIndexedFile(file,index.records,{query:c.query,caseSensitive:c.caseSensitive});
 assert.deepEqual(result.numbers,c.expected.matchingRecords);
 assert.deepEqual(result.numbers.filter(number=>index.records[number-1].error),c.expected.errorMatches);
 assert.deepEqual((await searchIndexedFile(file,index.records,{query:c.query,caseSensitive:true})).numbers,c.expected.caseSensitiveMatches);
});
