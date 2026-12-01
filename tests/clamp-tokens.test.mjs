import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {decodeHTML} from 'entities';
import {generateClamp,clampDefaults,evaluateClamp} from '../dist/assets/clamp-core.js';
import {generateClampTokens} from '../dist/assets/clamp-tokens-core.js';
import {CLAMP_TOKEN_CASE} from '../dist/assets/clamp-token-cases.js';
const CASE=JSON.parse(readFileSync(new URL('../clamp-token-cases.json',import.meta.url),'utf8'));

test('container width is explicit and the existing viewport rule stays compatible',()=>{
 const original=generateClamp(clampDefaults),container=generateClamp({...clampDefaults,widthUnit:'cqw'});
 assert.equal(original.expression,'clamp(1rem, calc(0.5rem + 2vw), 2rem)');
 assert.equal(original.css,'.fluid-text {\n  font-size: '+original.expression+';\n}');
 assert.equal(container.expression,'clamp(1rem, calc(0.5rem + 2cqw), 2rem)');
 assert.match(container.css,/container-type: inline-size;/);assert.match(container.css,/writing-mode: horizontal-tb;/);
 for(const unit of ['cqi','vh','rem',''])assert.throws(()=>generateClamp({...clampDefaults,widthUnit:unit}),/reference|viewport width/);
});
test('the complete named case matches independent expressions, CSS bytes and reference points',()=>{
 assert.deepEqual(CLAMP_TOKEN_CASE,CASE);
 const batch=generateClampTokens(CASE.input,CASE.settings,{prefix:CASE.prefix});
 assert.equal(batch.css,CASE.expectedCss);assert.deepEqual(batch.manifest.reference,{root:16,inputUnit:'px',outputUnit:'rem',widthUnit:'cqw',minWidth:400,maxWidth:1200});
 for(const [width,expected] of Object.entries(CASE.checks))assert.deepEqual(batch.tokens.map(token=>evaluateClamp(token.rule,Number(width))),expected);
 assert.deepEqual(batch.tokens.map(token=>evaluateClamp(token.rule,800,20)),[23,39,6]);
 assert.deepEqual(JSON.parse(batch.json),batch.manifest);assert.ok(batch.json.endsWith('\n'));
 assert.deepEqual(batch.manifest.tokens[2].input,{start:'0',end:'16'});
});
test('spacing zeroes, decreases, constants and rem input retain their explicit policies',()=>{
 const batch=generateClampTokens('zero,0,0\ndown,32,0\nfixed,16,16\n',clampDefaults);
 assert.equal(batch.tokens[0].rule.expression,'clamp(0rem, 0rem, 0rem)');
 assert.equal(batch.tokens[1].rule.expression,'clamp(0rem, calc(3rem - 4vw), 2rem)');
 assert.equal(evaluateClamp(batch.tokens[1].rule,800),16);
 assert.equal(batch.tokens[2].rule.expression,'clamp(1rem, 1rem, 1rem)');
 assert.throws(()=>generateClamp({...clampDefaults,start:'0'}));
 const rem=generateClampTokens('body,1,2',{...clampDefaults,inputUnit:'rem',root:'20',outputUnit:'px',widthUnit:'cqw'});
 assert.equal(rem.tokens[0].rule.expression,'clamp(20px, calc(10px + 2.5cqw), 40px)');
 assert.equal(evaluateClamp(rem.tokens[0].rule,800,32),30);
});
test('all rows validate before a batch is returned; names never become arbitrary CSS',()=>{
 for(const bad of ['', 'name,start,end', 'a,1,2\na,3,4', 'a,1,2\n\nb,3,4', 'a,1,2,3', '"a",1,2', 'bad;},1,2', '--a,1,2', 'ä,1,2', 'a,1e3,2', 'a,-1,2', 'a,1,1001']){
  assert.throws(()=>generateClampTokens(bad,clampDefaults),undefined,bad);
 }
 assert.throws(()=>generateClampTokens('a,1,2\nb,1,NaN',clampDefaults),/Line 2/);
 for(const prefix of ['', '--x', '1foo', 'x;}body', 'a'.repeat(33)])assert.throws(()=>generateClampTokens('a,1,2',clampDefaults,{prefix}),/prefix/);
 const distinct=generateClampTokens('body,1,2\nBody,2,3',clampDefaults,{prefix:'app_v2'});assert.notEqual(distinct.tokens[0].property,distinct.tokens[1].property);
});
test('row, name and input budgets are bounded; CRLF and one final newline work',()=>{
 const raw=Array.from({length:30},(_,i)=>`step-${i},0,16`).join('\r\n')+'\r\n';
 assert.equal(generateClampTokens(raw,clampDefaults).tokens.length,30);
 assert.throws(()=>generateClampTokens(raw+'extra,1,2',clampDefaults),/30/);
 assert.throws(()=>generateClampTokens('a'.repeat(12001),clampDefaults),/12,000/);
 assert.throws(()=>generateClampTokens('a'.repeat(49)+',1,2',clampDefaults),/48/);
 assert.throws(()=>generateClampTokens('a,1,2',{...clampDefaults,maxWidth:'400'}),/Line 1/);
});
test('published container case retains exact source and complete CSS',()=>{
 const html=readFileSync(new URL('../dist/css-clamp-generator/index.html',import.meta.url),'utf8');
 for(const [id,value] of [['clamp-token-case-input',CASE.input],['clamp-token-case-css',CASE.expectedCss]]){
  const match=html.match(new RegExp(`<pre[^>]+id="${id}"><code>([\\s\\S]*?)</code></pre>`));assert.ok(match,id);assert.equal(decodeHTML(match[1]),value);
 }
 assert.match(html,/id="clamp-width-unit" disabled/);assert.match(html,/id="clamp-tokens-example" disabled/);
});
