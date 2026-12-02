import test from 'node:test';
import assert from 'node:assert/strict';
import {quickConvert} from '../dist/assets/home-conversion.js';

test('quick conversion uses UTF-8, exact JSON source numbers and explicit seconds',async()=>{
 assert.equal(await quickConvert('base64','A😀'),'QfCfmIA=');
 assert.equal(await quickConvert('base64',''),'');
 assert.equal(await quickConvert('json','{"id":9007199254740993,"value":1e+500}'),'{\n  "id": 9007199254740993,\n  "value": 1e+500\n}');
 assert.equal(await quickConvert('timestamp','-1'),'1969-12-31T23:59:59.000Z');
 await assert.rejects(quickConvert('timestamp','1700000000.5'),/whole-number/);
 await assert.rejects(quickConvert('json','{"id":1,"id":2}'),/Duplicate JSON key/);
 await assert.rejects(quickConvert('base64','\ud800'),/invalid Unicode surrogate/);
 await assert.rejects(quickConvert('base64','x'.repeat(8001)),/8,000/);
 await assert.rejects(quickConvert('__proto__','x'),/Choose/);
});
