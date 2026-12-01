import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {jsonDocument,transformJson,compareJson} from '../dist/assets/json-document.js';
import {createJsonExplorerModel,pointerInput,highlightedJson,EXPLORER_LIMITS} from '../dist/assets/json-explorer-core.js';
const fixture=JSON.parse(readFileSync(new URL('../json-explorer-case.json',import.meta.url),'utf8'));
const model=raw=>createJsonExplorerModel(jsonDocument(raw),raw);

test('original numeric tokens, escapes and escaped pointer positions survive navigation',()=>{
 const m=model(fixture.input),id=m.resolve(fixture.pointer),range=m.range(id);
 assert.equal(m.value(id),fixture.expectedSource);
 for(const [key,value] of Object.entries(fixture.expectedRange))assert.equal(range[key],value);
 assert.equal(m.path(id),fixture.pointer);
 assert.equal(m.value(m.resolve('/id')),'9007199254740993');
 assert.equal(m.value(m.resolve('/a~1b/~0key/0/name')),'"\\u0041da"');
 assert.equal(transformJson(fixture.input).output,fixture.expectedMinified);
 const hit=m.search('Ada');assert.equal(hit.count,1);assert.equal(m.path(hit.ids[0]),fixture.search.pointer);
 assert.equal(m.search('1e+500').count,1);assert.equal(m.search('Infinity').count,0);
});
test('root, empty keys, control characters and literal special keys are distinct',()=>{
 const m=model('{"":{"/":1},"a\\nb":2,"*":3,"a~1":4}');
 assert.equal(pointerInput('""'),'');assert.equal(m.resolve(''),0);
 assert.equal(m.value(m.resolve('/')),'{"/":1}');assert.equal(m.value(m.resolve('//~1')),'1');
 assert.equal(m.value(m.resolve(pointerInput('"/a\\nb"'))),'2');
 assert.equal(m.value(m.resolve('/*')),'3');assert.equal(m.value(m.resolve('/a~01')),'4');
 for(const invalid of ['#/id','/x~2','"/x','"\\ud800"','x'.repeat(4097)])assert.throws(()=>pointerInput(invalid));
 assert.throws(()=>m.resolve('/missing'));assert.throws(()=>m.entry(-1));
});
test('BOM, CRLF and astral strings retain UTF-16 source and normalized editor ranges',()=>{
 const raw='\ufeff{\r\n  "😀": "x",\r  "n": 1e500\n}';const m=model(raw),id=m.resolve('/n'),r=m.range(id);
 assert.equal(r.start,raw.indexOf('1e500'));assert.equal(r.end,r.start+5);
 assert.equal(r.line,3);assert.equal(r.column,8);
 const normalized=raw.replace(/\r\n?/g,'\n');assert.equal(normalized.slice(r.editorStart,r.editorEnd),'1e500');
 assert.throws(()=>createJsonExplorerModel(jsonDocument('{}'),'[]'));
});
test('wide containers are paged, searches bounded and every exact path remains reachable',()=>{
 const m=model(JSON.stringify(Array.from({length:1200},(_,i)=>({name:'match '+i,value:i}))));
 const view=m.visible(0,new Set([0]),23);assert.equal(view.ids.length,51);assert.equal(view.pages,24);
 assert.equal(m.path(view.ids[1]),'/1150');assert.equal(m.value(m.resolve('/1199/value')),'1199');
 const found=m.search('match');assert.equal(found.count,1200);assert.equal(found.ids.length,100);
 const expanded=new Set(m.entries.filter(item=>item.children.length).map(item=>item.id));
 const deep=model(JSON.stringify(Array.from({length:50},()=>Array.from({length:50},()=>0))));
 const many=deep.visible(0,new Set(deep.entries.map(item=>item.id)));assert.equal(many.ids.length,500);assert.equal(many.limited,true);
 assert.ok(m.visible(0,expanded).ids.length<=500);assert.throws(()=>m.search('a'.repeat(257)));
 assert.deepEqual(m.search(''),{count:0,ids:[]});
});
test('very long keys do not create oversize paths; original source is still accessible',()=>{
 const key='/'.repeat(3000),m=model(JSON.stringify({[key]:'<img src=x onerror=alert(1)>'}));
 assert.equal(m.path(1),null);assert.equal(m.value(1),'"<img src=x onerror=alert(1)>"');
 assert.ok(m.label(1).length<=101);
});
test('syntax coloring is bounded and never rewrites source tokens',()=>{
 for(const raw of [fixture.input,'{"x":"<script>evil()</script>","n":-0,"b":true,"nil":null}', '[1, 2, false]']){
  const h=highlightedJson(raw);assert.equal(h.segments.map(s=>s.text).join(''),raw);assert.equal(h.clipped,false);
 }
 const h=highlightedJson(fixture.input);assert.ok(h.segments.some(s=>s.type==='number'&&s.text==='1e+500'));assert.ok(h.segments.some(s=>s.type==='key'&&s.text==='"id"'));
 const long='"'+'a'.repeat(20000)+'😀"',clipped=highlightedJson(long);assert.equal(clipped.clipped,true);assert.equal(clipped.displayLength,20000);
 const many=highlightedJson('['+Array(4000).fill('0').join(',')+']');assert.equal(many.limited,true);assert.equal(many.segments.map(s=>s.text).join(''),'['+Array(4000).fill('0').join(',')+']');
 assert.ok(many.segments.length<=EXPLORER_LIMITS.highlightTokens+1);
});
test('ASTs are opt-in and can be removed without changing downloadable result shapes',()=>{
 const standard=transformJson(fixture.input),{document,...opt}=transformJson(fixture.input,{includeDocument:true});
 assert.deepEqual(opt,standard);assert.equal(document.source,fixture.input);assert.ok(!('document' in standard));
 const compared=compareJson('{"n":9007199254740992}','{"n":9007199254740993}');
 const {documents,...report}=compareJson('{"n":9007199254740992}','{"n":9007199254740993}',{includeDocuments:true});
 assert.deepEqual(report,compared);assert.equal(documents.right.source,'{"n":9007199254740993}');assert.ok(!('documents' in compared));
});
