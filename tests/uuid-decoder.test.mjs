import test from 'node:test';
import assert from 'node:assert/strict';
import {decodeUuid,inspectUuidInput} from '../dist/assets/uuid-inspect-core.js';
const v1='c232ab00-9414-11ec-b3c8-9f6bdeced846',v6='1ec9414c-232a-6b00-b3c8-9f6bdeced846',v7='017f22e2-79b0-7cc3-98c4-dc0c0c07398f';
test('RFC v1/v6/v7 vectors decode to the same independently specified instant',()=>{
 for(const uuid of [v1,v6,v7]){
  const r=decodeUuid(uuid);assert.equal(r.valid,true);assert.equal(r.utc,'2022-02-22T19:22:22.000Z');assert.equal(r.unixMilliseconds,'1645557742000');assert.equal(r.unixNanoseconds,'1645557742000000000');assert.equal(r.subMillisecondNanoseconds,0);
 }
 assert.equal(decodeUuid(v1).node,'9f:6b:de:ce:d8:46');assert.equal(decodeUuid(v6).clockSequence,13256);
});
test('Gregorian 100 ns precision survives, including a negative instant before Unix epoch',()=>{
 assert.equal(decodeUuid('c232ab01-9414-11ec-b3c8-9f6bdeced846').unixNanoseconds,'1645557742000000100');
 for(const id of ['13813fff-1dd2-11b2-8000-000000000000','1b21dd21-3813-6fff-8000-000000000000']){
  const r=decodeUuid(id);assert.equal(r.unixNanoseconds,'-100');assert.equal(r.unixMilliseconds,'-1');assert.equal(r.subMillisecondNanoseconds,999900);assert.equal(r.utc,'1969-12-31T23:59:59.999Z');
 }
 assert.equal(decodeUuid('00000000-0000-1000-8000-000000000000').utc,'1582-10-15T00:00:00.000Z');
});
test('defined versions and special values never invent a creation time',()=>{
 for(const version of [2,3,4,5,8]){const r=decodeUuid(`00000000-0000-${version}000-8000-000000000001`);assert.equal(r.version,version);assert.equal(r.utc,null);assert.equal(r.unixNanoseconds,null);}
 for(const [id,type,integer] of [['00000000-0000-0000-0000-000000000000','Nil UUID','0'],['ffffffff-ffff-ffff-ffff-ffffffffffff','Max UUID','340282366920938463463374607431768211455']]){const r=decodeUuid(id);assert.equal(r.type,type);assert.equal(r.version,null);assert.equal(r.unsignedInteger,integer);assert.equal(r.utc,null);}
});
test('flexible forms are opt-in and normalize to one canonical spelling',()=>{
 for(const input of [v7.replaceAll('-',''),'{'+v7+'}','URN:UUID:'+v7.toUpperCase()]){
  assert.throws(()=>decodeUuid(input));const r=decodeUuid(input,{flexible:true});assert.equal(r.uuid,v7);assert.notEqual(r.inputFormat,'canonical');
 }
 for(const value of ['zzzzzzzz-0000-4000-8000-000000000000','00000000-0000-9000-8000-000000000000','00000000-0000-4000-7000-000000000000','<script>',v7+'\0','urn:uuid:{'+v7+'}'])assert.throws(()=>decodeUuid(value,{flexible:true}));
});
test('batch reports retain every line and error; limits precede work',()=>{
 const r=inspectUuidInput(v7+'\r\nwrong\r\n\r\n'+v1+'\r\n');assert.equal(r.total,4);assert.equal(r.valid,2);assert.equal(r.invalid,2);assert.deepEqual(r.records.map(x=>x.line),[1,2,3,4]);assert.equal(r.records[1].input,'wrong');assert.equal(r.records[2].input,'');
 assert.equal(inspectUuidInput(v7+'\n').uuid,v7);assert.equal(inspectUuidInput(Array(1000).fill(v7).join('\n')).valid,1000);
 for(const input of ['',Array(1001).fill(v7).join('\n'),'x'.repeat(100001)])assert.throws(()=>inspectUuidInput(input));
});
