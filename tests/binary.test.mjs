import test from 'node:test';
import assert from 'node:assert/strict';
import {textToBinary,binaryToText,binaryBytes,binaryString,BINARY_INPUT_LIMIT,BINARY_BYTE_LIMIT} from '../dist/assets/binary-core.js';

test('ASCII and multi-byte Unicode use UTF-8 bytes, not UTF-16 character values',()=>{
 const ascii=textToBinary('AB');assert.equal(ascii.binary,'01000001 01000010');
 const r=textToBinary('Hi 👋');assert.equal(r.text.length,5);assert.equal(r.bytes.length,7);
 assert.equal(r.binary,'01001000 01101001 00100000 11110000 10011111 10010001 10001011');
 assert.equal(textToBinary('中').binary,'11100100 10111000 10101101');
 assert.equal(binaryToText(r.binary).text,'Hi 👋');
 assert.equal(textToBinary('65').binary,'00110110 00110101');assert.equal(binaryToText('01000001').text,'A');
});

test('grouping changes only notation and every possible byte remains zero-padded and exact',()=>{
 const bytes=Uint8Array.from({length:256},(_,i)=>i);
 for(const grouping of ['space','lines','compact'])assert.deepEqual(binaryBytes(binaryString(bytes,grouping)),bytes);
 assert.equal(textToBinary('AB',{grouping:'lines'}).binary,'01000001\n01000010');
 assert.equal(textToBinary('AB',{grouping:'compact'}).binary,'0100000101000010');
 assert.equal(binaryString(Uint8Array.of(0,1,128,255)),'00000000 00000001 10000000 11111111');
 assert.throws(()=>binaryString(bytes,'__proto__'),/Choose/);assert.throws(()=>binaryString([65]),/byte array/);
 assert.throws(()=>textToBinary('AB',{grouping:'comma'}),/Choose/);
});

test('ASCII whitespace separates whole byte segments, including contiguous multi-byte runs',()=>{
 for(const input of ['0100000101000010','01000001 01000010',' \t01000001\r\n01000010\v\f','0100000101000010\n'])assert.equal(binaryToText(input).text,'AB');
 assert.equal(binaryToText('0100000101000010 01000011').text,'ABC');
 assert.equal(binaryToText('').text,'');assert.equal(binaryToText(' \r\n\t\v\f').text,'');
 for(const input of ['1','0100 0001','0100000','010000010','01000001 1'])assert.throws(()=>binaryBytes(input),/multiple of 8/);
 assert.throws(()=>binaryBytes('01000001 0100'),/character 10.*4 bits/);
 for(const input of ['0b01000001','01000001,01000010','01000001\u00a001000010','01000002','01000001\u200b','😀'])assert.throws(()=>binaryBytes(input),/Invalid character/);
 assert.throws(()=>binaryBytes('01000001\u00a0'),/U\+00A0 at character 9/);
});

test('strict UTF-8 failure retains original bytes without synthesizing replacement text',()=>{
 for(const raw of [[0xc3,0x28],[0xff],[0x80],[0xc0,0xaf],[0xe2,0x82],[0xed,0xa0,0x80],[0xf4,0x90,0x80,0x80]]){
  const bytes=Uint8Array.from(raw),r=binaryToText(binaryString(bytes));
  assert.equal(r.text,null);assert.match(r.utf8Error,/not valid UTF-8/);assert.deepEqual(r.bytes,bytes);
 }
 // An explicitly encoded U+FFFD is valid text; it is not a decoder substitution.
 assert.equal(binaryToText('11101111 10111111 10111101').text,'\uFFFD');
});

test('BOM, CR/LF, NUL and the full Unicode range round-trip without added framing',()=>{
 const sample='\uFEFFA\r\n\0\t'+String.fromCodePoint(0x7f,0x80,0x7ff,0x800,0xd7ff,0xe000,0xffff,0x10000,0x10ffff)+'é\ne\u0301';
 const r=textToBinary(sample),decoded=binaryToText(r.binary);
 assert.equal(decoded.text,sample);assert.deepEqual(new TextEncoder().encode(decoded.text),r.bytes);
 assert.deepEqual([...r.bytes.slice(0,7)],[0xef,0xbb,0xbf,65,13,10,0]);
 assert.equal(textToBinary('').binary,'');assert.equal(textToBinary('A').binary.endsWith('\n'),false);
 for(const input of ['\ud800','x\udfff'])assert.throws(()=>textToBinary(input),/Unicode/);
 for(const input of [null,42,{}]){assert.throws(()=>textToBinary(input));assert.throws(()=>binaryBytes(input));}
});

test('size boundaries are enforced before large binary output or partial decoded output is returned',()=>{
 const max='A'.repeat(BINARY_BYTE_LIMIT),encoded=textToBinary(max);
 assert.equal(encoded.binary.length,BINARY_BYTE_LIMIT*9-1);assert.equal(encoded.bytes.length,BINARY_BYTE_LIMIT);
 assert.equal(binaryToText(encoded.binary).text,max);
 assert.equal(textToBinary('é'.repeat(BINARY_BYTE_LIMIT/2)).bytes.length,BINARY_BYTE_LIMIT);
 assert.throws(()=>textToBinary(max+'A'),/200,000 bytes/);
 assert.throws(()=>textToBinary('x'.repeat(250001)),/250,000/);
 assert.throws(()=>binaryBytes('0'.repeat((BINARY_BYTE_LIMIT+1)*8)),/200,000 bytes/);
 assert.equal(binaryBytes(' '.repeat(BINARY_INPUT_LIMIT)).length,0);
 assert.throws(()=>binaryBytes(' '.repeat(BINARY_INPUT_LIMIT+1)),/2,000,000/);
 assert.throws(()=>binaryString(new Uint8Array(BINARY_BYTE_LIMIT+1)),/200,000 bytes/);
});
