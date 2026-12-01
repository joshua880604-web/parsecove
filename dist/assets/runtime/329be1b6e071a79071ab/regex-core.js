// Run only inside the tool's terminable worker. No user JavaScript is evaluated.
export const REGEX_LIMITS={pattern:10000,flags:16,input:200000,template:10000,matches:500,captures:100,captureText:500000,replacement:1000000,report:3000000};
function checked(value,limit,label){
 if(typeof value!=='string')throw Error(`${label} must be text.`);
 if(value.length>limit)throw Error(`${label} exceeds ${limit.toLocaleString('en-US')} UTF-16 code units.`);
 return value;
}
function wellFormed(text){
 for(let i=0;i<text.length;i++){
  const unit=text.charCodeAt(i);
  if(unit>=0xd800&&unit<=0xdbff){const next=text.charCodeAt(++i);if(!(next>=0xdc00&&next<=0xdfff))return false;}
  else if(unit>=0xdc00&&unit<=0xdfff)return false;
 }
 return true;
}
function advance(text,index,unicode){
 if(unicode&&index+1<text.length){const first=text.charCodeAt(index),second=text.charCodeAt(index+1);if(first>=0xd800&&first<=0xdbff&&second>=0xdc00&&second<=0xdfff)return index+2;}
 return index+1;
}
function replacementFor(template,match,input,append){
 let literal=0;
 for(let i=0;i<template.length;i++){
  if(template[i]!=='$'||i+1===template.length)continue;
  const next=template[i+1];let value,end=i+2,recognized=true;
  if(next==='$')value='$';
  else if(next==='&')value=match[0];
  else if(next==='`')value=input.slice(0,match.index);
  else if(next==="'")value=input.slice(match.index+match[0].length);
  else if(next>='0'&&next<='9'){
   let number=Number(next),digits=1;
   if(i+2<template.length&&template[i+2]>='0'&&template[i+2]<='9'){
    const two=Number(template.slice(i+1,i+3));if(two>0&&two<match.length){number=two;digits=2;}
   }
   if(number>0&&number<match.length){value=match[number]??'';end=i+1+digits;}else recognized=false;
  }else if(next==='<'&&match.groups!==undefined){
   const close=template.indexOf('>',i+2);
   if(close===-1)recognized=false;
   else{const name=template.slice(i+2,close);value=Object.hasOwn(match.groups,name)?match.groups[name]??'':'';end=close+1;}
  }else recognized=false;
  if(recognized){append(template.slice(literal,i));append(value);i=end-1;literal=end;}
 }
 append(template.slice(literal));
}
function replaceBounded(input,matches,template){
 let length=0,cursor=0;const chunks=[];
 const append=part=>{if(!part)return;length+=part.length;if(length>REGEX_LIMITS.replacement)throw Error('Replacement exceeds 1,000,000 UTF-16 code units. Shorten the template or input.');chunks.push(part);};
 for(const match of matches){append(input.slice(cursor,match.index));replacementFor(template,match,input,append);cursor=match.index+match[0].length;}
 append(input.slice(cursor));return chunks.join('');
}
export function evaluateRegex({pattern,flags,input,replacement}={}){
 checked(pattern,REGEX_LIMITS.pattern,'Pattern');checked(flags,REGEX_LIMITS.flags,'Flags');
 checked(input,REGEX_LIMITS.input,'Test text');checked(replacement,REGEX_LIMITS.template,'Replacement template');
 const regex=new RegExp(pattern,flags),native=[],matches=[];let limited=false,captureSize=0;
 const budget=value=>{if(value!==undefined){captureSize+=value.length;if(captureSize>REGEX_LIMITS.captureText)throw Error('Matched text and captures exceed the aggregate 500,000-code-unit limit. Shorten the input or reduce captures.');}return value??null;};
 let match;
 while((match=regex.exec(input))!==null){
  if(matches.length>=REGEX_LIMITS.matches){limited=true;break;}
  if(match.length-1>REGEX_LIMITS.captures)throw Error('A match exceeds 100 numbered captures. Reduce the capturing groups.');
  const groups=match.groups===undefined?null:Object.fromEntries(Object.entries(match.groups).map(([name,value])=>[name,budget(value)]));
  matches.push({number:matches.length+1,start:match.index,end:match.index+match[0].length,value:budget(match[0]),captures:match.slice(1).map(budget),groups,
   indices:match.indices?{match:[...match.indices[0]],captures:match.indices.slice(1).map(pair=>pair?[...pair]:null),groups:match.indices.groups?Object.fromEntries(Object.entries(match.indices.groups).map(([name,pair])=>[name,pair?[...pair]:null])):null}:null});
  native.push(match);
  if(!regex.global)break;
  if(match[0]==='')regex.lastIndex=advance(input,regex.lastIndex,regex.unicode||regex.flags.includes('v'));
 }
 let substituted;
 if(limited)substituted={text:null,complete:false,wellFormed:null,message:'More than 500 matches. Only the first 500 are recorded; replacement is unavailable. Narrow the pattern or shorten the input.'};
 else{
  try{const text=replaceBounded(input,native,replacement),valid=wellFormed(text);substituted={text,complete:true,wellFormed:valid,message:valid?(text===''?'Replacement is an empty string. TXT download is available.':'Complete replacement result. Copy and TXT download add no framing.'):'Replacement contains unpaired UTF-16 surrogates. Plain-text preview, copy and TXT download are unavailable; the JSON report preserves exact code units. Consider u or v mode.'};}
  catch(error){substituted={text:null,complete:false,wellFormed:null,message:error.message};}
 }
 return {engine:'JavaScript RegExp',requested:{pattern,flags,input,replacement},regex:{source:regex.source,flags:regex.flags,lastIndexAtStart:0},offsetUnit:'UTF-16 code units; end offsets are exclusive',inputWellFormed:wellFormed(input),matchesLimited:limited,matchesRecorded:matches.length,captureCount:matches.length?matches[0].captures.length:null,matches,replacement:substituted};
}
export function regexReportJSON(report){
 const text=JSON.stringify(report,null,2)+'\n';
 if(text.length>REGEX_LIMITS.report)throw Error('The JSON report exceeds 3,000,000 characters. Reduce the input, captures or replacement output.');
 return text;
}
