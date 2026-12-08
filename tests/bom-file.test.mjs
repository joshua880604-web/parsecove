import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {BOM_FILE_LIMITS,detectBom,inspectBomFile,bomCopyName} from '../dist/assets/bom-file-core.js';
const utf8=[239,187,191],bytes=hex=>Uint8Array.from(hex.split(/\s+/).filter(Boolean),part=>parseInt(part,16));
const fixtures=JSON.parse(readFileSync(new URL('../bom-guide-fixtures.json',import.meta.url),'utf8'));

test('signature recognition checks UTF-32 before UTF-16 and never guesses partial prefixes',()=>{
 for(const [hex,kind] of [['FF FE 00 00','utf32le'],['00 00 FE FF','utf32be'],['FF FE','utf16le'],['FE FF','utf16be'],['EF BB BF','utf8'],['EF','none'],['EF BB','none'],['00 00 FE','none'],['41 EF BB BF','none'],['','none']])assert.equal(detectBom(bytes(hex)).kind,kind);
});
test('published boundary cases retain the documented byte policy with safe UI download gating',async()=>{
 for(const fixture of fixtures.cases){
  const source=bytes(fixture.source_hex),file=new Blob([source]),before=Array.from(source),report=await inspectBomFile(file,{chunkSize:1});
  const valid=(()=>{try{new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(source);return true;}catch{return false;}})();
  assert.equal(report.removable,fixture.leading_utf8_signature&&valid,fixture.id);
  if(report.removable){assert.deepEqual(new Uint8Array(await file.slice(3).arrayBuffer()),bytes(fixture.expected_hex));assert.equal(report.copySize,file.size-3);}
  assert.deepEqual(Array.from(source),before);assert.deepEqual(new Uint8Array(await file.arrayBuffer()),source);
 }
});
test('strict UTF-8 validation handles every chunk split, CRLF, NUL, embedded and repeated U+FEFF',async()=>{
 const payload=new TextEncoder().encode('id,name\r\n001,中😀\r\n\0A\ufeffB\n'),source=Uint8Array.from([...utf8,...utf8,...payload]);
 for(const chunkSize of [1,2,3,4,7,16,512]){
  const progress=[],file=new Blob([source]),r=await inspectBomFile(file,{chunkSize,onProgress:p=>progress.push(p.readBytes)});
  assert.equal(r.utf8,'valid');assert.equal(r.repeatLeading,true);assert.equal(r.removable,true);assert.equal(r.copySize,source.length-3);assert.ok(r.outputPrefixHex.startsWith('EF BB BF'));
  assert.deepEqual(new Uint8Array(await file.slice(3).arrayBuffer()),source.slice(3));assert.equal(progress.at(-1),source.length);assert.ok(progress.every((n,i)=>i===0||n>progress[i-1]));
 }
 const empty=await inspectBomFile(new Blob());assert.equal(empty.utf8,'valid');assert.equal(empty.removable,false);
 const only=await inspectBomFile(new Blob([Uint8Array.from(utf8)]));assert.equal(only.removable,true);assert.equal(only.copySize,0);assert.equal(only.outputPrefixHex,'');
});
test('malformed UTF-8 is never repaired or offered as a validated removal copy',async()=>{
 for(const hex of ['C0 AF','C3 28','C2','80','ED A0 80','F4 90 80 80','F0 9F 92'])for(const chunkSize of [1,2,7]){
  const r=await inspectBomFile(new Blob([Uint8Array.from(utf8),bytes(hex)]),{chunkSize});assert.equal(r.utf8,'invalid',hex);assert.equal(r.removable,false);assert.equal(r.copySize,null);
 }
 for(const hex of ['FF FE 41 00','FE FF 00 41','FF FE 00 00 41 00 00 00','00 00 FE FF 00 00 00 41']){
  const r=await inspectBomFile(new Blob([bytes(hex)]));assert.equal(r.utf8,'not-checked');assert.equal(r.removable,false);
 }
});
test('large chunk boundaries match a whole-file fatal decoder and retain bounded previews',async()=>{
 const source=Uint8Array.from([...utf8,...new Uint8Array(BOM_FILE_LIMITS.chunk-4).fill(65),...new TextEncoder().encode('😀中\r\n')]);
 const r=await inspectBomFile(new Blob([source]));assert.equal(r.utf8,'valid');assert.equal(r.readBytes,source.length);assert.equal(r.prefixHex.split(' ').length,16);assert.equal(r.outputPrefixHex.split(' ').length,16);
 let seed=7;
 for(let trial=0;trial<100;trial++){
  const data=Uint8Array.from({length:trial%64},()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed>>>24;});
  let valid;try{new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(data);valid=true;}catch{valid=false;}
  const result=await inspectBomFile(new Blob([data]),{chunkSize:3});assert.equal(result.utf8,valid?'valid':'invalid');
 }
});
test('limits and read failures do not publish a successful file result',async()=>{
 await assert.rejects(inspectBomFile({size:BOM_FILE_LIMITS.file+1,slice(){throw Error('must not read');}}),/256 MiB/);
 await assert.rejects(inspectBomFile(new Blob(),{chunkSize:0}),/chunk size/);
 await assert.rejects(inspectBomFile({size:2,slice(){return {arrayBuffer:async()=>{throw Error('read denied');}}}}),/read denied/);
 await assert.rejects(inspectBomFile({size:2,slice(){return new Blob();}}),/complete file chunk/);
});
test('copy names describe exactly one removed prefix and keep ordinary file extensions',()=>{
 assert.equal(bomCopyName('records.csv'),'records.minus-one-utf8-bom.csv');assert.equal(bomCopyName('report.v2.jsonl'),'report.v2.minus-one-utf8-bom.jsonl');assert.equal(bomCopyName('.env'),'.env.minus-one-utf8-bom');assert.equal(bomCopyName('a/b\\c\n.txt'),'a_b_c_.minus-one-utf8-bom.txt');
});
