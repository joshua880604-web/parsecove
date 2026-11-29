import test from 'node:test';
import assert from 'node:assert/strict';
import {webcrypto} from 'node:crypto';
import {htmlEncode,htmlDecode} from '../dist/assets/html-entities-core.js';
import {urlTransform,ENCODING_INPUT_LIMIT} from '../dist/assets/encoding-core.js';
import {generateUuids,formatUuids} from '../dist/assets/uuid-core.js';

test('HTML essential encoding preserves Unicode and treats existing entities as another layer',()=>{
 const raw='<a title="x&y">\'中💡\'</a>';
 assert.equal(htmlEncode(raw),'&lt;a title=&quot;x&amp;y&quot;&gt;&#39;中💡&#39;&lt;/a&gt;');
 assert.equal(htmlDecode(htmlEncode(raw)),raw);
 assert.equal(htmlEncode('&amp;'),'&amp;amp;');
 assert.equal(htmlDecode('&amp;lt;'),'&lt;');
 assert.equal(htmlDecode('<script>&amp;</script>'),'<script>&</script>');
 for(const s of ['','\uFEFF\r\n',String.fromCodePoint(1,9,10,13,31,127,128,160,0xd7ff,0xe000,0xfffd,0x10000,0x10ffff)])assert.equal(htmlDecode(htmlEncode(s)),s);
 const ascii=htmlEncode('世界 👋 & "','ascii');assert.match(ascii,/^[\x00-\x7F]*$/);assert.equal(htmlDecode(ascii),'世界 👋 & "');
});
test('HTML named references follow text, attribute and terminated contexts',()=>{
 assert.equal(htmlDecode('&notit; &copy=1'),'¬it; ©=1');
 assert.equal(htmlDecode('&notit; &copy=1','attribute'),'&notit; &copy=1');
 assert.equal(htmlDecode('&copy &copy; &#65 &#65;','terminated'),'&copy © &#65 A');
 assert.equal(htmlDecode('&notin;&NotEqualTilde;&nbsp;'),'∉\u2242\u0338\u00a0');
 assert.equal(htmlDecode('&AMP;&amp;&Amp;'),'&&&Amp;');
 assert.equal(htmlDecode('&madeup; &#x; &#;'),'&madeup; &#x; &#;');
});
test('HTML numeric references use Unicode replacement and legacy control mappings',()=>{
 assert.equal(htmlDecode('&#65;&#x1F4A1;&#65'),'A💡A');
 assert.equal(htmlDecode('&#0;&#xD800;&#x110000;'),'���');
 assert.equal(htmlDecode('&#128; &#x80;'),'€ €');
 for(const v of ['\ud800','\udfff']){assert.throws(()=>htmlEncode(v),/Unicode/);assert.throws(()=>htmlDecode(v),/Unicode/);}
 assert.throws(()=>htmlEncode('\0'),/U\+0000/);
 assert.throws(()=>htmlEncode('\u0080','ascii'),/control character/);
 for(const context of ['constructor','__proto__','xml'])assert.throws(()=>htmlDecode('&amp;',context));
 assert.throws(()=>htmlEncode('a','unknown'));
});
test('URL component, full URI and form values have distinct delimiter and plus rules',()=>{
 assert.equal(urlTransform('a b+c&d=e'),'a%20b%2Bc%26d%3De');
 assert.equal(urlTransform('a b+c&d=e',{context:'uri'}),'a%20b+c&d=e');
 assert.equal(urlTransform('a b+c&d=e',{context:'form'}),'a+b%2Bc%26d%3De');
 assert.equal(urlTransform("!'()~*",{context:'form'}),'%21%27%28%29%7E*');
 assert.equal(urlTransform("!'()~*"),"!'()~*");
 assert.equal(urlTransform('a+b%2Bc',{operation:'decode'}),'a+b+c');
 assert.equal(urlTransform('a+b%2Bc',{operation:'decode',context:'form'}),'a b+c');
 assert.equal(urlTransform('%2f%3F%26',{operation:'decode',context:'uri'}),'%2f%3F%26');
 assert.equal(urlTransform('%2f%3F%26',{operation:'decode'}),'/?&');
 assert.equal(urlTransform('%2520',{operation:'decode'}),'%20');
 assert.equal(urlTransform('%20'),'%2520');
});
test('URL text round trips preserve bytes represented by well-formed Unicode without normalization',()=>{
 for(const context of ['component','uri','form'])for(const value of ['','\0','\uFEFF\r\n','世界 👋','e\u0301',"x+y&='~",'  surrounding spaces  ']){
  const encoded=urlTransform(value,{context});
  assert.equal(urlTransform(encoded,{context,operation:'decode'}),value);
 }
 for(const context of ['component','uri','form']){
  for(const s of ['%','%0','%GG','%FF','%C3%28','%E2%82','%ED%A0%80','%C0%AF','%F4%90%80%80'])assert.throws(()=>urlTransform(s,{context,operation:'decode'}));
  assert.throws(()=>urlTransform('\ud800',{context}));
 }
 assert.throws(()=>urlTransform('a%GG',{operation:'decode'}),/character 2/);
 assert.throws(()=>urlTransform('👋%',{operation:'decode'}),/character 3/);
 assert.throws(()=>urlTransform('a',{operation:'escape'}));assert.throws(()=>urlTransform('a',{context:'constructor'}));
});
test('encoding input budgets apply before expansion',()=>{
 const over='x'.repeat(ENCODING_INPUT_LIMIT+1);
 for(const fn of [htmlEncode,htmlDecode,urlTransform])assert.throws(()=>fn(over),/250,000/);
 assert.equal(htmlEncode('&'.repeat(ENCODING_INPUT_LIMIT)).length,ENCODING_INPUT_LIMIT*5);
 assert.equal(urlTransform(' '.repeat(ENCODING_INPUT_LIMIT)).length,ENCODING_INPUT_LIMIT*3);
});
test('UUID fallback masks version/variant and zero-pads canonical groups',()=>{
 const source={getRandomValues(bytes){bytes.fill(0);return bytes;}};
 assert.deepEqual(generateUuids('1',source),['00000000-0000-4000-8000-000000000000']);
 source.getRandomValues=bytes=>{assert.equal(bytes.length,16);bytes.fill(255);return bytes;};
 assert.deepEqual(generateUuids('1',source),['ffffffff-ffff-4fff-bfff-ffffffffffff']);
 let calls=0;const native={getRandomValues(){throw Error('wrong branch');},randomUUID(){calls++;return '919108f7-52d1-4320-9bac-f847db4148a8';}};
 assert.equal(generateUuids(3,native).length,3);assert.equal(calls,3);
});
test('UUID count validation and Web Crypto requirement do not fall back to weaker sources',()=>{
 for(const value of ['','0','1001','-1','1.5','1e3','NaN','01x'])assert.throws(()=>generateUuids(value,webcrypto));
 assert.throws(()=>generateUuids(1,{}),/Web Crypto/);
 const ids=generateUuids(1000,webcrypto);assert.equal(ids.length,1000);assert.equal(new Set(ids).size,1000);
 assert.ok(ids.every(id=>/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(id)));
});
test('UUID formatting preserves the chosen IDs and exact record terminators',()=>{
 const ids=['919108f7-52d1-4320-9bac-f847db4148a8','00000000-0000-4000-8000-000000000000'];
 const original=[...ids];assert.equal(formatUuids(ids),ids.join('\n')+'\n');
 assert.deepEqual(JSON.parse(formatUuids(ids,{format:'json',uppercase:true})),ids.map(id=>id.toUpperCase()));
 assert.deepEqual(ids,original);assert.equal(formatUuids([]),'');
 assert.throws(()=>formatUuids(['not a UUID']));assert.throws(()=>formatUuids(ids,{format:'csv'}));
});
