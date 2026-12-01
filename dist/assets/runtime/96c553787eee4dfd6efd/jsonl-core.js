import {jsonDocument,renderJson} from './json-document.js';
import {LIMITS,outputText} from './data-common.js';

export const JSONL_LIMITS=Object.freeze({input:LIMITS.input,file:LIMITS.file,records:10000,nodes:50000,depth:80,output:LIMITS.output});
function stats(root){
 let nodes=0,depth=0;const stack=[[root,0]];
 while(stack.length){const [node,parentDepth]=stack.pop();nodes++;const level=parentDepth+(['object','array'].includes(node.type)?1:0);depth=Math.max(depth,level);for(const child of node.children||[])stack.push([child,level]);}
 return {nodes,depth};
}
function noInitialBom(raw){
 if(raw.charCodeAt(0)===0xfeff){const e=Error('A leading U+FEFF BOM is not accepted. Save UTF-8 without BOM or remove that leading character.');e.offset=0;throw e;}
}
function lineStarts(raw){const starts=[0];for(let i=0;i<raw.length;i++)if(raw[i]==='\n')starts.push(i+1);return starts;}
function sourceLine(starts,offset){let lo=0,hi=starts.length;while(lo+1<hi){const mid=(lo+hi)>>1;if(starts[mid]<=offset)lo=mid;else hi=mid;}return lo+1;}
function failure(error){return {column:Number.isInteger(error.offset)?error.offset+1:null,message:error.syntaxCode?`${error.syntaxCode}. Use complete JSON with double quotes, without comments or trailing commas.`:error.message.slice(0,300)};}

export function inspectJsonl(raw,{mode='jsonl'}={}){
 if(typeof raw!=='string')throw Error('Enter JSONL or a JSON array.');
 if(raw.length>JSONL_LIMITS.input)throw Error('Input exceeds 1,000,000 UTF-16 code units. Use a smaller file or selection.');
 if(!['jsonl','array'].includes(mode))throw Error('Choose JSONL or JSON array input explicitly.');
 const records=[];let totalNodes=0,maxDepth=0;
 function valid(number,line,offset,text,doc){
  const usage=stats(doc.root);totalNodes+=usage.nodes;maxDepth=Math.max(maxDepth,usage.depth);
  if(totalNodes>JSONL_LIMITS.nodes)throw Error('The complete input exceeds 50,000 syntax nodes (including fields and keys). Use fewer records.');
  records.push({number,line,offset,raw:text,document:doc,type:doc.root.type,error:null});
 }
 if(mode==='jsonl'){
  const lines=raw===''?[]:raw.split('\n');if(raw.endsWith('\n'))lines.pop();
  if(lines.length>JSONL_LIMITS.records)throw Error('Input exceeds 10,000 physical record lines. Blank lines count toward this limit.');
  let offset=0;
  for(let i=0;i<lines.length;i++){
   const text=lines[i];let doc;
   try{
    noInitialBom(text);
    if(/^[\t\r ]*$/.test(text))throw Error('Blank record. Every physical line must contain one JSON value.');
    doc=jsonDocument(text);
   }catch(error){records.push({number:i+1,line:i+1,offset,raw:text,document:null,type:null,error:failure(error)});offset+=text.length+1;continue;}
   valid(i+1,i+1,offset,text,doc);offset+=text.length+1;
  }
 }else{
  noInitialBom(raw);let doc;
  try{doc=jsonDocument(raw);}catch(e){if(Number.isInteger(e.offset)){const starts=lineStarts(raw),line=sourceLine(starts,e.offset);throw Error(`JSON array input at source line ${line}, column ${e.offset-starts[line-1]+1}: ${e.syntaxCode||e.message.slice(0,300)}`);}throw Error('JSON array input: '+e.message.slice(0,350));}
  if(doc.root.type!=='array')throw Error('JSON array mode requires one top-level array. Use JSONL mode for a line containing another JSON value.');
  const items=doc.root.children||[];
  if(items.length>JSONL_LIMITS.records)throw Error('Input array exceeds 10,000 records.');
  const starts=lineStarts(doc.source);
  items.forEach((node,i)=>valid(i+1,sourceLine(starts,node.offset),node.offset,doc.source.slice(node.offset,node.offset+node.length),{source:doc.source,root:node}));
 }
 const errors=records.reduce((sum,r)=>sum+Number(!!r.error),0);
 return {mode,records,total:records.length,errors,valid:records.length-errors,complete:true,totalNodes,maxDepth};
}

export function recordText(record,view='formatted'){
 if(!['formatted','source'].includes(view))throw Error('Choose formatted JSON or source text.');
 return view==='source'||record.error?record.raw:renderJson(record.document,2);
}
export function filterRecords(result,{query='',status='all'}={}){
 if(typeof query!=='string'||query.length>256)throw Error('Search is limited to 256 characters.');
 if(!['all','valid','errors'].includes(status))throw Error('Choose all, valid or error records.');
 const q=query.toLowerCase();
 return result.records.filter(record=>(status==='all'||(status==='errors'?!!record.error:!record.error))&&(!q||record.raw.toLowerCase().includes(q))).map(r=>r.number-1);
}
export function createJsonlExport(result,format='array'){
 if(!['jsonl','array'].includes(format))throw Error('Choose JSONL or a JSON array export.');
 if(!result?.complete||result.errors)throw Error('Correct every invalid record before exporting. No records are silently skipped.');
 if(format==='array'&&(result.maxDepth+1>JSONL_LIMITS.depth||result.totalNodes+1>JSONL_LIMITS.nodes))throw Error('Wrapping these records would exceed the array depth or syntax-node limit. Export JSONL or reduce the record size.');
 const compact=result.records.map(r=>renderJson(r.document,0));
 const text=outputText(format==='array'?'['+compact.join(',')+']\n':compact.length?compact.join('\n')+'\n':'');
 // An exported array must also fit the site's single-document parser contract.
 if(format==='array')jsonDocument(text);
 return text;
}
