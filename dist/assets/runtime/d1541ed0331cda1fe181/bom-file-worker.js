import {inspectBomFile} from './bom-file-core.js';
self.onmessage=async event=>{
 const {id,file}=event.data;
 try{const result=await inspectBomFile(file,{onProgress:value=>self.postMessage({type:'progress',id,...value})});self.postMessage({type:'result',id,result});}
 catch(error){self.postMessage({type:'failure',id,message:error.message||'Local file inspection failed.'});}
};
self.postMessage({type:'ready'});
