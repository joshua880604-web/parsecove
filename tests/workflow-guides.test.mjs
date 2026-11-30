import test from 'node:test';
import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import vm from 'node:vm';
import {decodeHTML} from '../dist/assets/vendor/entities.js';
import {csvToJson,jsonToCsv} from '../dist/assets/csv-core.js';
import {inspectJsonl,createJsonlExport} from '../dist/assets/jsonl-core.js';
import {transformJson} from '../dist/assets/json-document.js';
import {urlTransform} from '../dist/assets/encoding-core.js';
const f=JSON.parse(await readFile(new URL('../workflow-guide-fixtures.json',import.meta.url),'utf8'));

test('guide native parsing cases expose syntax failures, numeric loss and duplicate policies',()=>{
 for(const c of f.parse.cases){
  if(c.error)assert.throws(()=>JSON.parse(c.input),SyntaxError,c.id);
  else assert.equal(typeof JSON.parse(c.input),c.kind);
 }
 const source=f.parse.cases.find(c=>c.id==='precision').input;
 assert.equal(String(JSON.parse(source).id),'9007199254740992');
 assert.equal(transformJson(source).output,source);
 const duplicate=f.parse.cases.find(c=>c.id==='duplicate').input;
 assert.equal(JSON.parse(duplicate).role,'editor');assert.throws(()=>transformJson(duplicate));
});

test('published record workflow survives quoted CSV newlines and both type policies',()=>{
 for(const option of f.records.cases){
  const options={delimiter:',',headers:true,infer:option.infer,skipEmpty:false};
  const result=csvToJson(f.records.csv,options),jsonl=csvToJson(f.records.csv,{...options,format:'jsonl'}).output;
  assert.deepEqual(JSON.parse(result.output),f.records[option.id]);
  const inspected=inspectJsonl(jsonl);assert.equal(inspected.total,2);assert.equal(inspected.errors,0);
  const array=createJsonlExport(inspected,'array');assert.deepEqual(JSON.parse(array),f.records[option.id]);
  const fromArray=createJsonlExport(inspectJsonl(result.output,{mode:'array'}),'jsonl');assert.equal(fromArray,jsonl);
  assert.equal(JSON.parse(array)[0].id,'001');assert.equal(JSON.parse(array)[0].note,'Line one\nLine "two"');
 }
 const back=jsonToCsv(JSON.stringify(f.records.strings),{protect:false}).output;
 assert.deepEqual(csvToJson(back,{headers:true,infer:false}).data.map(r=>({...r})),f.records.strings);
 const bad=inspectJsonl(f.records.broken_jsonl);assert.equal(bad.errors,1);assert.equal(bad.records.find(r=>r.error).line,2);
 assert.throws(()=>createJsonlExport(bad));assert.equal(inspectJsonl(f.records.fixed_jsonl).errors,0);
});

test('URL guide examples preserve plus, nested query layers and literal percent text',()=>{
 for(const c of f.url.cases){
  const query=new URLSearchParams([[c.key,c.value]]).toString();
  assert.equal(query,c.query);assert.equal(encodeURIComponent(c.value),c.component);
  assert.equal(urlTransform(c.value,{operation:'encode',context:'component'}),c.component);
  assert.equal(new URLSearchParams(query).get(c.key),c.value);
  assert.equal(urlTransform(query.slice(query.indexOf('=')+1),{operation:'decode',context:'form'}),c.value);
  if(c.inner_tag)assert.equal(new URL(c.value).searchParams.get('tag'),c.inner_tag);
 }
 assert.equal(new URLSearchParams('q=%FF').get('q'),'�');
 assert.throws(()=>urlTransform('%FF',{operation:'decode',context:'form'}));
});

test('all five JavaScript snippets in the actual generated guide HTML execute as documented',async()=>{
 const scripts=[];
 for(const slug of ['json-parse-errors','csv-json-jsonl','url-encoding-query-parameters']){
  const html=await readFile(new URL('../dist/guides/'+slug+'/index.html',import.meta.url),'utf8');
  const snippets=[...html.matchAll(/<pre><code>([\s\S]*?)<\/code><\/pre>/g)].map(m=>decodeHTML(m[1]));
  for(const code of snippets){
   if(code.startsWith('<a '))continue;
   const logs=[];vm.runInNewContext(code,{URL,URLSearchParams,console:{log:(...args)=>logs.push(args)}},{timeout:1000});
   scripts.push(JSON.parse(JSON.stringify(logs)));
  }
 }
 assert.equal(scripts.length,5);
 assert.deepEqual(scripts[0],[['record:','001'],['SyntaxError'],['TypeError']]);
 assert.deepEqual(scripts[1],[['9007199254740992'],[false],['9007199254740993'],['string']]);
 assert.deepEqual(scripts[2].slice(-2),[[true],[true]]);
 assert.equal(JSON.parse(scripts[2][0][0].split('\n')[0]).note,'Line one\nLine "two"');
 assert.deepEqual(scripts[3],[['?q=C%2B%2B+%26+caf%C3%A9&tag=one&tag=two'],['C++ & café'],[['one','two']]]);
 assert.deepEqual(scripts[4],[[true],['a+b']]);
});
