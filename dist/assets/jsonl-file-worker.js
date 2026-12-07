import {scanJsonlFile,readIndexedRecord} from './jsonl-file-core.js';
import {searchIndexedFile,sourceTextMatch} from './jsonl-file-search.js';
import {fileSelection,exportIndexedFile} from './jsonl-file-export.js';

let dataset=null,operation=0;
const send=(id,type,data)=>postMessage({id,type,data});
function searchInfo(value){if(!value)return null;const {indices,...info}=value;return info;}
function matchDetail(detail,search){return detail?{...detail,match:search&&detail.raw!==null&&search.indices.has(detail.number)?sourceTextMatch(detail.raw,search.query,search):null}:null;}
async function scan(file,id,ticket,phase,onRecord){return scanJsonlFile(file,{keepIndex:phase==='Inspecting',onRecord,check:()=>{if(ticket!==operation)throw Error('Operation cancelled.');},onProgress:progress=>send(id,'progress',{phase,...progress})});}
self.onmessage=async({data:request})=>{
 const {id,type,payload={}}=request;
 if(type==='cancel'){operation++;return;}
 try{
  if(type==='open'){
   const ticket=++operation;dataset=null;const result=await scan(payload.file,id,ticket,'Inspecting');
   if(ticket!==operation)return;dataset={file:payload.file,...result,search:null};const {records,...summary}=result;send(id,'result',summary);
  }else if(type==='search'){
   if(!dataset)throw Error('Open and fully inspect a file before searching.');
   const current=dataset,ticket=++operation;current.search=null;
   const result=await searchIndexedFile(current.file,current.records,{query:payload.query,caseSensitive:payload.caseSensitive,check:()=>{if(ticket!==operation||current!==dataset)throw Error('Search cancelled.');},onProgress:progress=>send(id,'progress',{phase:'Searching source text',...progress})});
   if(ticket!==operation||current!==dataset)return;
   const {numbers,...info}=result;current.search={...info,indices:new Set(numbers)};send(id,'result',info);
  }else if(type==='clear-search'){
   if(!dataset)throw Error('Open and fully inspect a file first.');
   operation++;dataset.search=null;send(id,'result',{cleared:true});
  }else if(type==='page'){
   if(!dataset)throw Error('Open and fully inspect a JSONL file first.');
   const {filter='all',page=0,size=25,jump=null}=payload;
   if(!['all','valid','errors'].includes(filter)||![25,50,100].includes(size)||!Number.isInteger(page)||page<0)throw Error('Invalid file navigation options.');
   const search=dataset.search;
   const rows=dataset.records.filter(row=>(!search||search.indices.has(row.number))&&(filter==='all'||(filter==='errors'?!!row.error:!row.error)));
   const pageIndex=Math.max(0,Math.min(page,Math.max(0,Math.ceil(rows.length/size)-1))),visible=rows.slice(pageIndex*size,(pageIndex+1)*size);
   const selected=visible.find(row=>row.number===jump)??visible[0];
   const detail=selected?matchDetail(await readIndexedRecord(dataset.file,selected),search):null;
   const {rows:ignored,...selection}=fileSelection(dataset,{scope:'view',filter,expectedSearch:searchInfo(search)});
   send(id,'result',{rows:visible,page:pageIndex,pages:Math.ceil(rows.length/size),matches:rows.length,total:dataset.total,detail,search:searchInfo(search),selection});
  }else if(type==='detail'){
   if(!dataset||!Number.isInteger(payload.number)||payload.number<1||payload.number>dataset.total)throw Error('Choose an existing record number.');
   send(id,'result',matchDetail(await readIndexedRecord(dataset.file,dataset.records[payload.number-1]),dataset.search));
  }else if(type==='export'){
   if(!dataset)throw Error('Open and fully inspect a file before exporting.');
   const current=dataset,ticket=++operation;
   const value=await exportIndexedFile(current,payload,{check(){if(ticket!==operation||current!==dataset)throw Error('Export cancelled.');},onProgress:data=>send(id,'progress',data)});
   if(ticket!==operation||current!==dataset)return;send(id,'result',value);
  }else throw Error('Unsupported file operation.');
 }catch(error){send(id,'error',{message:error.message.slice(0,500)});}
};
postMessage({type:'ready'});
