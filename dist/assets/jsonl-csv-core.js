import {renderJson,pointerSegment} from './json-document.js';
import {unparse} from './vendor/papaparse.js';
import {outputText} from './data-common.js';

export const JSONL_CSV_LIMITS=Object.freeze({columns:200,cells:200000});
export function createJsonlCsvEncoder({columns='top',delimiter=',',newline='\r\n',protect=true}={}){
 if(!['top','flatten'].includes(columns)||![',','\t',';','|'].includes(delimiter)||!['\r\n','\n'].includes(newline)||typeof protect!=='boolean')throw Error('Choose supported CSV column, delimiter, newline and protection options.');
 const fields=[],seen=new Set();let total=0,encoded=0,started=false,nullCells=0,protectedCells=0,missingCells=0;
 function cells(record){
  if(record.error||!record.document)throw Error('Correct every invalid record before exporting CSV. No records are silently skipped.');
  if(record.document.root.type!=='object')throw Error(`CSV requires object records. Record ${record.number}, source line ${record.line}, is ${record.type}. Use JSONL/JSON for mixed value types.`);
  const row=new Map(),doc=record.document;
  function visit(node,path){
   if(columns==='flatten'&&node.type==='object'&&node.children?.length){for(const property of node.children)visit(property.children[1],path+'/'+pointerSegment(property.children[0].value));return;}
   row.set(path,{value:node.type==='null'?'':node.type==='string'?node.value:renderJson({source:doc.source,root:node},0),text:node.type==='string',null:node.type==='null'});
  }
  for(const property of doc.root.children||[]){const key=property.children[0].value;visit(property.children[1],columns==='flatten'?'/'+pointerSegment(key):key);}
  return row;
 }
 function protectText(value){if(protect&&(/^[\u0000-\u0020]*[=+\-@]/.test(value)||/^[\t\r\n]/.test(value))){protectedCells++;return "'"+value;}return value;}
 const quoted=values=>unparse([values],{delimiter,newline,header:false,quotes:true,skipEmptyLines:false})+newline;
 return {
  collect(record){if(started)throw Error('CSV column discovery is already complete.');for(const name of cells(record).keys())if(!seen.has(name)){if(fields.length>=JSONL_CSV_LIMITS.columns)throw Error('CSV export exceeds 200 columns. Use JSONL/JSON or a narrower dataset.');seen.add(name);fields.push(name);}},
  start(rows){
   if(started||!Number.isInteger(rows)||rows<0)throw Error('Invalid CSV row count.');
   if(rows&&!fields.length)throw Error('These records have no fields. A zero-column CSV cannot preserve their record count; use JSONL/JSON.');
   if(rows*fields.length>JSONL_CSV_LIMITS.cells)throw Error('CSV export exceeds 200,000 table cells (rows × columns). Use a smaller or narrower dataset.');
   const headers=fields.map(protectText);if(new Set(headers).size!==headers.length)throw Error('Spreadsheet protection would create duplicate CSV headers. Rename the conflicting source keys or disable protection deliberately.');
   total=rows;started=true;return rows?quoted(headers):'';
  },
  row(record){
   if(!started||encoded>=total)throw Error('CSV export record count changed. Inspect the file again.');
   const row=cells(record);for(const key of row.keys())if(!seen.has(key))throw Error('CSV source fields changed after column discovery. Inspect the file again.');
   encoded++;return quoted(fields.map(field=>{const cell=row.get(field);if(!cell){missingCells++;return '';}if(cell.null)nullCells++;return cell.text?protectText(cell.value):cell.value;}));
  },
  finish(){
   if(!started||encoded!==total)throw Error('CSV export is incomplete. No partial result is available.');
   return {rows:total,columns:fields.slice(),protectedCells,nullCells,missingCells,note:total?`${total} object records · ${fields.length} columns. All cells are quoted. ${nullCells} null and ${missingCells} missing cells become empty strings. ${protectedCells} spreadsheet-sensitive text/header cells prefixed with an apostrophe.${columns==='flatten'?' Object leaves use escaped JSON Pointer column paths; arrays and empty objects stay JSON cells.':' Nested objects/arrays stay compact JSON cells.'} CSV has no JSON types: import identifier columns as text to retain their spelling.`:'Empty dataset: no CSV header or rows were generated.'};
  }
 };
}
export function createJsonlCsvExport(result,options={}){
 if(!result?.complete||result.errors)throw Error('Correct every invalid record before exporting CSV. No records are silently skipped.');
 const encoder=createJsonlCsvEncoder(options);for(const record of result.records)encoder.collect(record);
 const chunks=[encoder.start(result.records.length)];for(const record of result.records)chunks.push(encoder.row(record));
 return {output:outputText(chunks.join('')),...encoder.finish()};
}
