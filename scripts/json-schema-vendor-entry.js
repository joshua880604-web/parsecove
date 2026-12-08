import Ajv7 from 'ajv';
import Ajv2020 from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';
import equal from './json-schema-equal.cjs';
import {SCHEMA_STRING_FORMATS} from '../dist/assets/json-schema-limits.js';

function decimal(value){
 const m=/^(-?)(\d+)(?:\.(\d+))?(?:e([+-]?\d+))?$/i.exec(String(value));
 return {coefficient:BigInt(m[1]+m[2]+(m[3]||'')),exponent:Number(m[4]||0)-(m[3]||'').length};
}
export function exactMultipleOf(divisor,data){
 if(typeof data!=='number'||!Number.isFinite(data))return false;
 if(!(divisor>0)||!Number.isFinite(divisor))return false;
 const a=decimal(data),b=decimal(divisor),difference=a.exponent-b.exponent;
 return difference>=0?(a.coefficient*10n**BigInt(difference))%b.coefficient===0n:a.coefficient%(b.coefficient*10n**BigInt(-difference))===0n;
}
function canonical(value){
 if(value===null||typeof value!=='object')return JSON.stringify(value);
 if(Array.isArray(value))return '['+value.map(canonical).join(',')+']';
 return '{'+Object.keys(value).sort().map(key=>JSON.stringify(key)+':'+canonical(value[key])).join(',')+'}';
}
function uniqueItems(enabled,data){
 uniqueItems.errors=null;if(!enabled)return true;
 const seen=new Map();for(let i=0;i<data.length;i++){const key=canonical(data[i]);if(seen.has(key)){uniqueItems.errors=[{keyword:'uniqueItems',params:{i:seen.get(key),j:i},message:'must not have duplicate JSON values'}];return false;}seen.set(key,i);}return true;
}

export function createSchemaValidator(dialect,formats){
 const Constructor=dialect==='draft7'?Ajv7:Ajv2020;
 const ajv=new Constructor({allErrors:false,verbose:true,strictSchema:false,ignoreKeywordsWithRef:dialect==='draft7',strictTypes:false,strictTuples:false,strictRequired:false,allowMatchingProperties:true,ownProperties:true,validateFormats:formats,validateSchema:true,coerceTypes:false,useDefaults:false,removeAdditional:false,inlineRefs:false,loopRequired:64,loopEnum:64,logger:false});
 if(formats)addFormats(ajv,{formats:SCHEMA_STRING_FORMATS,mode:'full',keywords:false});
 ajv.removeKeyword('enum');ajv.addKeyword({keyword:'enum',schemaType:'array',validate:(values,data)=>values.some(value=>equal(value,data)),errors:false,metaSchema:{type:'array'}});
 ajv.removeKeyword('multipleOf');ajv.addKeyword({keyword:'multipleOf',type:'number',schemaType:'number',validate:exactMultipleOf,errors:false,metaSchema:{type:'number',exclusiveMinimum:0}});
 ajv.removeKeyword('uniqueItems');ajv.addKeyword({keyword:'uniqueItems',type:'array',schemaType:'boolean',validate:uniqueItems,errors:true});
 const canonical=dialect==='draft7'?'http://json-schema.org/draft-07/schema':'https://json-schema.org/draft/2020-12/schema';
 const alias=dialect==='draft7'?'https://json-schema.org/draft-07/schema':'http://json-schema.org/draft/2020-12/schema';
 ajv.addMetaSchema(ajv.getSchema(canonical).schema,alias);
 return ajv;
}
