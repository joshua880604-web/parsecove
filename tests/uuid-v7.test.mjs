import test from 'node:test';
import assert from 'node:assert/strict';
import {webcrypto} from 'node:crypto';
import {generateUuidV7s,generateUuids,inspectUuid,formatUuids} from '../dist/assets/uuid-core.js';

test('RFC 9562 Appendix A.6 vector encodes and decodes exactly',()=>{
 const reference='017f22e2-79b0-7cc3-98c4-dc0c0c07398f';
 const source={getRandomValues(bytes){bytes.set(Buffer.from('0cc318c4dc0c0c07398f','hex'));return bytes;}};
 assert.deepEqual(generateUuidV7s(1,{milliseconds:'1645557742000',source}),[reference]);
 assert.deepEqual(inspectUuid(reference.toUpperCase()),{uuid:reference,version:7,variant:'RFC 9562 (10xx)',unixMilliseconds:'1645557742000',utc:'2022-02-22T19:22:22.000Z',timestampHex:'017f22e279b0'});
});
test('v7 timestamp boundaries retain all 48 bits, including zero padding and future dates',()=>{
 for(const milliseconds of ['0','1','4294967295','4294967296','281474976710655']){
  for(const fill of [0,255]){
   const source={getRandomValues(bytes){bytes.fill(fill);return bytes;}};
   const [id]=generateUuidV7s(1,{milliseconds,source}),inspected=inspectUuid(id);
   assert.equal(inspected.unixMilliseconds,milliseconds);assert.equal(inspected.version,7);
   assert.equal(new Date(inspected.utc).getTime(),Number(milliseconds));
   assert.equal(id.slice(14,18),fill?'7fff':'7000');assert.equal(id[19],fill?'b':'8');
  }
 }
});
test('v7 validates timestamp and bounded counts before drawing random bytes',()=>{
 let calls=0;const source={getRandomValues(b){calls++;return b;}};
 for(const milliseconds of ['',-1,1.5,'1e3',NaN,Infinity,'281474976710656','0x123','1645557742000.0'])assert.throws(()=>generateUuidV7s(1,{milliseconds,source}),/whole Unix milliseconds/);
 for(const n of [0,1001,-1,1.1,'1e2'])assert.throws(()=>generateUuidV7s(n,{milliseconds:0,source}));
 assert.equal(calls,0);assert.throws(()=>generateUuidV7s(1,{milliseconds:0,source:{}}),/Web Crypto/);
});
test('v7 uses fresh random tails per ID and preserves batch IDs during formatting',()=>{
 const ids=generateUuidV7s(1000,{milliseconds:1645557742000,source:webcrypto});
 assert.equal(ids.length,1000);assert.equal(new Set(ids).size,1000);
 assert.ok(ids.every(id=>id.startsWith('017f22e2-79b0-7')&&/^[89ab]/.test(id.slice(19))));
 const original=[...ids];assert.deepEqual(JSON.parse(formatUuids(ids,{format:'json',uppercase:true})),ids.map(id=>id.toUpperCase()));
 assert.equal(formatUuids(ids),ids.join('\n')+'\n');assert.deepEqual(ids,original);
 // No accidental monotonicity promise: the timestamp stays fixed, tails may fall.
 let turn=0;const source={getRandomValues(b){b.fill(turn++===0?255:0);return b;}};
 const unordered=generateUuidV7s(2,{milliseconds:1,source});assert.ok(unordered[0]>unordered[1]);
});
test('v4 remains the default and has no extractable creation time',()=>{
 const [id]=generateUuids(1,webcrypto),result=inspectUuid(id);
 assert.equal(result.version,4);assert.equal(result.unixMilliseconds,null);assert.equal(result.utc,null);
 for(const value of ['<img src=x>','017f22e2-79b0-7cc3-78c4-dc0c0c07398f','017f22e2-79b0-6cc3-98c4-dc0c0c07398f','urn:uuid:'+id,'{'+id+'}',id+'z',null])assert.throws(()=>inspectUuid(value),/canonical UUID v4 or v7/);
});
