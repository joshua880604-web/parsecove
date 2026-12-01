import test from 'node:test';
import assert from 'node:assert/strict';
import {matchesSearch} from '../dist/assets/discovery-core.js';

test('task search matches every literal word regardless of order, spacing or direction notation',()=>{
 const text='CSV ↔ JSON export JSON to CSV order items flatten JSON source tree';
 for(const query of ['order items','items order','JSON-to-CSV','  csv  JSON  ','JSON→CSV','ＪＳＯＮ tree',''])assert.equal(matchesSearch(text,query),true,query);
 for(const query of ['json images','svg','csv.*','[json]','order nonexistent'])assert.equal(matchesSearch(text,query),false,query);
});
