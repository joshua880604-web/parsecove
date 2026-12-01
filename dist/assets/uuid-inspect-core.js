// Format and documented fields only: no lookup, ownership or uniqueness claim.
const CANONICAL=/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const GREGORIAN_OFFSET=122192928000000000n;
const TYPES={1:'Gregorian time-based',2:'DCE Security (field decoding not provided)',3:'Name-based MD5',4:'Random',5:'Name-based SHA-1',6:'Reordered Gregorian time',7:'Unix-millisecond time',8:'Implementation-defined'};
export function decodeUuid(value,{flexible=false}={}){
 if(typeof value!=='string'||value.length>100||typeof flexible!=='boolean')throw Error('Enter one UUID of at most 100 characters.');
 let raw=value.trim(),inputFormat='canonical';
 if(flexible){
  if(/^urn:uuid:/i.test(raw)){inputFormat='UUID URN';raw=raw.slice(9);}
  else if(raw.startsWith('{')&&raw.endsWith('}')){inputFormat='GUID braces';raw=raw.slice(1,-1);}
  else if(/^[0-9a-f]{32}$/i.test(raw)){inputFormat='32 hexadecimal digits';raw=raw.replace(/^(.{8})(.{4})(.{4})(.{4})(.{12})$/,'$1-$2-$3-$4-$5');}
 }
 if(!CANONICAL.test(raw))throw Error('Use canonical 8-4-4-4-12 UUID text, or enable compact/GUID/URN input for those formats.');
 const uuid=raw.toLowerCase(),hex=uuid.replaceAll('-',''),special=/^0{32}$/.test(hex)?'Nil':/^f{32}$/.test(hex)?'Max':null;
 const version=special?null:parseInt(hex[12],16);
 if(!special&&!/[89ab]/.test(hex[16]))throw Error('The variant is legacy or reserved, not RFC 9562 10xx. Only Nil and Max are accepted as special exceptions.');
 if(!special&&!TYPES[version])throw Error('The version is not one of the defined UUID versions 1–8.');
 const report={valid:true,uuid,inputFormat,version,type:special?special+' UUID':TYPES[version],variant:special?special+' special value':'RFC 9562 (10xx)',unsignedInteger:BigInt('0x'+hex).toString(),timestampHex:null,unixMilliseconds:null,unixNanoseconds:null,subMillisecondNanoseconds:null,utc:null,node:null,clockSequence:null};
 if(version===1||version===6){
  report.timestampHex=version===1?hex.slice(13,16)+hex.slice(8,12)+hex.slice(0,8):hex.slice(0,12)+hex.slice(13,16);
  const ticks=BigInt('0x'+report.timestampHex)-GREGORIAN_OFFSET;
  let ms=ticks/10000n,remainder=ticks%10000n;if(remainder<0){ms--;remainder+=10000n;}
  report.unixMilliseconds=String(ms);report.unixNanoseconds=String(ticks*100n);report.subMillisecondNanoseconds=Number(remainder*100n);report.utc=new Date(Number(ms)).toISOString();
  report.node=hex.slice(20).match(/../g).join(':');report.clockSequence=parseInt(hex.slice(16,20),16)&0x3fff;
 }else if(version===7){
  report.timestampHex=hex.slice(0,12);const ms=BigInt('0x'+report.timestampHex);
  report.unixMilliseconds=String(ms);report.unixNanoseconds=String(ms*1000000n);report.subMillisecondNanoseconds=0;report.utc=new Date(Number(ms)).toISOString();
 }
 report.note=special?'Recognized special value; no creation time is defined.':version===1||version===6?'100 ns timestamp retained in unixNanoseconds; UTC shows whole milliseconds. The node field does not prove a device MAC or identity.':version===7?'The encoded timestamp is not proof of actual creation time.':version===2?'The DCE layout has application-specific/partial fields; this inspector does not reconstruct its time.':'No standard creation time can be extracted from this version. Name-based hashes cannot reveal the original name; v8 needs its producer’s field specification.';
 return report;
}
export function inspectUuidInput(input,options={}){
 if(typeof input!=='string'||input.length>100000)throw Error('Use at most 100,000 input characters and 1000 UUID lines.');
 const lines=input===''?[]:input.split(/\r\n|\r|\n/);if(/[\r\n]$/.test(input))lines.pop();
 if(!lines.length)throw Error('Enter one UUID or a list with one UUID per line.');
 if(lines.length>1000)throw Error('Use at most 1000 UUID lines.');
 if(lines.length===1)return decodeUuid(lines[0],options);
 const records=lines.map((raw,i)=>{try{return {line:i+1,input:raw,...decodeUuid(raw,options)};}catch(e){return {line:i+1,input:raw,valid:false,error:e.message};}});
 const valid=records.filter(r=>r.valid).length;return {total:records.length,valid,invalid:records.length-valid,records};
}
