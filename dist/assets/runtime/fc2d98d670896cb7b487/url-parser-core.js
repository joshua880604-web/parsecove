import {encodingInput,encodingOutput} from './encoding-core.js';
export const URL_QUERY_LIMIT=500;

function checkedText(value,label){
 if(typeof value!=='string')throw Error(`${label} must be text.`);
 const text=encodingInput(value);
 if(text!==text.trim())throw Error(`Remove surrounding whitespace from ${label.toLowerCase()}.`);
 if(/[\u0000-\u001f\u007f]/.test(text))throw Error(`${label} must be on one line without control characters.`);
 if(text.includes('\\'))throw Error(`${label} contains a backslash. Use forward slashes or an encoded component.`);
 return text;
}
function checkedHTTPResult(result,label){
 if(!['http:','https:'].includes(result.protocol)||!result.hostname)throw Error(`${label} needs an HTTP or HTTPS hostname.`);
 // Check forbidden domain code points as well: URL API implementations can differ.
 // A conforming serialized domain has no percent escapes; IPv6 literals keep brackets.
 if(!result.hostname.startsWith('[')&&/[\u0000-\u0020\u007f%#/:<>?@[\\\]^|]/.test(result.hostname))throw Error(`${label} contains an invalid hostname.`);
 return result;
}
function httpURL(text,label){
 if(!/^https?:\/\//i.test(text))throw Error(`${label} must be a complete http:// or https:// URL.`);
 let result;try{result=new URL(text);}catch{throw Error(`${label} could not be parsed. Check the hostname, port and URL structure.`);}
 return checkedHTTPResult(result,label);
}
function queryText(text){
 const beforeHash=text.split('#',1)[0],index=beforeHash.indexOf('?');
 return index===-1?null:beforeHash.slice(index+1);
}
function decodePart(raw,plusAsSpace){
 try{return {value:decodeURIComponent(plusAsSpace?raw.replace(/\+/g,' '):raw),error:null};}
 catch{return {value:null,error:'Invalid percent escape or UTF-8. The encoded text is retained.'};}
}
export function parseWebURL(input,{base='',plusAsSpace=true}={}){
 const source=checkedText(input,'URL input');
 if(!source)throw Error('Enter a URL, or a relative reference with an explicit base URL.');
 if(typeof plusAsSpace!=='boolean')throw Error('Choose how plus signs are interpreted.');
 const scheme=source.match(/^([a-z][a-z\d+.-]*):/i);
 let url,baseUsed=null;
 if(scheme)url=httpURL(source,'URL input');
 else{
  const baseText=checkedText(base,'Base URL');
  if(!baseText)throw Error('Relative references need an explicit HTTP or HTTPS base URL.');
  const baseURL=httpURL(baseText,'Base URL');baseUsed=baseText;
  try{url=new URL(source,baseURL);}catch{throw Error('The relative reference could not be resolved against this base URL.');}
  checkedHTTPResult(url,'Resolved URL');
 }
 const components={};
 for(const key of ['protocol','origin','host','hostname','port','pathname','search','hash','username','password'])components[key]=url[key];
 const serialized=queryText(url.href),pairs=[],counts=new Map();let emptySegments=0,decodingErrors=0;
 for(const segment of serialized===null||serialized===''?[]:serialized.split('&')){
  if(segment===''){emptySegments++;continue;}
  if(pairs.length>=URL_QUERY_LIMIT)throw Error('The query exceeds 500 name/value pairs. Use a smaller URL.');
  const equals=segment.indexOf('='),hasEquals=equals!==-1;
  const encodedName=hasEquals?segment.slice(0,equals):segment,encodedValue=hasEquals?segment.slice(equals+1):'';
  const name=decodePart(encodedName,plusAsSpace),value=decodePart(encodedValue,plusAsSpace);
  const errors=[];
  if(name.error){errors.push({part:'name',message:name.error});decodingErrors++;}
  if(value.error){errors.push({part:'value',message:value.error});decodingErrors++;}
  pairs.push({position:pairs.length+1,encodedName,encodedValue,hasEquals,name:name.value,value:value.value,errors});
  if(name.value!==null)counts.set(name.value,(counts.get(name.value)||0)+1);
 }
 const duplicateNames=[...counts].filter(([,count])=>count>1).map(([name,count])=>({name,count}));
 const result={input:source,inputType:scheme?'absolute':'relative',baseUsed,normalizedURL:url.href,components,
  query:{inputQuery:queryText(source),serializedQuery:serialized,plusAsSpace,pairs,duplicateNames,emptySegments,decodingErrors}};
 // Bound every full-details export before presenting a successful result.
 serializeURLResult(result,'details');return result;
}
export function serializeURLResult(result,scope='pairs'){
 if(!result||!['pairs','details'].includes(scope))throw Error('Choose query pairs or complete URL details.');
 return encodingOutput(JSON.stringify(scope==='pairs'?result.query.pairs:result,null,2)+'\n');
}
