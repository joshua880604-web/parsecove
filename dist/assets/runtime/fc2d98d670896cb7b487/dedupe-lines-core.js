import {requireUnicode} from './conversion-core.js';

export const LINE_TEXT_LIMIT=1000000,LINE_COUNT_LIMIT=100000;
export function removeDuplicateLines(input,{keep='first',ignoreCase=false,trimComparison=false,removeBlank=false,lineEnding='lf',finalNewline='preserve'}={}){
 if(typeof input!=='string')throw Error('Enter text with one item per line.');
 if(input.length>LINE_TEXT_LIMIT)throw Error('Use no more than 1,000,000 UTF-16 code units of input.');
 requireUnicode(input);
 if(!['first','last'].includes(keep)||!['lf','crlf'].includes(lineEnding)||!['preserve','always','never'].includes(finalNewline))throw Error('Choose a valid retention and newline policy.');
 if([ignoreCase,trimComparison,removeBlank].some(v=>typeof v!=='boolean'))throw Error('Comparison and blank-line options must be true or false.');
 const sourceLineEndings={lf:0,crlf:0,cr:0};
 const lines=input===''?[]:input.split(/\r\n|\r|\n/);
 const sourceHadFinalNewline=/[\r\n]$/.test(input);
 if(sourceHadFinalNewline)lines.pop();
 if(lines.length>LINE_COUNT_LIMIT)throw Error('Use no more than 100,000 physical lines.');
 for(const match of input.matchAll(/\r\n|\r|\n/g))sourceLineEndings[match[0]==='\r\n'?'crlf':match[0]==='\r'?'cr':'lf']++;
 const groups=new Map(),records=[];
 for(let index=0;index<lines.length;index++){
  const text=lines[index],dropBlank=removeBlank&&text.trim()==='';
  let key=trimComparison?text.trim():text;if(ignoreCase)key=key.toLowerCase();
  records.push({text,key,dropBlank,sourceLine:index+1});
  if(dropBlank)continue;
  const existing=groups.get(key);
  if(existing){existing.count++;if(keep==='last')existing.sourceLine=index+1;}
  else groups.set(key,{count:1,sourceLine:index+1});
 }
 const kept=[],removed=[],keptLines=[];let duplicateLines=0,blankLinesRemoved=0;
 for(const record of records){
  if(record.dropBlank){blankLinesRemoved++;removed.push({sourceLine:record.sourceLine,keptLine:null,reason:'blank',text:record.text});}
  else if(groups.get(record.key).sourceLine!==record.sourceLine){duplicateLines++;removed.push({sourceLine:record.sourceLine,keptLine:groups.get(record.key).sourceLine,reason:'duplicate',text:record.text});}
  else{kept.push(record.text);keptLines.push(record.sourceLine);}
 }
 const eol=lineEnding==='lf'?'\n':'\r\n';
 const hasFinalNewline=kept.length>0&&(finalNewline==='always'||(finalNewline==='preserve'&&sourceHadFinalNewline));
 const output=kept.join(eol)+(hasFinalNewline?eol:'');
 return {output,keptLines,removed,options:{keep,ignoreCase,trimComparison,removeBlank,lineEnding,finalNewline},
  stats:{inputLines:lines.length,outputLines:kept.length,duplicateLines,blankLinesRemoved,duplicateGroups:[...groups.values()].filter(g=>g.count>1).length,sourceHadFinalNewline,sourceLineEndings,hasFinalNewline}};
}
