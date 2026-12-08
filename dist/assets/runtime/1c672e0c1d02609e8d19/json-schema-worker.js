import {validateJsonSchema} from './json-schema-core.js';
self.postMessage({type:'ready'});
self.onmessage=event=>{
 const {id,instance,schema,options}=event.data||{};
 const result=validateJsonSchema(instance,schema,options);self.postMessage({type:'result',id,result});
};
