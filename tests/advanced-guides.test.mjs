import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import vm from 'node:vm';
import {decodeHTML} from '../dist/assets/vendor/entities.js';
import {evaluateRegex} from '../dist/assets/regex-core.js';
import {textToBinary,binaryToText,binaryBytes} from '../dist/assets/binary-core.js';
import {hexBytes,hexString,utf8Text} from '../dist/assets/conversion-core.js';
import {toBase64,fromBase64} from '../dist/assets/core.js';
import {removeDuplicateLines} from '../dist/assets/dedupe-lines-core.js';
import {inspectJsonl,createJsonlExport} from '../dist/assets/jsonl-core.js';
import {jsonToCsv,csvToJson} from '../dist/assets/csv-core.js';
const f=JSON.parse(await readFile(new URL('../advanced-guide-fixtures.json',import.meta.url),'utf8'));
const workflow=JSON.parse(await readFile(new URL('../workflow-guide-fixtures.json',import.meta.url),'utf8'));

test('every fixed regex case agrees with independent expected values and native replace',()=>{
 for(const c of f.regex.cases){
  const r=evaluateRegex(c);assert.deepEqual(r.matches.map(m=>m.start),c.expected.starts,c.id);
  assert.deepEqual(r.matches.map(m=>m.value),c.expected.values,c.id);
  assert.equal(r.replacement.text,c.expected.replacement,c.id);
  assert.equal(c.input.replace(new RegExp(c.pattern,c.flags),c.replacement),c.expected.replacement,c.id);
 }
 const optional=evaluateRegex(f.regex.cases.find(c=>c.id==='optional'));
 assert.deepEqual(optional.matches[1].captures,['beta',null]);assert.equal(optional.matches[1].indices.captures[1],null);
});
test('all byte representations match Python-produced fixtures without Unicode normalization or BOM loss',()=>{
 for(const c of f.bytes.cases){
  const bytes=c.kind==='json-text'?textToBinary(JSON.parse(c.source)).bytes:hexBytes(c.source),expected=c.expected;
  assert.equal(bytes.length,expected.bytes,c.id);assert.equal(hexString(bytes,true,true),expected.hex,c.id);
  assert.deepEqual(binaryBytes(expected.binary),bytes,c.id);assert.deepEqual(hexBytes(expected.hex),bytes,c.id);
  assert.equal(toBase64(bytes),expected.base64,c.id);assert.deepEqual(fromBase64(expected.base64),bytes,c.id);
  assert.equal(expected.base64.replace(/\+/g,'-').replace(/\//g,'_').replace(/=+$/,''),expected.base64url,c.id);
  if(expected.textJSON!==null){
   const text=utf8Text(bytes);assert.equal(text,JSON.parse(expected.textJSON),c.id);
   assert.equal(text.length,expected.units,c.id);assert.equal(Array.from(text).length,expected.points,c.id);
   assert.equal(binaryToText(expected.binary).text,text,c.id);
  }else{assert.throws(()=>utf8Text(bytes),c.id);assert.equal(binaryToText(expected.binary).text,null,c.id);}
 }
 const composed=f.bytes.cases.find(c=>c.id==='composed'),decomposed=f.bytes.cases.find(c=>c.id==='decomposed');assert.notEqual(composed.expected.hex,decomposed.expected.hex);
});
test('four-line cleanup preserves conflicting case-sensitive record values and exact IDs through CSV',()=>{
 const c=workflow.records.dedupe,cleaned=removeDuplicateLines(c.source);
 assert.equal(cleaned.output,c.cleaned);assert.equal(cleaned.stats.inputLines,4);assert.equal(cleaned.stats.outputLines,3);assert.equal(cleaned.stats.duplicateLines,1);
 assert.equal(removeDuplicateLines(c.source,{ignoreCase:true}).stats.outputLines,2);
 const inspected=inspectJsonl(cleaned.output);assert.equal(inspected.total,3);assert.equal(inspected.errors,0);
 const array=createJsonlExport(inspected,'array');assert.deepEqual(JSON.parse(array),c.records);
 const csv=jsonToCsv(array,{protect:false}).output;
 assert.deepEqual(csvToJson(csv,{headers:true,infer:false}).data.map(r=>({...r})),c.records);
 assert.deepEqual(c.records.map(r=>r.id),['001','002','002']);assert.deepEqual(c.records.slice(1).map(r=>r.active),['false','False']);
});
test('all five code snippets from the actual two guide pages run as published',async()=>{
 const outputs=[];
 for(const slug of ['javascript-regex-capture-groups','utf8-bytes-characters']){
  const html=await readFile(new URL('../dist/guides/'+slug+'/index.html',import.meta.url),'utf8');
  for(const m of html.matchAll(/<pre><code>([\s\S]*?)<\/code><\/pre>/g)){
   const code=decodeHTML(m[1]),logs=[];
   vm.runInNewContext(code,{TextEncoder,TextDecoder,btoa,atob,console:{log:(...values)=>logs.push(values)}},{timeout:1000});
   outputs.push(JSON.parse(JSON.stringify(logs)));
  }
 }
 assert.equal(outputs.length,5);
 assert.deepEqual(outputs[0],[['["001","002"]'],['user-001; name=Lin\nuser-002; name=Mei']]);
 assert.deepEqual(JSON.parse(outputs[1][0][0]),{full:'',optional:null,empty:'',ranges:[null,[0,0]]});
 assert.deepEqual(outputs[2],[['"\\\\d+"'],['001'],[true]]);
 assert.deepEqual(outputs[3][0],[4,3,8]);assert.equal(outputs[3][1][0],'41 e4 b8 ad f0 9f 98 80');assert.equal(outputs[3][3][0],'QeS4rfCfmIA=');assert.deepEqual(outputs[3].slice(-2),[[true],[true]]);
 assert.deepEqual(outputs[4],[['feff',2],['TypeError']]);
});
