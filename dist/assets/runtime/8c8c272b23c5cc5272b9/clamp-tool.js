import {generateClamp,clampDefaults,evaluateClamp,cssNumber} from './clamp-core.js';
import {generateClampTokens} from './clamp-tokens-core.js';
import {CLAMP_TOKEN_CASE} from './clamp-token-cases.js';
import {DECISION_DATA} from './decision-guide-data.js';

export function initClampTool({$,text,showError,download}){
 const ids={start:'start',end:'end',minWidth:'min-width',maxWidth:'max-width',root:'root',inputUnit:'input-unit',outputUnit:'output-unit',widthUnit:'width-unit'};
 const fields=Object.fromEntries(Object.entries(ids).map(([key,id])=>[key,$('#clamp-'+id)]));
 const frame=$('#clamp-frame'),stage=$('#clamp-stage'),width=$('#clamp-preview-width'),slider=$('#clamp-width-slider'),previewRoot=$('#clamp-preview-root'),previewViewport=$('#clamp-preview-viewport'),choice=$('#clamp-preview-token');
 const batchCopy=$('[data-copy="clamp-tokens-output"]');
 let result=null,batch=null,loaded=false,previewTicket=0;
 const values=()=>Object.fromEntries(Object.entries(fields).map(([key,el])=>[key,el.value]));
 const singleCopies=()=>[$('[data-copy="clamp-output"]'),$('[data-copy="clamp-css"]')];
 const activeRule=()=>choice.value==='single'?result:batch?.tokens[Number(choice.value)]?.rule;
 function hidePreview(message,measurement){previewTicket++;frame.hidden=true;$('#clamp-preview-empty').hidden=false;text('#clamp-preview-empty',message);text('#clamp-measure',measurement);}
 function labels(){
  const container=fields.widthUnit.value==='cqw',reference=container?'container':'viewport';
  text('#clamp-small-legend','Smaller '+reference);text('#clamp-large-legend','Larger '+reference);
  for(const id of ['min','max'])text('#clamp-'+id+'-width-label',(container?'Container':'Viewport')+' width (px)');
  text('#clamp-check-width-label',container?'Container':'Viewport');
  text('#clamp-preview-width-label','Preview '+reference+' (px)');text('#clamp-preview-title',container?'A real query container':'A real CSS viewport');
  $('#clamp-viewport-wrap').hidden=!container;$('#clamp-container-note').hidden=!container;
  for(const unit of ['px','rem'])fields.outputUnit.querySelector(`option[value="${unit}"]`).textContent=`${unit} bounds + ${unit} and ${fields.widthUnit.value}`;
 }
 function clearSingle(){result=null;$('#clamp-output').value='';text('#clamp-css','');text('#clamp-status','');$('#clamp-check-rows').replaceChildren();singleCopies().forEach(button=>button.disabled=true);}
 function clearBatch(){
  batch=null;$('#clamp-tokens-output').value='';$('#clamp-tokens-rows').replaceChildren();$('#clamp-tokens-checks').hidden=true;
  text('#clamp-tokens-status','Generate tokens to see a validated set and its reference checks.');showError('#clamp-tokens-error',null);
  batchCopy.disabled=true;$('#clamp-tokens-download').disabled=true;$('#clamp-tokens-json').disabled=true;
  choice.replaceChildren();const option=document.createElement('option');option.value='single';option.textContent='Single font rule';choice.append(option);
 }
 function preview(){
  const current=activeRule(),ticket=++previewTicket;
  if(!current){hidePreview('Enter valid endpoints or generate a valid token set.','No valid rule');return;}
  if(!loaded)return;
  const value=width.valueAsNumber,container=current.widthUnit==='cqw',viewport=container?previewViewport.valueAsNumber:value;
  if(!Number.isInteger(value)||value<100||value>12000){hidePreview('Enter a whole preview width from 100 to 12,000 CSS px.','Invalid preview width');return;}
  if(!Number.isInteger(viewport)||viewport<100||viewport>12000){hidePreview('Enter a whole frame viewport width from 100 to 12,000 CSS px.','Invalid frame viewport');return;}
  if(container&&!CSS.supports('font-size','1cqw')){hidePreview('This browser does not support cqw. The generated CSS remains available; verify it in a browser with container query units.','cqw preview unavailable');return;}
  const actualRoot=previewRoot.value==='reference'?current.root:Number(previewRoot.value);
  const doc=frame.contentDocument,wrapper=doc.getElementById('query-container'),specimen=doc.getElementById('specimen');
  doc.documentElement.style.fontSize=actualRoot+'px';wrapper.style.containerType=container?'inline-size':'normal';wrapper.style.width=container?value+'px':'auto';specimen.style.fontSize=current.expression;
  frame.style.width=viewport+'px';frame.style.height='180px';frame.hidden=false;$('#clamp-preview-empty').hidden=true;
  const scale=Math.min(1,stage.clientWidth/viewport);frame.style.transform=`scale(${scale})`;stage.style.height=Math.max(110,180*scale)+'px';
  text('#clamp-measure','Measuring the current preview…');
  requestAnimationFrame(()=>requestAnimationFrame(()=>{
   if(ticket!==previewTicket||activeRule()!==current||frame.hidden)return;
   const measured=frame.contentWindow.getComputedStyle(specimen).fontSize;
   const identity=choice.value==='single'?'':` · ${batch.tokens[Number(choice.value)].property}`;
   text('#clamp-measure',`${measured} font · ${container?value+'px container · ':''}${frame.contentWindow.innerWidth}px viewport · ${actualRoot}px root${identity}`);
  }));
  text('#clamp-fit',`Shown at ${Math.round(scale*100)}% to fit this panel. CSS computes at ${viewport}px viewport${container?' and '+value+'px container (overflow is clipped)':''}; this visual scaling is not browser zoom.`);
  slider.max=String(Math.max(1600,current.maxWidth+400,value));slider.value=String(value);
 }
 function run(){
  clearSingle();showError('#clamp-error',null);labels();
  try{
   result=generateClamp(values());$('#clamp-output').value=result.expression;text('#clamp-css',result.css);
   const mid=(result.minWidth+result.maxWidth)/2,reference=result.widthUnit==='cqw'?'container':'viewport';
   text('#clamp-status',`${cssNumber(result.start)}px at ${result.minWidth}px, ${cssNumber((result.start+result.end)/2)}px at ${mid}px, ${cssNumber(result.end)}px at ${result.maxWidth}px; reference root ${result.root}px · ${reference} width.${result.slope===0?' Equal sizes stay constant.':result.slope<0?' Font size decreases as the reference width grows.':''}`);
   for(const w of [result.minWidth,mid,result.maxWidth]){
    const row=document.createElement('tr');for(const value of [w+'px',cssNumber(evaluateClamp(result,w))+'px']){const cell=document.createElement('td');cell.textContent=value;row.append(cell);}$('#clamp-check-rows').append(row);
   }
   singleCopies().forEach(button=>button.disabled=false);
  }catch(error){showError('#clamp-error',error);}
  preview();
 }
 function runBatch(){
  clearBatch();
  try{
   batch=generateClampTokens($('#clamp-tokens-input').value,values(),{prefix:$('#clamp-tokens-prefix').value});
   $('#clamp-tokens-output').value=batch.css;text('#clamp-tokens-status',batch.note);
   const first=batch.tokens[0].rule;
   for(const [id,w] of [['start',first.minWidth],['mid',(first.minWidth+first.maxWidth)/2],['end',first.maxWidth]])text('#clamp-tokens-'+id+'-label',w+'px width');
   for(const [index,token] of batch.tokens.entries()){
    const row=document.createElement('tr');for(const value of [token.property,...token.checks.map(point=>cssNumber(point.size)+'px')]){const cell=document.createElement('td');cell.textContent=value;row.append(cell);}$('#clamp-tokens-rows').append(row);
    const option=document.createElement('option');option.value=String(index);option.textContent=token.property;choice.append(option);
   }
   $('#clamp-tokens-checks').hidden=false;batchCopy.disabled=false;$('#clamp-tokens-download').disabled=false;$('#clamp-tokens-json').disabled=false;
  }catch(error){showError('#clamp-tokens-error',error);}
  preview();
 }
 function fill(next){for(const [key,el] of Object.entries(fields))el.value=next[key]??clampDefaults[key];clearBatch();previewRoot.value='reference';width.value=String((Number(next.minWidth)+Number(next.maxWidth))/2);run();}
 frame.addEventListener('load',()=>{loaded=true;preview();});
 frame.srcdoc='<!doctype html><html lang="en"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Fluid length preview</title><style>*{box-sizing:border-box}html{overflow:hidden}body{margin:0;color:#18263d;background:#fff;font-family:Inter,system-ui,sans-serif}#query-container{writing-mode:horizontal-tb}p{margin:0;padding:24px;line-height:1.35;overflow-wrap:anywhere}</style><div id="query-container"><p id="specimen">Small tools. Clear headspace.</p></div></html>';
 document.querySelectorAll('.clamp-workbench input,.clamp-workbench select,.clamp-workbench button').forEach(el=>el.disabled=false);
 $('#clamp-tokens-input').disabled=false;clearBatch();
 for(const [key,el] of Object.entries(fields))el.addEventListener(el.tagName==='SELECT'?'change':'input',()=>{if(!['start','end'].includes(key))clearBatch();run();});
 width.addEventListener('input',preview);slider.addEventListener('input',()=>{width.value=slider.value;preview();});previewRoot.addEventListener('change',preview);previewViewport.addEventListener('input',preview);choice.addEventListener('change',preview);
 for(const id of ['clamp-tokens-input','clamp-tokens-prefix'])$('#'+id).addEventListener('input',()=>{clearBatch();preview();});
 $('#clamp-tokens-run').onclick=runBatch;
 $('#clamp-tokens-example').onclick=()=>{fill(CLAMP_TOKEN_CASE.settings);$('#clamp-tokens-input').value=CLAMP_TOKEN_CASE.input;$('#clamp-tokens-prefix').value=CLAMP_TOKEN_CASE.prefix;previewViewport.value='1280';runBatch();choice.value='1';preview();};
 $('#clamp-tokens-download').onclick=()=>{if(batch)download(batch.css,'parsecove-fluid-tokens.css','text/css;charset=utf-8');};
 $('#clamp-tokens-json').onclick=()=>{if(batch)download(batch.json,'parsecove-fluid-tokens.json','application/json;charset=utf-8');};
 $('#clamp-reset').onclick=()=>fill(clampDefaults);
 document.querySelectorAll('[data-clamp-example]').forEach(button=>button.onclick=()=>fill({...clampDefaults,...({body:{start:'16',end:'24',minWidth:'320',maxWidth:'1280'},heading:{start:'24',end:'48'},decreasing:{start:'32',end:'16'}}[button.dataset.clampExample])}));
 new ResizeObserver(preview).observe(stage);
 if(new URLSearchParams(location.search).get('example')==='guide-fluid')fill(DECISION_DATA.fluid.values);else run();
}
