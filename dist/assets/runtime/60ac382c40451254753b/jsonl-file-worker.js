import {scanJsonlFile,readIndexedRecord,createFileOutput} from './jsonl-file-core.js';
import {renderJson} from './json-document.js';

let dataset=null,operation=0;
const send=(id,type,data)=>postMessage({id,type,data});
async function scan(file,id,ticket,phase,onRecord){return scanJsonlFile(file,{keepIndex:phase==='Inspecting',onRecord,check:()=>{if(ticket!==operation)throw Error('Operation cancelled.');},onProgress:progress=>send(id,'progress',{phase,...progress})});}
self.onmessage=async({data:request})=>{
 const {id,type,payload={}}=request;
 if(type==='cancel'){operation++;return;}
 try{
  if(type==='open'){
   const ticket=++operation;dataset=null;const result=await scan(payload.file,id,ticket,'Inspecting');
   if(ticket!==operation)return;dataset={file:payload.file,...result};const {records,...summary}=result;send(id,'result',summary);
  }else if(type==='page'){
   if(!dataset)throw Error('Open and fully inspect a JSONL file first.');
   const {filter='all',page=0,size=25,jump=null}=payload;
   if(!['all','valid','errors'].includes(filter)||![25,50,100].includes(size)||!Number.isInteger(page)||page<0)throw Error('Invalid file navigation options.');
   const rows=dataset.records.filter(row=>filter==='all'||(filter==='errors'?!!row.error:!row.error));
   const pageIndex=Math.max(0,Math.min(page,Math.max(0,Math.ceil(rows.length/size)-1))),visible=rows.slice(pageIndex*size,(pageIndex+1)*size);
   const selected=visible.find(row=>row.number===jump)??visible[0];
   const detail=selected?await readIndexedRecord(dataset.file,selected):null;
   send(id,'result',{rows:visible,page:pageIndex,pages:Math.ceil(rows.length/size),matches:rows.length,total:dataset.total,detail});
  }else if(type==='detail'){
   if(!dataset||!Number.isInteger(payload.number)||payload.number<1||payload.number>dataset.total)throw Error('Choose an existing record number.');
   send(id,'result',await readIndexedRecord(dataset.file,dataset.records[payload.number-1]));
  }else if(type==='export'){
   if(!dataset)throw Error('Open and fully inspect a file before exporting.');
   const ticket=++operation,{format,options={}}=payload;
   if(!['jsonl','array','csv','errors'].includes(format))throw Error('Choose a supported file export format.');
   if(format!=='errors'&&dataset.errors)throw Error('Correct every invalid record before exporting the complete dataset.');
   const sink=createFileOutput();let note='',mime='text/plain;charset=utf-8';
   if(format==='errors'){
    for(let i=0;i<dataset.records.length;i++){
     if(ticket!==operation)return;
     const row=dataset.records[i];if(row.error)sink.write(JSON.stringify({record:row.number,sourceLine:row.line,startByte:row.start,endByte:row.end,...row.error})+'\n');
     if(i%512===0){send(id,'progress',{phase:'Creating error report',bytes:i,totalBytes:dataset.total,records:i});await new Promise(resolve=>setTimeout(resolve,0));}
    }
    note=`${dataset.errors} diagnostics. Byte offsets are zero-based; end is exclusive and excludes LF. No source records are skipped from the count.`;
   }else{
    let encoder=null;
    if(format==='csv'){
     const {createJsonlCsvEncoder}=await import('./jsonl-csv-core.js');if(ticket!==operation)return;encoder=createJsonlCsvEncoder(options);
     await scan(dataset.file,id,ticket,'Discovering CSV columns',record=>encoder.collect(record));sink.write(encoder.start(dataset.total));mime='text/csv;charset=utf-8';
    }else if(format==='array'){sink.write('[');mime='application/json;charset=utf-8';}
    let count=0;
    const exported=await scan(dataset.file,id,ticket,'Creating '+format.toUpperCase(),record=>{
     if(record.error)throw Error('File contains an invalid record. No partial export is available.');
     if(encoder)sink.write(encoder.row(record));
     else{if(format==='array'&&count)sink.write(',');sink.write(renderJson(record.document,0));if(format==='jsonl')sink.write('\n');}
     count++;
    });
    if(exported.total!==dataset.total)throw Error('Source record count changed. Inspect the file again.');
    if(format==='array')sink.write(']\n');
    note=encoder?encoder.finish().note:`All ${count} records. Number/string tokens are retained; layout is compacted. Large array output can exceed the editable text tools’ limits.`;
   }
   if(ticket!==operation)return;send(id,'result',{...sink.finish(mime),format,note});
  }else throw Error('Unsupported file operation.');
 }catch(error){send(id,'error',{message:error.message.slice(0,500)});}
};
postMessage({type:'ready'});
