import {resolvePointer} from './json-pointer.js';
import {validateExpansion,EXPANSION_HEADERS} from './json-csv-expand-config.js';
import {sourceCsvCell,isSpreadsheetText,JSONL_CSV_LIMITS} from './jsonl-csv-core.js';
import {LIMITS,outputText} from './data-common.js';
import {unparse} from './vendor/papaparse.js';

export function expandJsonRecords(records,config,{delimiter=',',newline='\r\n',headers=true,protect=true}={}){
 const options=validateExpansion(config),plan=[],found=new Set();
 const stats={sourceRecords:records.length,actualItems:0,outputRows:0,emptyArrays:0,missingArrays:0,nullArrays:0,keptBlankRows:0,skippedParents:0,blankItemCells:0};
 for(const parent of records){
  if(parent.type!=='object')throw Error('Array expansion requires an array of object parent records.');
  const array=resolvePointer(parent.document.root,options.tokens);
  let policy=null;
  if(!array){stats.missingArrays++;policy=options.absent;}
  else if(array.type==='null'){stats.nullArrays++;policy=options.absent;}
  else if(array.type!=='array')throw Error('Source record '+parent.number+': the selected array path is '+array.type+', not an array. Non-array values cannot be expanded.');
  else if(!array.children?.length){stats.emptyArrays++;policy=options.empty;}
  if(policy==='error')throw Error('Source record '+parent.number+': '+(!array?'missing':array.type==='null'?'null':'empty')+' array at the selected pointer. Choose a keep/skip policy deliberately.');
  if(policy==='skip'){stats.skippedParents++;continue;}
  const blank=policy==='keep',items=blank?[]:array.children;
  const count=blank?1:items.length;stats.actualItems+=items.length;stats.outputRows+=count;
  if(stats.outputRows>LIMITS.rows)throw Error('Array expansion exceeds 10,000 output rows. Use fewer parent records or a smaller array.');
  if(stats.outputRows*(options.columns.length+2)>JSONL_CSV_LIMITS.cells)throw Error('Array expansion exceeds 200,000 output table cells (rows × columns). Choose fewer columns or records.');
  if(blank)stats.keptBlankRows++;
  for(const [index,column] of options.columns.entries()){
   if(column.scope==='parent'){if(resolvePointer(parent.document.root,column.tokens))found.add(index);}
   else for(const item of items)if(resolvePointer(item,column.tokens)){found.add(index);break;}
  }
  plan.push({parent,items,blank});
 }
 for(const [index,column] of options.columns.entries())if(stats.outputRows&&!found.has(index)&&(column.scope==='parent'||stats.actualItems)){
  throw Error('A selected '+column.scope+' pointer was not found in any emitted record/item. Check the paths; use "" for a whole primitive item.');
 }
 const unverifiedItemPaths=stats.actualItems?[]:options.columns.filter(column=>column.scope==='item').map(column=>column.path);
 let protectedCells=0,nullCells=0,missingCells=0;
 const protectText=value=>{if(protect&&isSpreadsheetText(value)){protectedCells++;return "'"+value;}return value;};
 const rawHeaders=[...EXPANSION_HEADERS,...options.columns.map(column=>column.header)],names=headers&&stats.outputRows?rawHeaders.map(protectText):rawHeaders;
 if(headers&&stats.outputRows&&new Set(names).size!==names.length)throw Error('Spreadsheet protection would create duplicate CSV headers. Rename the conflicting expansion headers or disable protection deliberately.');
 const chunks=[];let length=0;
 function append(values){
  const chunk=unparse([values],{delimiter,newline,quotes:true,header:false,skipEmptyLines:false,escapeFormulae:false})+newline;
  length+=chunk.length;if(length>LIMITS.output+newline.length)throw Error('Result exceeds 3,000,000 characters. No partial CSV is available. Use fewer rows or shorter values.');
  chunks.push(chunk);
 }
 if(stats.outputRows&&headers)append(names);
 for(const {parent,items,blank} of plan){
  const parentCells=options.columns.map(column=>column.scope==='parent'?resolvePointer(parent.document.root,column.tokens):null);
  const write=(item,index)=>{
   const values=options.columns.map((column,columnIndex)=>{
    if(blank&&column.scope==='item'){stats.blankItemCells++;return '';}
    const node=column.scope==='parent'?parentCells[columnIndex]:resolvePointer(item,column.tokens);
    if(!node){missingCells++;return '';}
    const cell=sourceCsvCell(parent.document,node);if(cell.null)nullCells++;
    return cell.text?protectText(cell.value):cell.value;
   });
   append([String(parent.number),blank?'':String(index),...values]);
  };
  if(blank)write(null,null);else items.forEach(write);
 }
 const output=stats.outputRows?outputText(chunks.join('').slice(0,-newline.length)):'';
 const expansion={...stats,path:options.path,emptyPolicy:options.empty,absentPolicy:options.absent,unverifiedItemPaths};
 const note=stats.sourceRecords+' parent records → '+stats.outputRows+' CSV rows · '+stats.actualItems+' actual items · '+stats.keptBlankRows+' blank item rows kept · '+stats.skippedParents+' parents skipped. Arrays: '+stats.emptyArrays+' empty, '+stats.missingArrays+' missing, '+stats.nullArrays+' null. source_record is 1-based; item_index is 0-based and empty for a kept blank row. One array is expanded; other containers remain JSON cells. '+nullCells+' null and '+missingCells+' missing selected values become empty cells; '+stats.blankItemCells+' synthetic item cells are blank. '+protectedCells+' spreadsheet-sensitive text/header cells prefixed with an apostrophe.'+(unverifiedItemPaths.length?' No actual items were available to verify '+unverifiedItemPaths.length+' item paths.':'')+' Numeric source tokens are retained. CSV loses JSON types; import identifiers as text.';
 return {output,rows:stats.outputRows,columns:rawHeaders,nullCells,missingCells,protectedCells,expansion,note};
}
