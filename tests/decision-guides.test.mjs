import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';
import {decodeHTML} from '../dist/assets/vendor/entities.js';
import {generateClamp,evaluateClamp} from '../dist/assets/clamp-core.js';
import {compareJson} from '../dist/assets/json-document.js';
import {DECISION_DATA} from '../dist/assets/decision-guide-data.js';

const root=new URL('../',import.meta.url);
test('published fluid formula and both root tables match the production generator',()=>{
 const f=DECISION_DATA.fluid,result=generateClamp(f.values);assert.equal(result.expression,f.expression);
 for(const [rootSize,key] of [[16,'at16'],[20,'at20']])f.widths.forEach((width,index)=>assert.ok(Math.abs(evaluateClamp(result,width,rootSize)-f[key][index])<1e-9));
});
test('all eight public JSON review cases match the actual comparison policy and path directions',()=>{
 assert.equal(DECISION_DATA.compare.length,8);
 for(const c of DECISION_DATA.compare){
  if(c.error){assert.throws(()=>compareJson(c.left,c.right),/Duplicate/);continue;}
  const report=compareJson(c.left,c.right);
  assert.deepEqual(report.differences.map(d=>d.path),c.paths,c.id);
  assert.deepEqual(report.differences.map(d=>d.change),c.changes,c.id);
  assert.equal(report.equal,c.paths.length===0);assert.equal(report.limited,false);
 }
});
test('fixture source and published browser data agree, including exact numeric source tokens',()=>{
 const source=JSON.parse(readFileSync(new URL('decision-guide-fixtures.json',root),'utf8'));
 assert.deepEqual(source,DECISION_DATA);
 assert.ok(source.compare[0].right.includes('9007199254740993'));
});
test('the exact JavaScript snippet published in the pointer guide is runnable and read-only',()=>{
 const published=slug=>decodeHTML(readFileSync(new URL('dist/guides/'+slug+'/index.html',root),'utf8').match(/<pre><code>([\s\S]*?)<\/code><\/pre>/)[1]);
 const data={code:published('compare-json-files'),html:published('css-clamp-fluid-typography')};
 const output=[],context=vm.createContext({console:{log:value=>output.push(String(value))}});
 vm.runInContext(data.code,context);assert.deepEqual(output,['true','001','literal','true']);
 assert.equal(vm.runInContext('atPointer({"":false},"/")',context),false);
 for(const pointer of ['/rows/00/id','/~2','/missing','not-a-pointer'])assert.throws(()=>vm.runInContext('atPointer(example,'+JSON.stringify(pointer)+')',context));
 assert.equal(vm.runInContext('example.rows[0].id',context),'001');
 assert.ok(data.html.includes(DECISION_DATA.fluid.expression));
 assert.equal(data.html.includes('html { font-size:'),false);
});
