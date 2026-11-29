import test from 'node:test';
import assert from 'node:assert/strict';
import {generateClamp,evaluateClamp,clampDefaults} from '../dist/assets/clamp-core.js';
test('clamp endpoints, midpoint and outside bounds',()=>{
 const r=generateClamp(clampDefaults);
 assert.equal(r.expression,'clamp(1rem, calc(0.5rem + 2vw), 2rem)');
 assert.equal(r.css,'.fluid-text {\n  font-size: clamp(1rem, calc(0.5rem + 2vw), 2rem);\n}');
 for(const [w,size] of [[100,16],[400,16],[800,24],[1200,32],[1600,32]])assert.equal(evaluateClamp(r,w),size);
});
test('descending and equal sizes keep sorted clamp bounds',()=>{
 const r=generateClamp({...clampDefaults,start:'32',end:'16'});
 assert.equal(r.expression,'clamp(1rem, calc(2.5rem - 2vw), 2rem)');
 for(const [w,size] of [[100,32],[400,32],[800,24],[1200,16],[1600,16]])assert.equal(evaluateClamp(r,w),size);
 assert.equal(generateClamp({...clampDefaults,end:'16'}).expression,'clamp(1rem, 1rem, 1rem)');
});
test('input units and root-dependent versus pixel output semantics',()=>{
 const rem=generateClamp({...clampDefaults,start:'1',end:'2',inputUnit:'rem'});
 assert.equal(rem.expression,generateClamp(clampDefaults).expression);
 assert.equal(evaluateClamp(rem,800,20),26);
 assert.equal(evaluateClamp(rem,500,20),20);
 assert.equal(evaluateClamp(rem,1500,20),40);
 const px=generateClamp({...clampDefaults,outputUnit:'px'});
 assert.equal(px.expression,'clamp(16px, calc(8px + 2vw), 32px)');
 assert.equal(evaluateClamp(px,800,32),24);
});
test('validate numeric shapes, units, roots, size and viewport bounds',()=>{
 for(const key of ['start','end','minWidth','maxWidth','root'])for(const val of ['','NaN','Infinity','1e3','16px','-1','0'])assert.throws(()=>generateClamp({...clampDefaults,[key]:val}),key+': '+val);
 for(const v of [{maxWidth:'400'},{maxWidth:'300'},{minWidth:'400.5'},{minWidth:'99'},{maxWidth:'10001'},{root:'101'},{start:'1001'},{start:'100',root:'20',inputUnit:'rem'},{inputUnit:'em'},{outputUnit:'vw'}])assert.throws(()=>generateClamp({...clampDefaults,...v}));
});
test('fractional inputs and negative intercepts preserve endpoint intent',()=>{
 for(const root of [10,16,20,32,100])for(const outputUnit of ['rem','px'])for(const [a,b] of [[12.5,35.75],[35.75,12.5],[.01,1000],[1000,.01],[.01,.01]]){
  const r=generateClamp({...clampDefaults,start:String(a),end:String(b),root:String(root),minWidth:'333',maxWidth:'1229',outputUnit});
  assert.ok(Math.abs(evaluateClamp(r,333)-a)<1e-10);
  assert.ok(Math.abs(evaluateClamp(r,781)-(a+b)/2)<1e-10);
  assert.ok(Math.abs(evaluateClamp(r,1229)-b)<1e-10);
  assert.ok(!r.expression.includes('+-')&&!r.expression.includes('+ -'));
 }
 assert.match(generateClamp({...clampDefaults,start:'12',end:'80',minWidth:'800',maxWidth:'1000'}).expression,/calc\(-/);
});
