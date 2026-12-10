import {validateJsonSchema} from './json-schema-core.js';
import {schemaSamples} from './json-schema-samples.js';

const clip=value=>typeof value==='string'&&value.length>500?value.slice(0,500).replace(/[\uD800-\uDBFF]$/,'')+'…':value;
export function reviewJsonSchema(raw,schema,{mode='json',formats=false}={}){
 const report={state:'unavailable',schemaSource:'edited',mode,dialect:null,formatsChecked:formats,samples:0,checkedSamples:0,passed:0,failed:0,complete:false,allSamplesMatch:null,issuesLimited:false,records:[],policy:'Each sample is evaluated against the complete, unchanged edited schema, preserving root local references. Checks stop on unsupported input/schema states. Issue previews and exact location targets share a limit of three per record and 80,000 serialized characters in total. Display paths/messages may be clipped. Location actions use only retained exact targets; unavailable targets are null. No source samples or schema text are embedded in this report.'};
 try{
  const sources=schemaSamples(raw,mode);report.samples=sources.length;let issueSize=0;
  for(const [index,source] of sources.entries()){
   const result=validateJsonSchema(source.text,schema,{dialect:'auto',formats});
   report.dialect=result.dialect;report.engine=result.engine;
   const record={sample:index+1,line:source.line,state:result.state,valid:result.valid,issues:[],issuesLimited:result.issuesLimited,pathsOrMessagesClipped:false};
   for(const item of result.issues.slice(0,3)){
    let issue={keyword:clip(item.keyword),message:clip(item.message),instancePath:clip(item.instancePath),schemaPath:clip(item.schemaPath)};
    if(Object.keys(issue).some(key=>issue[key]!==item[key]))record.pathsOrMessagesClipped=true;
    const target=value=>typeof value==='string'&&value.length<=4096?value:null;
    const complete={...issue,instanceTarget:target(item.instanceTarget),schemaTarget:target(item.schemaTarget)};
    if(issueSize+JSON.stringify(complete).length<=80000)issue=complete;
    else{issue={...issue,instanceTarget:null,schemaTarget:null,targetsOmitted:true};record.issuesLimited=true;}
    const size=JSON.stringify(issue).length;if(issueSize+size>80000){record.issuesLimited=true;break;}issueSize+=size;record.issues.push(issue);
   }
   record.issuesLimited||=record.issues.length<result.issues.length;report.issuesLimited||=record.issuesLimited||record.pathsOrMessagesClipped;report.records.push(record);
   if(result.valid!==true&&result.valid!==false){report.message=`No complete sample verdict. Sample ${index+1} returned ${result.state}.`;return report;}
   report.checkedSamples++;if(result.valid)report.passed++;else report.failed++;
  }
  report.complete=true;report.allSamplesMatch=report.failed===0;report.state=report.failed?'samples-invalid':'verified';return report;
 }catch(error){report.message=error.message.slice(0,1200);if(error.line)report.line=error.line;return report;}
}
