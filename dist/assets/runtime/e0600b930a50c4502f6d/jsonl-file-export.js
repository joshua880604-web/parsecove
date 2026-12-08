import {scanJsonlFile,createFileOutput} from './jsonl-file-core.js';
import {renderJson} from './json-document.js';

function recordRanges(rows){const ranges=[];for(const row of rows){const last=ranges.at(-1);if(last&&last[1]+1===row.number)last[1]=row.number;else ranges.push([row.number,row.number]);}return ranges;}

export function fileSelection(dataset,{scope='all',filter='all',expectedSearch=null}={}){
 if(!dataset?.complete||!Array.isArray(dataset.records))throw Error('Fully inspect the current file first.');
 if(!['all','view'].includes(scope)||!['all','valid','errors'].includes(filter))throw Error('Choose a supported export scope and status filter.');
 const search=scope==='view'?dataset.search:null;
 if(scope==='view'&&((search?.query??null)!==(expectedSearch?.query??null)||(search&&search.caseSensitive!==expectedSearch?.caseSensitive)))throw Error('The source-text search changed. Run Search or Clear text search before exporting this view.');
 const rows=dataset.records.filter(row=>scope==='all'||((!search||search.indices.has(row.number))&&(filter==='all'||(filter==='errors'?!!row.error:!row.error))));
 return {rows,scope,filter:scope==='view'?filter:'all',selectedRecords:rows.length,selectedErrors:rows.filter(row=>row.error).length,totalRecords:dataset.total,sourceErrors:dataset.errors,excludedRecords:dataset.total-rows.length,sourceRecordRanges:recordRanges(rows),search:search?{query:search.query,caseSensitive:search.caseSensitive,searched:search.searched,invalidUtf8:search.invalidUtf8,oversized:search.oversized}:null};
}

export async function exportIndexedFile(dataset,{format,options={},scope='all',filter='all',expectedSearch=null}={}, {check=()=>{},onProgress=()=>{}}={}){
 if(!['jsonl','array','csv','errors'].includes(format))throw Error('Choose a supported file export format.');
 const selection=fileSelection(dataset,format==='errors'?{scope:'all'}:{scope,filter,expectedSearch});
 if(format!=='errors'&&selection.selectedErrors)throw Error(selection.scope==='all'?'Correct every invalid record before exporting the complete dataset.':'The selected view contains invalid records. Choose Valid records explicitly or correct the source; no records are silently skipped.');
 const {rows,...manifest}=selection,selected=new Set(rows.map(row=>row.number)),sink=createFileOutput();
 let mime='text/plain;charset=utf-8',note='';
 check();
 if(format==='errors'){
  for(let i=0;i<rows.length;i++){
   check();const row=rows[i];
   if(row.error)sink.write(JSON.stringify({record:row.number,sourceLine:row.line,startByte:row.start,endByte:row.end,...row.error})+'\n');
   if(i%512===0){onProgress({phase:'Creating error report',bytes:i,totalBytes:rows.length,records:i});await new Promise(resolve=>setTimeout(resolve,0));}
  }
  note=`${dataset.errors} diagnostics from the complete file. Byte offsets are zero-based; end is exclusive and excludes LF.`;
 }else{
  const scan=(phase,onRecord)=>scanJsonlFile(dataset.file,{keepIndex:false,check,onRecord,onProgress:data=>onProgress({phase,...data})});
  let encoder=null;
  if(format==='csv'){
   const {createJsonlCsvEncoder}=await import('./jsonl-csv-core.js');check();encoder=createJsonlCsvEncoder(options);
   if(rows.length)await scan('Discovering selected CSV columns',record=>{if(selected.has(record.number))encoder.collect(record);});
   sink.write(encoder.start(rows.length));mime='text/csv;charset=utf-8';
  }else if(format==='array'){sink.write('[');mime='application/json;charset=utf-8';}
  let count=0;
  if(rows.length){
   const scanned=await scan('Creating '+format.toUpperCase(),record=>{
    if(!selected.has(record.number))return;
    if(record.error)throw Error('The selected records are no longer valid. Inspect the file again.');
    if(encoder)sink.write(encoder.row(record));
    else{if(format==='array'&&count)sink.write(',');sink.write(renderJson(record.document,0));if(format==='jsonl')sink.write('\n');}
    count++;
   });
   if(scanned.total!==dataset.total)throw Error('Source record count changed. Inspect the file again.');
  }
  if(count!==rows.length)throw Error('Export selection is incomplete. No partial output is available.');
  if(format==='array')sink.write(']\n');
  const scopeNote=scope==='view'?`Selected view: ${count} of ${dataset.total} original records; ${selection.excludedRecords} excluded, including ${dataset.errors} complete-file errors in the source. Selection manifest maps output record order to original record numbers.`:`All ${count} records.`;
  note=scopeNote+' '+(encoder?encoder.finish().note:'Number/string tokens are retained; layout is compacted. Large array output can exceed editable document limits.');
 }
 check();return {...sink.finish(mime),format,scope:selection.scope,manifest:{version:1,format,...manifest,outputRecords:format==='errors'?dataset.errors:selection.selectedRecords,...(format==='errors'?{sourceRecordRanges:recordRanges(rows.filter(row=>row.error))}:{}),sourceBytes:dataset.file.size,recordNumberBase:1,outputOrder:'source-record order; ranges map output records and are inclusive; CSV numbering counts data records, not physical lines'},note};
}
