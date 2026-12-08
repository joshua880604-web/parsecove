import {createJsonSchemaUI} from './json-schema-ui.js';
import {SCHEMA_LIMITS} from './json-schema-limits.js';
import {revealWorkspace} from './workspace-navigation.js';

// This tray owns a complete in-memory result. Shared comparison sources are never replaced.
export function createResultSchemaUI({$,text,showError,download}){
 const input=$('#patch-schema-instance');let origin=null;
 const labels={patch:'JSON Patch result',merge:'Merge Patch result',example:'Public schema example'};
 const validator=createJsonSchemaUI({$,text,showError,download,input,isAvailable:()=>origin!==null,onExample(value){stage(value,'example');}});
 function clear(){
  origin=null;input.value='';validator.invalidate();$('#patch-schema-clear').disabled=true;
  text('#patch-schema-source','No result selected. Choose Use result for schema check after a successful patch action.');
 }
 function stage(value,source){
  if(!Object.hasOwn(labels,source)||typeof value!=='string'||value.length>SCHEMA_LIMITS.input)return false;
  origin=source;input.value=value;validator.invalidate();$('#patch-schema-clear').disabled=false;
  text('#patch-schema-source',`${labels[source]} · ${value.length.toLocaleString()} UTF-16 code units · complete result. Left and right inputs are unchanged. Select your schema, then choose Check against schema.`);
  revealWorkspace($('#jschema-input'));return true;
 }
 $('#patch-schema-clear').onclick=()=>{clear();revealWorkspace($('#patch-schema-source'));};
 clear();return {stage,invalidate(source){if(origin===source)clear();}};
}
