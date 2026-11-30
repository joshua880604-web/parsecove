import test from 'node:test';
import assert from 'node:assert/strict';
import {evaluateRegex,regexReportJSON} from '../dist/assets/regex-core.js';
import {startRegexJob} from '../dist/assets/regex-runner.js';
const run=(pattern,flags,input,replacement='')=>evaluateRegex({pattern,flags,input,replacement});

test('matches, captures and replacement agree with native JavaScript for complete searches',()=>{
 const cases=[['id=(?<id>\\d+)','gu','id=001; name=Lin\nid=002; name=Mei'],['(a)?(b*)','g','b ab x'],['(?<a>a)?(?<b>b*)','g','b ab x'],['(?=)','gu','A😀B'],['(?=)','g','A😀B'],['\\d+','gy','12 34'],['\\d+','y','x12'],['(x)(y)','d','xxyz'],['(?<=(x))y','dg','xy xy'],['^a.+$','gms','ab\nac\nz'],['not-here','','unchanged'],['a','g','aaa']];
 const templates=['','$&','$$','$1/$2/$3/$0','$01-$09-$10-$12-$99-$100','$$1-$$&-$&',"<$`>|<$&>|<$'>",'$<a>:$<b>:$<id>:$<missing>:$<>','$<broken $&','\\n','prefix\n$&\nend'];
 for(const [pattern,flags,input] of cases)for(const replacement of templates){
  const result=run(pattern,flags,input,replacement),regex=new RegExp(pattern,flags),native=input.replace(new RegExp(pattern,flags),replacement);
  assert.equal(result.replacement.text,native,JSON.stringify({pattern,flags,input,replacement}));assert.equal(result.matchesLimited,false);
  const matches=regex.global?[...input.matchAll(regex)]:(()=>{const m=regex.exec(input);return m?[m]:[];})();
  assert.deepEqual(result.matches.map(m=>[m.start,m.end,m.value,m.captures]),matches.map(m=>[m.index,m.index+m[0].length,m[0],m.slice(1).map(v=>v??null)]));
 }
});
test('unmatched versus empty groups, named keys and d ranges preserve native values',()=>{
 const result=run('(a)?(b*)','d','x','$1:$2');assert.deepEqual(result.matches[0].captures,[null,'']);assert.deepEqual(result.matches[0].indices.captures,[null,[0,0]]);
 const named=run('(?<__proto__>x)(?<constructor>y)?','dg','x','$<__proto__>-$<constructor>');
 assert.equal(named.matches[0].groups.__proto__,'x');assert.equal(named.matches[0].groups.constructor,null);assert.equal(named.replacement.text,'x-');
 assert.equal(JSON.parse(regexReportJSON(named)).matches[0].groups.__proto__,'x');assert.equal({}.polluted,undefined);
 const behind=run('(?<=(x))y','d','xy','$1');assert.deepEqual(behind.matches[0].indices.captures,[[0,1]]);assert.equal(behind.matches[0].start,1);
});
test('zero-width Unicode advancement and UTF-16 preservation avoid loops and lossy text export',()=>{
 assert.deepEqual(run('(?=)','gu','A😀B').matches.map(m=>m.start),[0,1,3,4]);
 assert.deepEqual(run('(?=)','g','A😀B').matches.map(m=>m.start),[0,1,2,3,4]);
 const split=run('.','','😀','');assert.equal(split.replacement.text,'\ude00');assert.equal(split.replacement.wellFormed,false);
 assert.ok(regexReportJSON(split).includes('\\ude00'));assert.equal(JSON.parse(regexReportJSON(split)).replacement.text,'\ude00');
 const controls=run('x','g','\ufeffx\0\nx','Y$&');assert.equal(controls.replacement.text,'\ufeffYx\0\nYx');assert.equal(controls.replacement.wellFormed,true);
 assert.equal(run('','','','X').replacement.text,'X');assert.equal(run('z','','abc','X').replacement.text,'abc');
});
test('global match cap is explicit and blocks partial replacement, including empty matches',()=>{
 const exact=run('a','g','a'.repeat(500),'');assert.equal(exact.matchesRecorded,500);assert.equal(exact.matchesLimited,false);assert.equal(exact.replacement.text,'');
 const capped=run('a','g','a'.repeat(501),'X');assert.equal(capped.matchesRecorded,500);assert.equal(capped.matchesLimited,true);assert.equal(capped.replacement.text,null);
 assert.equal(run('','g','a'.repeat(499)).matchesLimited,false);assert.equal(run('','g','a'.repeat(500)).matchesLimited,true);
});
test('input, capture, replacement and report limits never silently truncate exported values',()=>{
 for(const args of [['x'.repeat(10001),'','',''],['','g'.repeat(17),'',''],['','','x'.repeat(200001),''],['','','','x'.repeat(10001)]])assert.throws(()=>run(...args),/exceeds/);
 assert.throws(()=>run('()'.repeat(101),'','',''),/100 numbered/);
 assert.throws(()=>run('(?<all>a+)','','a'.repeat(200000)),/500,000/);
 const large=run('a','g','a'.repeat(101),'x'.repeat(10000));assert.equal(large.matchesLimited,false);assert.equal(large.replacement.complete,false);assert.match(large.replacement.message,/1,000,000/);
 const suffix=run('a','g','a'.repeat(500)+'Z'.repeat(199500),"$'");assert.equal(suffix.replacement.text,null);
 const report=run('(\0+)','','\0'.repeat(200000));assert.throws(()=>regexReportJSON(report),/3,000,000/);
 for(const [pattern,flags] of [['[',''],['a','gg'],['a','uv'],['a','z']])assert.throws(()=>run(pattern,flags,'x'));
 assert.throws(()=>evaluateRegex({pattern:null,flags:'',input:'',replacement:''}),/must be text/);
});
test('many bounded replacement templates match native fallback rules without executing code',()=>{
 const patterns=['(a)(b)?','(?<left>a)(?<right>b)?','(a)(b)(c)(d)(e)(f)(g)(h)(i)(j)'];
 const tokens=['$','$0','$1','$2','$3','$01','$02','$09','$10','$11','$99','$100','$$','$&',"$`","$'",'$<left>','$<right>','$<unknown>','$<>','$<missing','x','\\n','😀'];
 for(const pattern of patterns)for(let i=0;i<tokens.length;i++)for(let j=0;j<tokens.length;j++){
  const input='!ab abcdefghij?',replacement=tokens[i]+'|'+tokens[j];assert.equal(run(pattern,'g',input,replacement).replacement.text,input.replace(new RegExp(pattern,'g'),replacement),JSON.stringify({pattern,replacement}));
 }
});
test('runner terminates workers on success, timeout, cancellation, startup and capability failures',async()=>{
 function fake(){return {terminated:0,posted:[],terminate(){this.terminated++;},postMessage(value){this.posted.push(value);}};}
 const worker=fake(),success=startRegexJob({pattern:'a'},{makeWorker:()=>worker,startupMs:100,runMs:100});
 worker.onmessage({data:{type:'ready'}});assert.deepEqual(worker.posted,[{pattern:'a'}]);
 worker.onmessage({data:{type:'result',report:{ok:true},json:'{}\n'}});assert.deepEqual(await success.promise,{report:{ok:true},json:'{}\n'});assert.equal(worker.terminated,1);
 worker.onmessage({data:{type:'result',report:{stale:true}}});assert.equal(worker.terminated,1);
 const slow=fake(),deadline=startRegexJob({},{makeWorker:()=>slow,startupMs:100,runMs:10});slow.onmessage({data:{type:'ready'}});await assert.rejects(deadline.promise,/Stopped after 2 seconds/);assert.equal(slow.terminated,1);
 const stopped=fake(),cancelled=startRegexJob({},{makeWorker:()=>stopped,startupMs:100});cancelled.cancel();await assert.rejects(cancelled.promise,{name:'AbortError'});assert.equal(stopped.terminated,1);
 const never=fake(),startup=startRegexJob({},{makeWorker:()=>never,startupMs:10});await assert.rejects(startup.promise,/could not start/);assert.equal(never.terminated,1);
 await assert.rejects(startRegexJob({},{makeWorker:()=>{throw Error('No Worker');}}).promise,/Web Workers are unavailable/);
 const failed=fake(),error=startRegexJob({},{makeWorker:()=>failed});failed.onerror({preventDefault(){}});await assert.rejects(error.promise,/worker failed/);assert.equal(failed.terminated,1);
});
