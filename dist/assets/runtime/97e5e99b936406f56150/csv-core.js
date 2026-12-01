import {parse,unparse} from './vendor/papaparse.js';
import {LIMITS,inputText,outputText,parseJson,jsonOutput} from './data-common.js';
import {compileCsvMapping} from './csv-nesting.js';
import {compileColumnRules,validateColumnOutput,exactCsvNumber} from './csv-columns-core.js';
const DELIMITERS=[',','\t',';','|'];
function delimiterOption(value='auto'){if(value!=='auto'&&!DELIMITERS.includes(value))throw Error('Choose a supported delimiter.');return value;}
// Papa handles field decoding; this bounded preflight rejects bare quotes that its permissive mode accepts.
function quoteCheck(raw,delimiter){
 let state='start',record=1,fields=1;
 for(let i=0;i<raw.length;i++){
  const c=raw[i];
  if(state==='quoted'){if(c==='"'){if(raw[i+1]==='"')i++;else state='closed';}continue;}
  if(c===delimiter){if(++fields>LIMITS.columns)throw Error('CSV exceeds 200 columns.');state='start';continue;}
  if(c==='\r'||c==='\n'){if(c==='\r'&&raw[i+1]==='\n')i++;if(++record>LIMITS.rows+1)throw Error('CSV exceeds 10,000 data records.');state='start';fields=1;continue;}
  if(state==='closed')throw Error(`Unexpected character after a closing quote in CSV record ${record}.`);
  if(c==='"'){if(state!=='start')throw Error(`A quote inside an unquoted field in CSV record ${record} must be escaped in a quoted field.`);state='quoted';}
  else state='plain';
 }
 if(state==='quoted')throw Error(`Unclosed quoted field in CSV record ${record}.`);
}
function readCsv(raw,{delimiter='auto',headers=true,skipEmpty=false}={}){
 raw=inputText(raw);delimiterOption(delimiter);
 if(raw==='')return {rows:[],keys:undefined,width:0,chosen:delimiter==='auto'?',':delimiter,empty:'input',records:[]};
 raw=raw.replace(/(?:\r\n|\r|\n)$/,'');if(raw==='')raw='""';
 const result=parse(raw,{header:false,dynamicTyping:false,skipEmptyLines:false,delimiter:delimiter==='auto'?'':delimiter,delimitersToGuess:DELIMITERS});
 const chosen=result.meta.delimiter||',';quoteCheck(raw,chosen);
 const errors=result.errors.filter(e=>e.code!=='UndetectableDelimiter');
 if(errors.length)throw Error(`CSV record ${(errors[0].row??0)+1}: ${errors[0].message}.`);
 let records=result.data.map((row,index)=>({row,record:index+1}));
 if(skipEmpty)records=records.filter(({row})=>!row.every(cell=>cell===''));
 if(!records.length)return {rows:[],keys:undefined,width:0,chosen,empty:'skipped',records:[]};
 const width=records[0].row.length;if(width>LIMITS.columns)throw Error('CSV exceeds 200 columns.');
 for(const {row,record} of records)if(row.length!==width)throw Error(`CSV record ${record} has ${row.length} fields; expected ${width}. Check the delimiter and missing or extra values.`);
 let keys;
 if(headers){keys=records[0].row;const seen=new Set();for(const key of keys){if(!key.trim())throw Error('CSV header names must not be empty. Turn off First row contains headers to keep array rows.');if(seen.has(key))throw Error(`Duplicate CSV header: ${JSON.stringify(key)}. Rename it or turn off headers.`);seen.add(key);}records=records.slice(1);}
 if(records.length>LIMITS.rows)throw Error('CSV exceeds 10,000 data records.');
 return {rows:records.map(item=>item.row),records:records.map(item=>item.record),keys,width,chosen,inconclusive:result.errors.some(e=>e.code==='UndetectableDelimiter')};
}
export function inspectCsvColumns(raw,options={}){
 const parsed=readCsv(raw,options);if(!parsed.width)throw Error('Enter a CSV header or data record before configuring columns.');
 return {signature:{headers:parsed.keys??null,width:parsed.width},columns:Array.from({length:parsed.width},(_,index)=>({include:true,target:parsed.keys?.[index]??'',type:'default',empty:'default'})),samples:Array.from({length:parsed.width},(_,index)=>(parsed.rows[0]?.[index]??'').slice(0,120)),delimiter:parsed.chosen};
}
export function csvToJson(raw,{delimiter='auto',headers=true,infer=false,skipEmpty=false,indent=2,format='json',headerMode='flat',columnConfig=null,emptyPolicy='string'}={}){
 if(!['json','jsonl'].includes(format))throw Error('Choose a JSON array or JSON Lines output.');
 if(!['flat','slash','pointer'].includes(headerMode))throw Error('Choose flat headers, slash paths or JSON Pointer headers.');
 if(headerMode!=='flat'&&!headers)throw Error('Nested mapping requires First row contains headers.');
 if(!['string','null','error'].includes(emptyPolicy))throw Error('Choose empty strings, null or an error for empty cells.');
 const serialize=data=>{
  if(format==='json')return jsonOutput(data,indent);
  const lines=[];let length=0;
  for(const row of data){const line=JSON.stringify(row)+'\n';length+=line.length;if(length>LIMITS.output)throw Error('Result exceeds 3,000,000 characters. Use a smaller document.');lines.push(line);}
  return lines.join('');
 };
 const parsed=readCsv(raw,{delimiter,headers,skipEmpty}),{rows,records,keys,width,chosen}=parsed;
 if(parsed.empty){if(columnConfig)throw Error('CSV headers or column count changed. Reload columns for the current input.');return {data:[],output:serialize([]),format,delimiter:chosen,note:parsed.empty==='skipped'?'0 records after skipping empty rows.':`0 records. Empty input produces ${format==='jsonl'?'an empty JSONL file':'an empty array'}.`};}
 const rules=compileColumnRules(columnConfig,{keys,width},emptyPolicy),targets=keys?rules.columns.map(column=>column.target):null;
 const nestedMapping=headerMode==='flat'?null:compileCsvMapping(targets,headerMode);
 if(nestedMapping&&nestedMapping.weight*rows.length+(format==='json'?1:0)>LIMITS.nodes)throw Error('Nested mapping would exceed 50,000 values and fields across the output. Use fewer records or shorter paths.');
 let preserved=0;
 function inferred(value){
  if(!infer)return value;
  if(value==='true')return true;if(value==='false')return false;if(value==='null')return null;
  if(/^-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?$/.test(value)){
   try{return exactCsvNumber(value);}catch{preserved++;}
  }
  return value;
 }
 const data=rows.map((row,index)=>{
  const values=rules.columns.map(column=>rules.convert(row[column.index],column,inferred,records[index]));
  if(nestedMapping)return nestedMapping.build(values,value=>value);
  if(!headers)return values;
  const obj=Object.create(null);targets.forEach((key,i)=>{obj[key]=values[i];});return obj;
 });
 if(rules.custom)validateColumnOutput(data);
 const mapping=nestedMapping?.mapping.map((item,index)=>({...item,column:rules.columns[index].index+1,header:keys[rules.columns[index].index],target:targets[index]}));
 const named=chosen==='\t'?'tab':chosen;
 return {data,output:serialize(data),format,delimiter:chosen,...(mapping?{mapping}:{}),...(rules.custom?{columnRules:rules.columns.map(column=>({column:column.index+1,target:column.target??null,type:column.type,empty:column.empty}))}:{}),note:`${data.length} records · ${rules.columns.length} columns${rules.columns.length!==width?` kept from ${width}`:''} · delimiter: ${named}. ${rules.custom?'Explicit column/empty-cell policies applied; Default type follows the global inference switch.':infer?'JSON type inference enabled.':'All cell values remain strings.'}${nestedMapping?' Nested mapping: '+headerMode+' headers; numeric path segments create dense arrays.':''}${preserved?` ${preserved} unsafe numeric values retained as strings.`:''}${format==='jsonl'?' JSON Lines: one compact record per line, with a final LF after each record.':''}${parsed.inconclusive?' Auto detection was inconclusive; comma was used.':''}`};
}
export function jsonToCsv(raw,{delimiter=',',headers=true,nested=false,protect=true,newline='\r\n'}={}){
 delimiter=delimiter==='auto'?',':delimiter;delimiterOption(delimiter);if(!['\n','\r\n'].includes(newline))throw Error('Choose LF or CRLF line endings.');
 const data=parseJson(raw);
 if(!Array.isArray(data))throw Error('JSON to CSV requires an array of objects or an array of arrays.');
 if(data.length>LIMITS.rows)throw Error('JSON exceeds 10,000 records.');
 if(data.length===0)return {output:'',note:'0 records. An empty array produces an empty CSV file.'};
 const arrays=Array.isArray(data[0]);
 if(data.some(row=>arrays?!Array.isArray(row):row===null||typeof row!=='object'||Array.isArray(row)))throw Error('Use only object records or only array rows. Mixed row types and scalar records are unsupported.');
 let fields=[],rows;
 if(arrays){const width=data[0].length;if(width===0)throw Error('CSV rows need at least one column.');if(data.some(row=>row.length!==width))throw Error('JSON array rows must have the same number of columns.');fields=Array(width);rows=data;}
 else{const seen=new Set();for(const row of data)for(const key of Object.keys(row))if(!seen.has(key)){seen.add(key);fields.push(key);if(fields.length>LIMITS.columns)throw Error('JSON exceeds 200 columns.');}if(!fields.length)throw Error('Object records need at least one field.');rows=data.map(row=>fields.map(key=>Object.hasOwn(row,key)?row[key]:null));}
 if(fields.length>LIMITS.columns)throw Error('JSON exceeds 200 columns.');
 let protectedCells=0,serialized=0;
 function cell(value){
  if(value!==null&&typeof value==='object'){if(!nested)throw Error('Nested objects or arrays need Serialize nested values as JSON enabled.');value=JSON.stringify(value);serialized++;}
  if(value===null)return '';
  if(protect&&typeof value==='string'&&/^[=+\-@\t\r]/.test(value)){protectedCells++;return "'"+value;}
  return value;
 }
 const table=rows.map(row=>row.map(cell));if(!arrays&&headers)table.unshift(fields.map(cell));
 const output=outputText(unparse(table,{delimiter,newline,quotes:true,header:false,skipEmptyLines:false,escapeFormulae:false}));
 return {output,note:`${data.length} records · ${fields.length} columns. ${arrays?'Array rows have no generated header.':headers?'Header uses the union of object keys in first-seen order.':'Header omitted.'} Null and missing fields become empty cells.${serialized?` ${serialized} nested cells serialized as JSON.`:''}${protect?` Spreadsheet protection: ${protectedCells} string cells prefixed with an apostrophe.`:' Spreadsheet protection is off; original strings are retained.'}`};
}
