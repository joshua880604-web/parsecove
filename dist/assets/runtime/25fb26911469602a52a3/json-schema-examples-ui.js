import {EXAMPLES} from './json-schema-examples.js';
import {revealWorkspace} from './workspace-navigation.js';

export function createSchemaExamplesUI({$,text,onLoad}){
 const root=$('#jschema-examples'),select=$('#jschema-case-select');
 function selected(){return EXAMPLES.find(example=>example.id===select.value);}
 function preview(){
  const example=selected();
  for(const panel of root.querySelectorAll('[data-schema-example-panel]'))panel.hidden=panel.dataset.schemaExamplePanel!==example?.id;
  text('#jschema-case-settings',example?`Preview only; current sources and verdict are unchanged. Loading this example selects Auto dialect and ${example.options.formats?'enables':'disables'} supported string-format assertions.`:'Choose a public example.');
 }
 function fromHash(scroll=false){
  let id;try{id=decodeURIComponent(location.hash.slice(1));}catch{return;}
  const example=EXAMPLES.find(item=>'jschema-case-'+item.id===id);
  if(!example&&id!=='jschema-examples')return;
  if(example)select.value=example.id;
  root.open=true;preview();
  for(let parent=root.parentElement;parent;parent=parent.parentElement)if(parent.tagName==='DETAILS')parent.open=true;
  if(scroll)revealWorkspace(example?$('#jschema-case-'+example.id):root.querySelector('summary'));
 }
 select.onchange=preview;select.disabled=false;
 for(const variant of ['invalid','valid'])$('#jschema-case-'+variant).onclick=()=>{
  const example=selected();if(!example)return;
  if(onLoad(example[variant],example.schema,example.options)){
   text('#jschema-case-settings',`Loaded the ${variant==='valid'?'passing':'failing'} public ${example.title} example. The current check determines the actual result; the expected outcome is shown separately.`);
   revealWorkspace($('#jschema-status'));
  }
 };
 window.addEventListener('hashchange',()=>fromHash(true));
 preview();fromHash();return {setBusy(state){for(const variant of ['invalid','valid'])$('#jschema-case-'+variant).disabled=state;}};
}
