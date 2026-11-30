export const UUID_BATCH_LIMIT=1000;
const V4=/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
export function generateUuids(value,source=globalThis.crypto){
 const raw=String(value).trim(),count=Number(raw);
 if(!/^\d{1,4}$/.test(raw)||!Number.isInteger(count)||count<1||count>UUID_BATCH_LIMIT)throw Error('Choose a whole count from 1 to 1000.');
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
export function formatUuids(ids,{uppercase=false,format='lines'}={}){
 if(!Array.isArray(ids)||ids.length>UUID_BATCH_LIMIT||!ids.every(id=>typeof id==='string'&&V4.test(id)))throw Error('Expected a bounded list of UUID v4 values.');
 if(!['lines','json'].includes(format))throw Error('Choose line-separated text or a JSON array.');
 if(!ids.length)return '';
 const values=ids.map(id=>uppercase?id.toUpperCase():id.toLowerCase());
 return (format==='json'?JSON.stringify(values,null,2):values.join('\n'))+'\n';
}
