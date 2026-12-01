import {generateClamp,clampDefaults,evaluateClamp,cssNumber} from './clamp-core.js';
import {DECISION_DATA} from './decision-guide-data.js';
export function initClampTool({$,text,showError}){
 const ids={start:'start',end:'end',minWidth:'min-width',maxWidth:'max-width',root:'root',inputUnit:'input-unit',outputUnit:'output-unit'};
 const fields=Object.fromEntries(Object.entries(ids).map(([key,id])=>[key,$('#clamp-'+id)]));
 const frame=$('#clamp-frame'),stage=$('#clamp-stage'),width=$('#clamp-preview-width'),slider=$('#clamp-width-slider'),previewRoot=$('#clamp-preview-root');
 let result=null,loaded=false,previewTicket=0;
 function clear(){previewTicket++;result=null;$('#clamp-output').value='';text('#clamp-css','');text('#clamp-status','');$('#clamp-check-rows').replaceChildren();frame.hidden=true;$('#clamp-preview-empty').hidden=false;text('#clamp-preview-empty','Enter valid endpoints to preview the generated rule.');text('#clamp-measure','No valid rule');document.querySelectorAll('.clamp-workbench [data-copy]').forEach(b=>b.disabled=true);}
 function preview(){
  const ticket=++previewTicket;
  if(!result||!loaded)return;
  const value=width.valueAsNumber;
  if(!Number.isInteger(value)||value<100||value>12000){frame.hidden=true;$('#clamp-preview-empty').hidden=false;text('#clamp-preview-empty','Enter a whole preview width from 100 to 12,000 CSS px.');text('#clamp-measure','Invalid preview width');return;}
  const actualRoot=previewRoot.value==='reference'?result.root:Number(previewRoot.value);
  const doc=frame.contentDocument;doc.documentElement.style.fontSize=actualRoot+'px';
  doc.getElementById('specimen').style.fontSize=result.expression;
  frame.style.width=value+'px';frame.style.height='180px';frame.hidden=false;$('#clamp-preview-empty').hidden=true;
  const scale=Math.min(1,stage.clientWidth/value);frame.style.transform=`scale(${scale})`;stage.style.height=Math.max(110,180*scale)+'px';
  text('#clamp-measure','Measuring the current preview…');
  requestAnimationFrame(()=>requestAnimationFrame(()=>{
   if(ticket!==previewTicket||!result||frame.hidden)return;
   const measured=frame.contentWindow.getComputedStyle(doc.getElementById('specimen')).fontSize;
   text('#clamp-measure',`${measured} font · ${frame.contentWindow.innerWidth}px viewport · ${actualRoot}px root`);
  }));
  text('#clamp-fit',`Shown at ${Math.round(scale*100)}% to fit this panel. CSS computes at ${value}px wide; this visual scaling is not browser zoom.`);
  slider.max=String(Math.max(1600,result.maxWidth+400,value));slider.value=String(value);
 }
 function run(){
  clear();showError('#clamp-error',null);
  try{
   result=generateClamp(Object.fromEntries(Object.entries(fields).map(([key,el])=>[key,el.value])));
   $('#clamp-output').value=result.expression;text('#clamp-css',result.css);
   const mid=(result.minWidth+result.maxWidth)/2;
   text('#clamp-status',`${cssNumber(result.start)}px at ${result.minWidth}px, ${cssNumber((result.start+result.end)/2)}px at ${mid}px, ${cssNumber(result.end)}px at ${result.maxWidth}px; reference root ${result.root}px.${result.slope===0?' Equal sizes stay constant.':result.slope<0?' Font size decreases as the viewport grows.':''}`);
   for(const w of [result.minWidth,mid,result.maxWidth]){
    const row=document.createElement('tr');for(const value of [w+'px',cssNumber(evaluateClamp(result,w))+'px']){const cell=document.createElement('td');cell.textContent=value;row.append(cell);}$('#clamp-check-rows').append(row);
   }
   document.querySelectorAll('.clamp-workbench [data-copy]').forEach(b=>b.disabled=false);preview();
  }catch(e){showError('#clamp-error',e);}
 }
 function fill(values){for(const [key,el] of Object.entries(fields))el.value=values[key];previewRoot.value='reference';width.value=String((Number(values.minWidth)+Number(values.maxWidth))/2);run();}
 frame.addEventListener('load',()=>{loaded=true;preview();});
 frame.srcdoc='<!doctype html><html lang="en"><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Fluid text preview</title><style>*{box-sizing:border-box}html{overflow:hidden}body{margin:0;padding:24px;color:#18263d;background:#fff;font-family:Inter,system-ui,sans-serif}p{margin:0;line-height:1.35;overflow-wrap:anywhere}</style><p id="specimen">Small tools. Clear headspace.</p></html>';
 document.querySelectorAll('.clamp-workbench input,.clamp-workbench select,.clamp-workbench button').forEach(el=>el.disabled=false);
 for(const el of Object.values(fields))el.addEventListener(el.tagName==='SELECT'?'change':'input',run);
 width.addEventListener('input',preview);slider.addEventListener('input',()=>{width.value=slider.value;preview();});previewRoot.addEventListener('change',preview);
 $('#clamp-reset').onclick=()=>fill(clampDefaults);
 document.querySelectorAll('[data-clamp-example]').forEach(b=>b.onclick=()=>fill({...clampDefaults,...({body:{start:'16',end:'24',minWidth:'320',maxWidth:'1280'},heading:{start:'24',end:'48'},decreasing:{start:'32',end:'16'}}[b.dataset.clampExample])}));
 new ResizeObserver(preview).observe(stage);
 if(new URLSearchParams(location.search).get('example')==='guide-fluid')fill(DECISION_DATA.fluid.values);else run();
}
