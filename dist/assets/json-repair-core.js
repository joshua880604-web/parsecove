// Conservative lexical edits only. Unknown values are never reconstructed.
import {createScanner,SyntaxKind} from './vendor/jsonc-parser.js';
import {jsonDocument} from './json-document.js';
import {requireUnicode} from './conversion-core.js';

export const REPAIR_LIMITS=Object.freeze({input:1000000,edits:1000,tokens:200000,preview:20000,visible:100});
const whitespace=char=>char===' '||char==='\t'||char==='\r'||char==='\n';
const endings=new Set([SyntaxKind.StringLiteral,SyntaxKind.NumericLiteral,SyntaxKind.NullKeyword,SyntaxKind.TrueKeyword,SyntaxKind.FalseKeyword,SyntaxKind.CloseBraceToken,SyntaxKind.CloseBracketToken]);

export function previewJsonRepair(raw,{fence=true,comments=true,trailingCommas=true,bom=true}={}){
 if(typeof raw!=='string'||raw.length>REPAIR_LIMITS.input)throw Error('Repair input is limited to 1,000,000 UTF-16 code units.');
 if([fence,comments,trailingCommas,bom].some(value=>typeof value!=='boolean'))throw Error('Choose explicit boolean repair rules.');
 requireUnicode(raw);
 const edits=[];
 function edit(start,end,replacement,rule,reason){
  if(edits.length===REPAIR_LIMITS.edits)throw Error('Repair exceeds 1,000 edits. No partial candidate is available.');
  edits.push({start,end,replacement,rule,reason});
 }
 let start=0,end=raw.length;
 if(bom&&raw.charCodeAt(0)===0xfeff){edit(0,1,'','bom','Remove exactly one leading UTF-8 BOM character.');start=1;}
 if(fence){
  let first=start,last=end;while(first<last&&whitespace(raw[first]))first++;while(last>first&&whitespace(raw[last-1]))last--;
  const wrapped=raw.slice(first,last),opening=/^```(?:json)?[ \t]*(?:\r\n|\r|\n)/i.exec(wrapped),closing=/(?:\r\n|\r|\n)[ \t]*```$/.exec(wrapped);
  if(opening&&closing&&closing.index>=opening[0].length){
   const bodyStart=first+opening[0].length,bodyEnd=first+closing.index;
   edit(start,bodyStart,'','fence','Remove the opening of one whole JSON/untagged Markdown fence.');
   edit(bodyEnd,end,'','fence','Remove the matching closing fence and outside whitespace.');start=bodyStart;end=bodyEnd;
  }
 }
 const body=raw.slice(start,end),scanner=createScanner(body,false);let previous=null,pending=null,tokens=0,unsafeComment=false;
 for(let kind=scanner.scan();kind!==SyntaxKind.EOF;kind=scanner.scan()){
  if(++tokens>REPAIR_LIMITS.tokens)throw Error('Repair exceeds its 200,000-token scan budget. Use a smaller input.');
  const offset=start+scanner.getTokenOffset(),length=scanner.getTokenLength();
  if(kind===SyntaxKind.LineCommentTrivia||kind===SyntaxKind.BlockCommentTrivia){
   if(comments){
    if(scanner.getTokenError()!==0)unsafeComment=true;
    else edit(offset,offset+length,' '+raw.slice(offset,offset+length).replace(/[^\r\n]/g,''),'comment','Replace a comment outside strings with whitespace; preserve line endings and token separation.');
   }
   continue;
  }
  if(kind===SyntaxKind.Trivia||kind===SyntaxKind.LineBreakTrivia)continue;
  if(trailingCommas&&pending?.allowed&&[SyntaxKind.CloseBraceToken,SyntaxKind.CloseBracketToken].includes(kind))edit(pending.start,pending.end,'','trailing-comma','Remove a comma after a complete value immediately before a closing bracket/brace.');
  pending=kind===SyntaxKind.CommaToken?{start:offset,end:offset+length,allowed:endings.has(previous)}:null;previous=kind;
 }
 edits.sort((a,b)=>a.start-b.start);
 const parts=[];let cursor=0;
 for(const change of edits){if(change.start<cursor)throw Error('Repair edits overlap. No candidate is available.');parts.push(raw.slice(cursor,change.start),change.replacement);cursor=change.end;}
 parts.push(raw.slice(cursor));const candidate=parts.join('');
 const lineStarts=[0];for(let i=0;i<raw.length;i++){if(raw[i]==='\r'){if(raw[i+1]==='\n')i++;lineStarts.push(i+1);}else if(raw[i]==='\n')lineStarts.push(i+1);}
 for(const change of edits){
  let low=0,high=lineStarts.length;while(low<high){const mid=(low+high)>>1;if(lineStarts[mid]<=change.start)low=mid+1;else high=mid;}
  change.line=low;change.column=change.start-lineStarts[low-1]+1;change.originalPreview=raw.slice(change.start,Math.min(change.end,change.start+160)).replace(/[\uD800-\uDBFF]$/,'');change.previewClipped=change.end-change.start>change.originalPreview.length;
 }
 let error=null;
 try{
  if(unsafeComment)throw Error('An unterminated comment is not safely removable. Obtain the complete source.');
  if(candidate.charCodeAt(0)===0xfeff)throw Error('The candidate still starts with a BOM. Choose the explicit one-prefix rule or review the original bytes.');
  jsonDocument(candidate);
 }catch(problem){error=problem.message;}
 return {candidate,edits,valid:error===null,changed:edits.length>0,error,rules:{fence,comments,trailingCommas,bom},policy:'Finite lexical syntax edits, not recovery of missing data. Original text is unchanged. Only a candidate that passes strict validation may be adopted, copied or downloaded.'};
}
