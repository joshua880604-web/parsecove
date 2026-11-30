import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import vm from 'node:vm';
import {decodeHTML} from '../dist/assets/vendor/entities.js';
import {decodeFile} from '../dist/assets/data-common.js';
import {csvToJson,jsonToCsv} from '../dist/assets/csv-core.js';
import {inspectJsonl,createJsonlExport} from '../dist/assets/jsonl-core.js';

const fixture=JSON.parse(await readFile(new URL('../bom-guide-fixtures.json',import.meta.url),'utf8'));
const page=await readFile(new URL('../dist/guides/utf8-bom/index.html',import.meta.url),'utf8');
const snippets=[...page.matchAll(/<pre><code>([\s\S]*?)<\/code><\/pre>/g)].map(m=>decodeHTML(m[1]));
const fromHex=hex=>Uint8Array.from(Buffer.from(hex.replaceAll(' ',''),'hex'));
const toHex=bytes=>Buffer.from(bytes).toString('hex').match(/../g)?.join(' ').toUpperCase()??'';

test('both published BOM snippets run with the documented byte counts and decoder results',()=>{
 assert.equal(snippets.length,2);
 const logs=[];
 for(const source of snippets){
  const output=[];vm.runInNewContext(source,{TextEncoder,TextDecoder,console:{log:(...v)=>output.push(v)}},{timeout:1000});
  logs.push(JSON.parse(JSON.stringify(output)));
 }
 assert.deepEqual(logs[0],[[21,18],[true],['"id,name\\r\\n001,中\\r\\n"']]);
 assert.deepEqual(logs[1],[['"A\\uFEFFB"'],['"\\uFEFFA\\uFEFFB"'],[3,4]]);
});

test('the published prefix function preserves every remaining byte across eight boundary cases',()=>{
 const context=vm.createContext({TextEncoder,TextDecoder,console:{log(){}}});
 vm.runInContext(snippets[0],context,{timeout:1000});
 for(const c of fixture.cases){
  const original=fromHex(c.source_hex),snapshot=Array.from(original);
  const result=context.removeUtf8Bom(original);
  assert.equal(toHex(result),c.expected_hex,c.id);assert.deepEqual(Array.from(original),snapshot,c.id);
  assert.notEqual(result,original,c.id);
  if(c.expected_json===null)assert.throws(()=>new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(result),c.id);
  else assert.equal(new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(result),JSON.parse(c.expected_json),c.id);
 }
 // All shorter prefixes and all ordinary byte values survive unchanged.
 for(let byte=0;byte<256;byte++){
  const original=Uint8Array.of(byte);assert.deepEqual(Array.from(context.removeUtf8Bom(original)),[byte]);
 }
 const mojibake=new TextEncoder().encode('ï»¿A');
 assert.deepEqual(Array.from(context.removeUtf8Bom(mojibake)),Array.from(mojibake));
});

test('complete file examples retain CRLF, exact IDs and embedded U+FEFF through real receivers',()=>{
 for(const key of ['csv','jsonl']){
  const f=fixture[key],original=fromHex(f.original_hex),cleaned=fromHex(f.without_hex);
  assert.deepEqual(Array.from(original.slice(3)),Array.from(cleaned),key);
  assert.equal(new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(cleaned),f.text,key);
  assert.equal(decodeFile(original).charCodeAt(0),0xfeff,key);
 }
 const csv=csvToJson(decodeFile(fromHex(fixture.csv.original_hex)),{headers:true,infer:false});
 assert.deepEqual(JSON.parse(csv.output),fixture.csv.records);
 const output=jsonToCsv(csv.output,{protect:false}).output;
 assert.notEqual(output.charCodeAt(0),0xfeff);
 const original=decodeFile(fromHex(fixture.jsonl.original_hex));
 const rejected=inspectJsonl(original);
 assert.equal(rejected.valid,0);assert.equal(rejected.errors,1);
 assert.match(rejected.records[0].error.message,/leading.*BOM/i);
 assert.throws(()=>createJsonlExport(rejected,'array'),/invalid|error/i);
 const result=inspectJsonl(decodeFile(fromHex(fixture.jsonl.without_hex)));
 assert.equal(result.total,1);assert.equal(result.errors,0);
 const records=JSON.parse(createJsonlExport(result,'array'));
 assert.deepEqual(records,fixture.jsonl.records);assert.equal(records[0].id,'001');
 assert.equal(records[0].note,'A\uFEFFB');
});
