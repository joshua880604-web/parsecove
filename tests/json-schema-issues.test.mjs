import test from 'node:test';
import assert from 'node:assert/strict';
import {schemaIssueView,filteredSchemaIssueReport} from '../dist/assets/json-schema-issues.js';

const issues=Array.from({length:27},(_,index)=>({keyword:index%3===0?'required':'type',message:index%3===0?'must have required property':'must be string',instancePath:`/items/${index}/a~1b`,schemaPath:`#/properties/items/anyOf/${index}/type`,instanceTarget:`/items/${index}`,schemaTarget:`/properties/items/anyOf/${index}/type`}));

test('keyword counts and stable paging refer to the complete listed preview',()=>{
 const v=schemaIssueView(issues,{page:2});assert.equal(v.total,27);assert.equal(v.pages,3);assert.equal(v.rows.length,7);assert.equal(v.rows[0].index,20);assert.deepEqual(v.keywords,[{name:'required',count:9},{name:'type',count:18}]);
 assert.equal(schemaIssueView(issues,{page:999}).page,2);assert.equal(schemaIssueView(issues,{page:-10}).page,0);assert.equal(schemaIssueView(issues,{page:NaN}).page,0);
});
test('literal path/message search composes with an exact keyword filter',()=>{
 const v=schemaIssueView(issues,{keyword:'type',query:' STRING '});assert.equal(v.matches.length,18);assert.equal(v.query,'string');assert.equal(v.rows[0].index,1);assert.equal(v.pages,2);
 assert.equal(schemaIssueView(issues,{query:'/items/12/'}).matches[0].index,12);
 assert.equal(schemaIssueView(issues,{query:'#/PROPERTIES/ITEMS/ANYOF/26/'}).matches[0].index,26);
 assert.equal(schemaIssueView(issues,{query:'.*'}).matches.length,0);
 assert.equal(schemaIssueView(issues,{keyword:'missing'}).matches.length,0);
 assert.equal(schemaIssueView(issues,{keyword:'required',query:'string'}).matches.length,0);
});
test('empty results retain zero matches, clamped pages and a bounded query',()=>{
 const v=schemaIssueView([],{query:'x'.repeat(500),page:5});assert.equal(v.total,0);assert.equal(v.page,0);assert.equal(v.pages,1);assert.deepEqual(v.rows,[]);assert.equal(v.query.length,256);
 const none=schemaIssueView(issues,{query:'no matching path',page:2});assert.equal(none.page,0);assert.equal(none.matches.length,0);
});
test('prototype-like keywords, Unicode and absent pointers are plain data',()=>{
 const list=[{keyword:'__proto__',message:'ΔΟΚΙΜΉ',instancePath:null,schemaPath:null},{keyword:'constructor',message:'literal [x]',instancePath:'',schemaPath:'#'}];
 assert.deepEqual(schemaIssueView(list).keywords,[{name:'__proto__',count:1},{name:'constructor',count:1}]);
 assert.equal(schemaIssueView(list,{query:'δοκιμή'}).rows[0].index,0);assert.equal(schemaIssueView(list,{query:'[x]'}).rows[0].index,1);
});
test('filtered exports retain verdict, truncation and original ordinals without mutating the original report',()=>{
 const result={valid:false,state:'invalid',issuesLimited:true,policy:'First failing route only',issues};const before=JSON.stringify(result);
 const filtered=filteredSchemaIssueReport(result,{keyword:'type',query:'/items/26/',page:9});
 assert.equal(filtered.validation.valid,false);assert.equal(filtered.validation.issuesLimited,true);assert.equal(filtered.listedIssues,27);assert.equal(filtered.matchingListedIssues,1);assert.equal(filtered.issues[0].listedIssue,27);assert.deepEqual(filtered.issues[0],{listedIssue:27,...issues[26]});assert.equal('issues' in filtered.validation,false);assert.equal(JSON.stringify(result),before);
 const empty=filteredSchemaIssueReport(result,{query:'absent'});assert.equal(empty.matchingListedIssues,0);assert.equal(empty.validation.valid,false);assert.equal(empty.validation.issuesLimited,true);
});
test('paging affects display only; export retains every matching listed issue',()=>{
 const result={valid:false,state:'invalid',issuesLimited:false,issues};
 assert.equal(schemaIssueView(issues,{keyword:'type',page:1}).rows.length,8);
 assert.equal(filteredSchemaIssueReport(result,{keyword:'type',page:1}).issues.length,18);
});
