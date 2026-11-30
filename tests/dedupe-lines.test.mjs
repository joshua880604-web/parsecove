import test from 'node:test';
import assert from 'node:assert/strict';
import {removeDuplicateLines as dedupe,LINE_TEXT_LIMIT,LINE_COUNT_LIMIT} from '../dist/assets/dedupe-lines-core.js';

test('first and last occurrences retain their own source order and exact text',()=>{
 const source='pear\napple\npear\nbanana\napple\n';
 const first=dedupe(source),last=dedupe(source,{keep:'last'});
 assert.equal(first.output,'pear\napple\nbanana\n');assert.deepEqual(first.keptLines,[1,2,4]);
 assert.equal(last.output,'pear\nbanana\napple\n');assert.deepEqual(last.keptLines,[3,4,5]);
 assert.deepEqual(first.removed.map(r=>[r.sourceLine,r.keptLine]),[[3,1],[5,2]]);
 assert.deepEqual(last.removed.map(r=>[r.sourceLine,r.keptLine]),[[1,3],[2,5]]);
 assert.equal(first.stats.inputLines,5);assert.equal(first.stats.duplicateLines,2);assert.equal(first.stats.duplicateGroups,2);
});

test('comparison options affect equality only, not spelling, whitespace or internal spaces',()=>{
 const source='Alpha\n alpha \nBETA\nbeta\nAlpha\n';
 assert.equal(dedupe(source).output,'Alpha\n alpha \nBETA\nbeta\n');
 const options={ignoreCase:true,trimComparison:true};
 assert.equal(dedupe(source,options).output,'Alpha\nBETA\n');
 assert.equal(dedupe(source,{...options,keep:'last'}).output,'beta\nAlpha\n');
 assert.equal(dedupe(' Alpha \nalpha',{...options}).output,' Alpha ');
 assert.equal(dedupe('a b\na  b\na\tb\n001\n1\n1.0',options).stats.outputLines,6);
 assert.equal(dedupe('\tkey\u00a0\nkey',{trimComparison:true}).output,'\tkey\u00a0');
});

test('blank removal is explicit and separately counted; final separators are not extra items',()=>{
 assert.equal(dedupe('').stats.inputLines,0);assert.equal(dedupe('').output,'');
 assert.equal(dedupe('a\n').stats.inputLines,1);assert.equal(dedupe('\n').stats.inputLines,1);
 assert.equal(dedupe('\n\n').stats.duplicateLines,1);assert.equal(dedupe('\n\n').output,'\n');
 const raw='a\n\n \n\ta\t\n\n \na\n';
 const exact=dedupe(raw);assert.equal(exact.stats.blankLinesRemoved,0);assert.equal(exact.stats.outputLines,4);
 const filtered=dedupe(raw,{removeBlank:true});
 assert.equal(filtered.output,'a\n\ta\t\n');assert.equal(filtered.stats.blankLinesRemoved,4);assert.equal(filtered.stats.duplicateLines,1);
 assert.deepEqual(filtered.removed.filter(r=>r.reason==='blank').map(r=>r.sourceLine),[2,3,5,6]);
 assert.equal(dedupe('\n',{finalNewline:'never'}).output,'');
 assert.equal(dedupe('\n',{finalNewline:'never'}).stats.outputLines,1);
 assert.equal(dedupe('a\n\n',{finalNewline:'never'}).output,'a\n');
 assert.equal(dedupe('\n \t\n',{removeBlank:true,finalNewline:'always'}).output,'');
});

test('LF, CRLF and CR delimit input; output framing is explicit and does not sort',()=>{
 const mixed='a\r\nb\ra\nb\r';
 const r=dedupe(mixed,{lineEnding:'crlf'});assert.equal(r.output,'a\r\nb\r\n');
 assert.deepEqual(r.stats.sourceLineEndings,{lf:1,crlf:1,cr:2});assert.equal(r.stats.inputLines,4);
 assert.equal(dedupe('b\na',{finalNewline:'always',lineEnding:'crlf'}).output,'b\r\na\r\n');
 assert.equal(dedupe('b\na\n',{finalNewline:'never'}).output,'b\na');
 assert.equal(dedupe('b\na').output,'b\na');
 assert.equal(dedupe('a\r\n\r\n',{removeBlank:true,lineEnding:'crlf'}).output,'a\r\n');
});

test('Unicode lowercasing is locale-independent, without normalization or full case folding',()=>{
 assert.equal(dedupe('Straße\nSTRASSE\né\ne\u0301\nI\ni\nİ\n😀\n😀',{ignoreCase:true}).output,'Straße\nSTRASSE\né\ne\u0301\nI\nİ\n😀');
 assert.equal(dedupe('\ufeffalpha\nalpha').stats.outputLines,2);
 assert.equal(dedupe('\ufeffalpha\nalpha',{trimComparison:true}).output,'\ufeffalpha');
 const nul='a\u0000b';assert.equal(dedupe(nul+'\n'+nul).output,nul);
});

test('text equality does not equate JSON source, URL encodings or object-prototype names',()=>{
 const source='{"a":1,"b":2}\n{"a":1,"b":2}\n{"b":2,"a":1}\n{"a":1.0,"b":2}\nhttps://example.com/?a=b+c\nhttps://example.com/?a=b%20c\n__proto__\n__proto__\nconstructor\nconstructor';
 const r=dedupe(source);assert.equal(r.stats.outputLines,7);assert.equal(r.stats.duplicateLines,3);
 assert.equal(r.output.split('\n').filter(x=>x==='__proto__').length,1);assert.equal({}.polluted,undefined);
});

test('limits and malformed input fail before a partial result can escape',()=>{
 assert.equal(dedupe('x'.repeat(LINE_TEXT_LIMIT)).output.length,LINE_TEXT_LIMIT);
 assert.throws(()=>dedupe('x'.repeat(LINE_TEXT_LIMIT+1)),/1,000,000/);
 const many=Array.from({length:LINE_COUNT_LIMIT},(_,i)=>String(i)).join('\n');
 const result=dedupe(many);assert.equal(result.stats.outputLines,100000);assert.equal(result.output,many);
 assert.throws(()=>dedupe(many+'\nextra'),/100,000/);
 for(const input of [null,1,'\ud800','x\udfff'])assert.throws(()=>dedupe(input));
 for(const options of [{keep:'any'},{ignoreCase:1},{trimComparison:'false'},{removeBlank:null},{lineEnding:'cr'},{finalNewline:'auto'}])assert.throws(()=>dedupe('x',options));
});

test('every removal is accounted for and last-retention provenance points to surviving source lines',()=>{
 const source=' z \nz\nZ\n\n \na\na\nlast';
 const result=dedupe(source,{keep:'last',ignoreCase:true,trimComparison:true,removeBlank:true});
 assert.equal(result.output,'Z\na\nlast');assert.deepEqual(result.keptLines,[3,7,8]);
 assert.equal(result.stats.inputLines,result.stats.outputLines+result.stats.duplicateLines+result.stats.blankLinesRemoved);
 for(const row of result.removed)if(row.reason==='duplicate')assert.ok(result.keptLines.includes(row.keptLine));
});
