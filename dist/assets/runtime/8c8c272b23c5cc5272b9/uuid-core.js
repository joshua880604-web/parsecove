export const UUID_BATCH_LIMIT=1000;
const V4=/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const V47=/^[0-9a-f]{8}-[0-9a-f]{4}-[47][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const MAX_V7_MS=281474976710655n;
function countValue(value){
 const raw=String(value).trim(),count=Number(raw);
 if(!/^\d{1,4}$/.test(raw)||!Number.isInteger(count)||count<1||count>UUID_BATCH_LIMIT)throw Error('Choose a whole count from 1 to 1000.');
 return count;
}
export function generateUuids(value,source=globalThis.crypto){
 const count=countValue(value);
 if(typeof source?.getRandomValues!=='function')throw Error('Web Crypto is unavailable. Use a supported browser; no weaker random source is used.');
 const ids=[];
 for(let i=0;i<count;i++){
  if(typeof source.randomUUID==='function'){ids.push(source.randomUUID());continue;}
  const bytes=source.getRandomValues(new Uint8Array(16));
  bytes[6]=(bytes[6]&0x0f)|0x40;bytes[8]=(bytes[8]&0x3f)|0x80;
  const h=Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');
  ids.push(`${h.slice(0,8)}-${h.slice(8,12)}-${h.slice(12,16)}-${h.slice(16,20)}-${h.slice(20)}`);
 }
 if(!ids.every(id=>V4.test(id)))throw Error('The random source returned an invalid UUID v4 value.');
 return ids;
}
export function generateUuidV7s(value,{milliseconds=Date.now(),source=globalThis.crypto}={}){
 const count=countValue(value),raw=String(milliseconds).trim();
 if(!/^\d{1,15}$/.test(raw)||BigInt(raw)>MAX_V7_MS)throw Error('Use whole Unix milliseconds from 0 to 281474976710655.');
 if(typeof source?.getRandomValues!=='function')throw Error('Web Crypto is unavailable. Use a supported browser; no weaker random source is used.');
 const timeHex=BigInt(raw).toString(16).padStart(12,'0'),ids=[];
 for(let i=0;i<count;i++){
  const bytes=source.getRandomValues(new Uint8Array(10));
  bytes[0]=(bytes[0]&0x0f)|0x70;bytes[2]=(bytes[2]&0x3f)|0x80;
  const tail=Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('');
  ids.push(`${timeHex.slice(0,8)}-${timeHex.slice(8)}-${tail.slice(0,4)}-${tail.slice(4,8)}-${tail.slice(8)}`);
 }
 return ids;
}
export function inspectUuid(value){
 if(typeof value!=='string'||value.length>100||!V47.test(value.trim()))throw Error('Enter one canonical UUID v4 or v7 with RFC variant bits (8, 9, a or b). Other versions and wrappers are not supported by this inspector.');
 const uuid=value.trim().toLowerCase(),version=Number(uuid[14]),timestampHex=version===7?uuid.replaceAll('-','').slice(0,12):null;
 const milliseconds=timestampHex===null?null:Number(BigInt('0x'+timestampHex));
 return {uuid,version,variant:'RFC 9562 (10xx)',unixMilliseconds:milliseconds===null?null:String(milliseconds),utc:milliseconds===null?null:new Date(milliseconds).toISOString(),timestampHex};
}
export function formatUuids(ids,{uppercase=false,format='lines'}={}){
 if(!Array.isArray(ids)||ids.length>UUID_BATCH_LIMIT||!ids.every(id=>typeof id==='string'&&V47.test(id)))throw Error('Expected a bounded list of UUID v4 or v7 values.');
 if(!['lines','json'].includes(format))throw Error('Choose line-separated text or a JSON array.');
 if(!ids.length)return '';
 const values=ids.map(id=>uppercase?id.toUpperCase():id.toLowerCase());
 return (format==='json'?JSON.stringify(values,null,2):values.join('\n'))+'\n';
}
