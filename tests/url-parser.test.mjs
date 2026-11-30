import test from 'node:test';
import assert from 'node:assert/strict';
import {parseWebURL,serializeURLResult,URL_QUERY_LIMIT} from '../dist/assets/url-parser-core.js';

const SAMPLE='https://example.com:8443/a%20b?tag=one&tag=two&empty=&flag&plus=a+b&literal=a%2Bb#part';

test('repeated parameters, equals-sign syntax and plus rules survive ordered JSON export',()=>{
 const result=parseWebURL(SAMPLE),pairs=result.query.pairs;
 assert.equal(result.components.hostname,'example.com');assert.equal(result.components.port,'8443');
 assert.equal(result.components.pathname,'/a%20b');assert.equal(result.components.hash,'#part');
 assert.deepEqual(pairs.map(p=>[p.name,p.value]),[...new URL(SAMPLE).searchParams]);
 assert.deepEqual(result.query.duplicateNames,[{name:'tag',count:2}]);
 assert.equal(pairs[2].hasEquals,true);assert.equal(pairs[3].hasEquals,false);
 assert.equal(pairs[4].value,'a b');assert.equal(pairs[5].value,'a+b');
 const literal=parseWebURL(SAMPLE,{plusAsSpace:false});
 assert.equal(literal.query.pairs[4].value,'a+b');assert.equal(literal.query.pairs[5].value,'a+b');
 const json=serializeURLResult(result);assert.ok(json.endsWith('\n'));assert.deepEqual(JSON.parse(json),pairs);
 assert.deepEqual(JSON.parse(serializeURLResult(result,'details')),result);
 assert.throws(()=>serializeURLResult(result,'other'),/Choose/);
});

test('relative resolution requires an explicit base and follows browser query inheritance',()=>{
 const base='https://example.com/app/pages/index.html?old=1';
 assert.throws(()=>parseWebURL('../report'),/explicit.*base/i);
 const r=parseWebURL('../report?tag=one&tag=two#part',{base});
 assert.equal(r.normalizedURL,'https://example.com/app/report?tag=one&tag=two#part');
 assert.equal(r.inputType,'relative');assert.equal(r.baseUsed,base);
 const inherited=parseWebURL('#section',{base});assert.equal(inherited.query.inputQuery,null);
 assert.equal(inherited.query.serializedQuery,'old=1');assert.equal(inherited.query.pairs[0].name,'old');
 assert.equal(parseWebURL('next',{base}).query.serializedQuery,null);
 assert.equal(parseWebURL('?fresh=2',{base}).normalizedURL,'https://example.com/app/pages/index.html?fresh=2');
 assert.equal(parseWebURL('//other.example:8080/x',{base}).normalizedURL,'https://other.example:8080/x');
 const absolute=parseWebURL('https://valid.example/',{base:'not a base'});
 assert.equal(absolute.baseUsed,null);assert.equal(absolute.inputType,'absolute');
});

test('WHATWG normalization is visible while original source and serialized fields remain available',()=>{
 const input='HTTPS://bücher.example:443/a/../café?q=café#résumé';
 const r=parseWebURL(input);
 assert.equal(r.input,input);assert.equal(r.normalizedURL,new URL(input).href);
 assert.equal(r.components.hostname,'xn--bcher-kva.example');assert.equal(r.components.port,'');
 assert.equal(r.components.pathname,'/caf%C3%A9');assert.equal(r.query.inputQuery,'q=café');
 assert.equal(r.query.pairs[0].encodedValue,'caf%C3%A9');assert.equal(r.query.pairs[0].value,'café');
 const ipv6=parseWebURL('http://user:p%40ss@[2001:db8::1]:8080/path');
 assert.equal(ipv6.components.hostname,'[2001:db8::1]');assert.equal(ipv6.components.host,'[2001:db8::1]:8080');
 assert.equal(ipv6.components.password,'p%40ss');assert.equal(ipv6.components.origin,'http://[2001:db8::1]:8080');
 assert.equal(parseWebURL('http://example.com:80/').components.port,'');
});

