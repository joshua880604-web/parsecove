import test from 'node:test';
import assert from 'node:assert/strict';
import {scanJsonlFile} from '../dist/assets/jsonl-file-core.js';
import {searchIndexedFile} from '../dist/assets/jsonl-file-search.js';
import {fileSelection,exportIndexedFile} from '../dist/assets/jsonl-file-export.js';

async function dataset(raw,query=null){const file=new Blob([raw]),index=await scanJsonlFile(file);let search=null;if(query){const {numbers,...info}=await searchIndexedFile(file,index.records,{query});search={...info,indices:new Set(numbers)};}return {file,...index,search};}
const expectSearch=d=>d.search?{query:d.search.query,caseSensitive:d.search.caseSensitive}:null;
test('all-record exports retain their default scope even with zero or partial browsing matches',async()=>{
 const source='{"id":9007199254740993}\n{"id":1e+500}\n',d=await dataset(source,'absent');
 assert.equal(await (await exportIndexedFile(d,{format:'jsonl'})).blob.text(),source);
 const empty=await exportIndexedFile(d,{format:'array',scope:'view',expectedSearch:expectSearch(d)});
 assert.equal(await empty.blob.text(),'[]\n');assert.equal(empty.manifest.selectedRecords,0);assert.deepEqual(empty.manifest.sourceRecordRanges,[]);
 for(const format of ['jsonl','csv'])assert.equal((await exportIndexedFile(d,{format,scope:'view',expectedSearch:expectSearch(d)})).bytes,0);
});
test('selected records retain exact values, original order and source ranges while source errors remain counted',async()=>{
 const d=await dataset('{"id":9007199254740993,"tag":"Alpha"}\r\n{"bad":}\r\n{"id":1e+500,"tag":"alpha"}\r\n{"other":true}\r\n','alpha');
 await assert.rejects(exportIndexedFile(d,{format:'jsonl'}),/every invalid/);
 const request={format:'jsonl',scope:'view',filter:'valid',expectedSearch:expectSearch(d)},r=await exportIndexedFile(d,request);
 assert.equal(await r.blob.text(),'{"id":9007199254740993,"tag":"Alpha"}\n{"id":1e+500,"tag":"alpha"}\n');
 assert.deepEqual(r.manifest.sourceRecordRanges,[[1,1],[3,3]]);assert.equal(r.manifest.sourceErrors,1);assert.equal(r.manifest.selectedErrors,0);assert.equal(r.manifest.excludedRecords,2);
 const array=await exportIndexedFile(d,{...request,format:'array'});assert.equal(await array.blob.text(),'[{"id":9007199254740993,"tag":"Alpha"},{"id":1e+500,"tag":"alpha"}]\n');
});
test('selected errors block export; a status filter is an explicit choice rather than silent skipping',async()=>{
 const d=await dataset('{"tag":"Alpha"}\n{"tag":"Alpha","bad":}\n{"tag":"other"}\n','alpha');
 await assert.rejects(exportIndexedFile(d,{format:'jsonl',scope:'view',expectedSearch:expectSearch(d)}),/selected view contains invalid/);
 const valid=await exportIndexedFile(d,{format:'jsonl',scope:'view',filter:'valid',expectedSearch:expectSearch(d)});assert.equal(valid.manifest.selectedRecords,1);
 const diagnostics=await exportIndexedFile(d,{format:'errors',scope:'view',filter:'valid',expectedSearch:expectSearch(d)});
 assert.equal(diagnostics.scope,'all');assert.deepEqual(diagnostics.manifest.sourceRecordRanges,[[2,2]]);assert.equal(diagnostics.manifest.outputRecords,1);
 assert.equal(JSON.parse((await diagnostics.blob.text()).trim()).record,2);
});
test('CSV discovers only selected columns and keeps protection, null and exact numeric semantics',async()=>{
 const d=await dataset('{"tag":"yes","id":9007199254740993,"note":"=cmd","a":null}\n{"unselected":1}\n{"tag":"yes","b":true}\n','yes');
 const r=await exportIndexedFile(d,{format:'csv',scope:'view',expectedSearch:expectSearch(d),options:{newline:'\n'}});
 assert.equal(await r.blob.text(),'"tag","id","note","a","b"\n"yes","9007199254740993","\'=cmd","",""\n"yes","","","","true"\n');
 assert.deepEqual(r.manifest.sourceRecordRanges,[[1,1],[3,3]]);
});
test('stale search snapshots are rejected; cancelled scans cannot return partial downloads',async()=>{
 const d=await dataset('{"hit":1}\n'.repeat(5000),'hit');
 assert.throws(()=>fileSelection(d,{scope:'view'}),/search changed/);
 assert.throws(()=>fileSelection(d,{scope:'view',expectedSearch:{query:'other',caseSensitive:false}}),/search changed/);
 let checked=0;await assert.rejects(exportIndexedFile(d,{format:'array'},{check(){if(++checked===4)throw Error('cancelled');}}),/cancelled/);
 assert.throws(()=>fileSelection(d,{scope:'visible-page'}),/scope/);
});
test('unreadable records are disclosed by the search manifest and never mistaken for ordinary nonmatches',async()=>{
 const d=await dataset(new Blob([new Uint8Array([0xc3,0x28,10]),'{"hit":1}\n']), 'hit');
 const r=await exportIndexedFile(d,{format:'jsonl',scope:'view',expectedSearch:expectSearch(d)});
 assert.equal(r.manifest.search.invalidUtf8,1);assert.equal(r.manifest.sourceErrors,1);assert.equal(r.manifest.selectedRecords,1);
 assert.equal(await r.blob.text(),'{"hit":1}\n');
});
