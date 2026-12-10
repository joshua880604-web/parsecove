import {jsonDocument} from './json-document.js';
import {createJsonExplorerModel} from './json-explorer-core.js';
import {schemaSamples} from './json-schema-samples.js';

export function jsonSchemaLocation(raw,target){
 if(typeof target!=='string'||target.length>4096)throw Error('No exact location is available for this issue.');
 const model=createJsonExplorerModel(jsonDocument(raw),raw);
 return model.range(model.resolve(target));
}
export function jsonSampleLocation(raw,{mode='json',line=1,target}={}){
 const sample=schemaSamples(raw,mode).find(source=>source.line===line);
 if(!sample)throw Error('The original sample line is not available.');
 const range=jsonSchemaLocation(sample.text,target),start=sample.start+range.start,end=sample.start+range.end;
 return {...range,start,end,line:sample.line+range.line-1,editorStart:raw.slice(0,start).replace(/\r\n?/g,'\n').length,editorEnd:raw.slice(0,end).replace(/\r\n?/g,'\n').length};
}
