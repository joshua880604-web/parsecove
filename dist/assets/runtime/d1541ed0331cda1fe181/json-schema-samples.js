import {GENERATOR_LIMITS} from './json-schema-generator-limits.js';

export function schemaSamples(raw,mode='json'){
 if(typeof raw!=='string'||raw.length>GENERATOR_LIMITS.input)throw Error('Input is limited to 900,000 UTF-16 code units.');
 if(!['json','jsonl'].includes(mode))throw Error('Choose JSON or explicit JSONL sample mode.');
 if(raw.charCodeAt(0)===0xfeff)throw Error('Remove the leading BOM before checking or generating a schema.');
 if(mode==='json')return [{text:raw,line:1,start:0,end:raw.length}];
 const lines=raw.split('\n');if(lines.at(-1)==='')lines.pop();
 if(!lines.length||lines.length>GENERATOR_LIMITS.samples)throw Error('JSONL accepts 1–100 samples, one complete JSON value per physical line.');
 let offset=0;return lines.map((line,i)=>{
  const start=offset;offset+=line.length+1;
  const text=line.endsWith('\r')?line.slice(0,-1):line;
  if(!text.trim()||text.charCodeAt(0)===0xfeff)throw Object.assign(Error(`JSONL line ${i+1} ${text.trim()?'starts with a BOM.':'is blank. Remove blank records.'}`),{line:i+1});
  return {text,line:i+1,start,end:start+text.length};
 });
}
