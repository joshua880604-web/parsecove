import {jsonDocument,renderJson} from './json-document.js';
import {LIMITS,outputText} from './data-common.js';
import {createJsonlCsvEncoder,JSONL_CSV_LIMITS} from './jsonl-csv-core.js';
import {unparse} from './vendor/papaparse.js';
import {expandJsonRecords} from './json-csv-expand.js';

function records(document){
 const root=document.root;if(root.type!=='array')throw Error('JSON to CSV requires an array of objects or an array of arrays.');
 const nodes=root.children||[];if(nodes.length>LIMITS.rows)throw Error('JSON exceeds 10,000 records.');
 let cursor=0,line=1;
 return nodes.map((node,index)=>{while(cursor<node.offset){if(document.source[cursor]==='\r'){if(document.source[cursor+1]==='\n')cursor++;line++;}else if(document.source[cursor]==='\n')line++;cursor++;}return {number:index+1,line,type:node.type,error:null,document:{source:document.source,root:node}};});
}
export function inspectJsonCsv(raw,{objectMode='top'}={}){
 if(!['top','flatten'].includes(objectMode))throw Error('Discover top-level or flattened object columns.');
 const rows=records(jsonDocument(raw));
 if(rows.some(row=>row.type!=='object'))throw Error('Object column discovery requires an array of object records.');
 const encoder=createJsonlCsvEncoder({columns:objectMode,protect:false});for(const row of rows)encoder.collect(row);
 const columns=encoder.schema();if(rows.length&&!columns.length)throw Error('These object records have no fields to discover.');
 return {rows:rows.length,columns};
}
export function jsonArrayToCsv(raw,{delimiter=',',headers=true,nested=false,protect=true,newline='\r\n',objectMode='top',selection=null,expansion=null}={}){
 delimiter=delimiter==='auto'?',':delimiter;
 if(![',','\t',';','|'].includes(delimiter)||!['\r\n','\n'].includes(newline)||typeof headers!=='boolean'||typeof nested!=='boolean'||typeof protect!=='boolean'||!['top','flatten','selected','expand'].includes(objectMode))throw Error('Choose supported CSV layout, delimiter, newline and protection options.');
 if(objectMode==='selected'&&selection===null)throw Error('Enter selected JSON Pointers before exporting.');
 if(objectMode!=='selected'&&selection!==null)throw Error('Selected pointers require Selected JSON Pointers mode.');
 if(objectMode!=='expand'&&expansion!==null)throw Error('Array expansion rules require Expand one array mode.');
 const rows=records(jsonDocument(raw));
 if(objectMode==='expand')return expandJsonRecords(rows,expansion,{delimiter,newline,headers,protect});
 if(!rows.length){if(objectMode==='selected')createJsonlCsvEncoder({selection});return {output:'',columns:[],rows:0,note:'0 records. An empty array produces an empty CSV file.'};}
 const arrays=rows[0].type==='array';
 if(rows.some(row=>arrays?row.type!=='array':row.type!=='object'))throw Error('Use only object records or only array rows. Mixed row types and scalar records are unsupported.');
 if(!arrays){
  const encoder=createJsonlCsvEncoder({columns:objectMode==='flatten'?'flatten':'top',delimiter,newline,protect,includeHeaders:headers,allowNested:objectMode!=='top'||nested,selection:objectMode==='selected'?selection:null});
  for(const row of rows)encoder.collect(row);
  const chunks=[encoder.start(rows.length)];let length=chunks[0].length;
  for(const row of rows){const chunk=encoder.row(row);length+=chunk.length;if(length>LIMITS.output+newline.length)throw Error('Result exceeds 3,000,000 characters. Use a smaller document.');chunks.push(chunk);}
  const summary=encoder.finish(),output=outputText(chunks.join('').slice(0,-newline.length));
  return {...summary,output,note:summary.note+` ${headers?'Header included.':'Header omitted.'} Numeric source tokens are retained; string values are decoded. No final record terminator is appended.`};
 }
 if(objectMode!=='top')throw Error('Flattening and pointer selection require object records. Use top-level mode for array rows.');
 const width=rows[0].document.root.children?.length??0;if(!width)throw Error('CSV rows need at least one column.');
 if(width>JSONL_CSV_LIMITS.columns)throw Error('JSON exceeds 200 columns.');
 if(width*rows.length>JSONL_CSV_LIMITS.cells)throw Error('CSV export exceeds 200,000 table cells (rows × columns).');
 let protectedCells=0,nullCells=0;
 const table=rows.map(row=>{
  const nodes=row.document.root.children||[];if(nodes.length!==width)throw Error('JSON array rows must have the same number of columns.');
  return nodes.map(node=>{
   if(['array','object'].includes(node.type)&&!nested)throw Error('Nested objects or arrays need Serialize nested values as JSON enabled.');
   if(node.type==='null'){nullCells++;return '';}
   if(node.type!=='string')return renderJson({source:row.document.source,root:node},0);
   const value=node.value;if(protect&&(/^[\u0000-\u0020]*[=+\-@]/.test(value)||/^[\t\r\n]/.test(value))){protectedCells++;return "'"+value;}return value;
  });
 });
 const output=outputText(unparse(table,{delimiter,newline,quotes:true,header:false,skipEmptyLines:false,escapeFormulae:false}));
 return {output,rows:rows.length,columns:width,nullCells,missingCells:0,protectedCells,note:`${rows.length} records · ${width} columns. Array rows have no generated header. ${nullCells} null cells become empty strings. ${protectedCells} spreadsheet-sensitive string cells prefixed with an apostrophe. Numeric source tokens are retained; strings are decoded. CSV has no JSON types: import exact identifiers as text.`};
}
