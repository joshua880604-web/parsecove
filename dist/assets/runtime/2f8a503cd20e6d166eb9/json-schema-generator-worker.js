import {generateJsonSchema} from './json-schema-generator-core.js';
import {validateJsonSchema} from './json-schema-core.js';
self.postMessage({type:'ready'});
self.onmessage=event=>{
 const {id,raw,schema,action,options}=event.data||{};
 const result=action==='check'?validateJsonSchema(raw,schema,options):generateJsonSchema(raw,options);
 self.postMessage({type:'result',id,result});
};
