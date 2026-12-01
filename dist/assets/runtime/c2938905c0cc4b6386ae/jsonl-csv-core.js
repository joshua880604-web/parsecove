import {renderJson,pointerSegment} from './json-document.js';
import {unparse} from './vendor/papaparse.js';
import {outputText} from './data-common.js';

export const JSONL_CSV_LIMITS=Object.freeze({columns:200,cells:200000});
export function createJsonlCsvExport(result,{columns='top',delimiter=',',newline='\r\n',protect=true}={}){
 if(!result?.complete||result.errors)throw Error('Correct every invalid record before exporting CSV. No records are silently skipped.');
 if(!['top','flatten'].includes(columns)||![',','\t',';','|'].includes(delimiter)||!['\r\n','\n'].includes(newline)||typeof protect!=='boolean')throw Error('Choose supported CSV column, delimiter, newline and protection options.');
 const fields=[],seen=new Set(),rows=[];let nullCells=0,protectedCells=0,missingCells=0;
 function column(name){if(!seen.has(name)){if(fields.length>=JSONL_CSV_LIMITS.columns)throw Error('CSV export exceeds 200 columns. Use JSONL/JSON or a narrower dataset.');seen.add(name);fields.push(name);}}
 for(const record of result.records){
  if(record.document.root.type!=='object')throw Error(`CSV requires object records. Record ${record.number}, source line ${record.line}, is ${record.type}. Use JSONL/JSON for mixed value types.`);
  const row=new Map(),doc=record.document;
  function visit(node,path){
   if(columns==='flatten'&&node.type==='object'&&node.children?.length){for(const property of node.children)visit(property.children[1],path+'/'+pointerSegment(property.children[0].value));return;}
   column(path);let value;
   if(node.type==='null'){value='';nullCells++;}
   else if(node.type==='string')value=node.value;
   else value=renderJson({source:doc.source,root:node},0);
   row.set(path,{value,text:node.type==='string'});
  }
  for(const property of doc.root.children||[]){const key=property.children[0].value;visit(property.children[1],columns==='flatten'?'/'+pointerSegment(key):key);}
  rows.push(row);
 }
 if(!rows.length)return {output:'',rows:0,columns:[],note:'Empty dataset: no CSV header or rows were generated.'};
 if(!fields.length)throw Error('These records have no fields. A zero-column CSV cannot preserve their record count; use JSONL/JSON.');
 if(rows.length*fields.length>JSONL_CSV_LIMITS.cells)throw Error('CSV export exceeds 200,000 table cells (rows × columns). Use a smaller or narrower dataset.');
 function protectText(value){if(protect&&(/^[\u0000-\u0020]*[=+\-@]/.test(value)||/^[\t\r\n]/.test(value))){protectedCells++;return "'"+value;}return value;}
 const headers=fields.map(protectText);
 if(new Set(headers).size!==headers.length)throw Error('Spreadsheet protection would create duplicate CSV headers. Rename the conflicting source keys or disable protection deliberately.');
 const data=rows.map(row=>fields.map(field=>{const cell=row.get(field);if(!cell){missingCells++;return '';}return cell.text?protectText(cell.value):cell.value;}));
 const output=outputText(unparse({fields:headers,data},{delimiter,newline,header:true,quotes:true,skipEmptyLines:false})+newline);
 return {output,rows:rows.length,columns:fields,protectedCells,nullCells,missingCells,note:`${rows.length} object records · ${fields.length} columns. All cells are quoted. ${nullCells} null and ${missingCells} missing cells become empty strings. ${protectedCells} spreadsheet-sensitive text/header cells prefixed with an apostrophe.${columns==='flatten'?' Object leaves use escaped JSON Pointer column paths; arrays and empty objects stay JSON cells.':' Nested objects/arrays stay compact JSON cells.'} CSV has no JSON types: import identifier columns as text to retain their spelling.`};
}