test('malformed query bytes are reported per field without corrupting valid pairs or structural results',()=>{
 const r=parseWebURL('https://example.com/%FF?valid=a%2Bb&bad=%FF&broken=%GG&%ZZ=name&%ED%A0%80=%E2%82#%GG');
 assert.equal(r.components.pathname,'/%FF');assert.equal(r.components.hash,'#%GG');
 assert.equal(r.query.decodingErrors,5);assert.equal(r.query.pairs[0].value,'a+b');
 assert.equal(r.query.pairs[1].value,null);assert.equal(r.query.pairs[1].encodedValue,'%FF');
 assert.equal(r.query.pairs[2].value,null);assert.equal(r.query.pairs[3].name,null);
 assert.deepEqual(r.query.pairs[4].errors.map(e=>e.part),['name','value']);
 assert.equal(JSON.parse(serializeURLResult(r))[1].value,null);
});

test('splitting happens before decoding and distinguishes empty query markers and skipped segments',()=>{
 const r=parseWebURL('https://example.com/?a%26b=x%3Dy%26z&=empty-name&a=one=two&&flag&');
 assert.deepEqual(r.query.pairs.map(p=>[p.name,p.value]),[['a&b','x=y&z'],['','empty-name'],['a','one=two'],['flag','']]);
 assert.equal(r.query.emptySegments,2);assert.equal(r.query.pairs[2].encodedValue,'one=two');
 assert.equal(parseWebURL('https://example.com/').query.serializedQuery,null);
 assert.equal(parseWebURL('https://example.com/?#').query.serializedQuery,'');
 assert.equal(parseWebURL('https://example.com/?').query.pairs.length,0);
 assert.equal(parseWebURL('https://example.com/?&&').query.emptySegments,3);
});

test('decoded duplicate names use exact string keys without object-prototype effects',()=>{
 const r=parseWebURL('https://example.com/?__proto__=x&__proto__=y&constructor=z&a+b=1&a%20b=2&A=3&a=4');
 assert.deepEqual(r.query.duplicateNames,[{name:'__proto__',count:2},{name:'a b',count:2}]);
 assert.equal({}.x,undefined);
 const other=parseWebURL(r.input,{plusAsSpace:false});assert.equal(other.query.duplicateNames.length,1);
});

test('policy rejects unsupported structure, silent input cleaning, invalid Unicode and excessive sizes',()=>{
 for(const input of ['',null,42,'https:example.com','ftp://example.com/','data:text/plain,hi','javascript:alert(1)',
 'https://','https://bad host/','https://bad%20host/','https://bad%25host/','https://example.com:65536/',' https://example.com/','https://example.com/ ',
 'https://exa\nmple.com/','https://example.com/\tpath','https://example.com/\u007f','https://example.com/\\x','https://example.com/\ud800']){
  assert.throws(()=>parseWebURL(input),undefined,String(input));
 }
 for(const base of ['file:///tmp/base','https://bad host/',' https://example.com/','https://example.com/\n'])assert.throws(()=>parseWebURL('/a',{base}));
 assert.throws(()=>parseWebURL('//bad host/',{base:'https://example.com/'}));
 assert.throws(()=>parseWebURL(SAMPLE,{plusAsSpace:'true'}),/plus/);
 const prefix='https://example.com/?value=';
 const max=prefix+'a'.repeat(250000-prefix.length);assert.equal(parseWebURL(max).input,max);
 assert.throws(()=>parseWebURL(max+'a'),/250,000/);
});

test('500-pair boundary retains every value; output limits reject excess rather than return a partial inspection',()=>{
 const url='https://example.com/?'+Array.from({length:URL_QUERY_LIMIT},(_,i)=>'tag='+i).join('&');
 const r=parseWebURL(url);assert.equal(r.query.pairs.length,500);assert.equal(r.query.pairs.at(-1).value,'499');
 assert.equal(JSON.parse(serializeURLResult(r)).length,500);assert.throws(()=>parseWebURL(url+'&tag=500'),/500/);
 const long='x'.repeat(3000)+'😀';assert.equal(JSON.parse(serializeURLResult(parseWebURL('https://example.com/?v='+long)))[0].value,long);
 // A fully valid Unicode input can expand substantially in URL serialization and all export fields.
 assert.throws(()=>parseWebURL('https://example.com/?'+'é'.repeat(120000)+'=x'),/3,000,000/);
});
