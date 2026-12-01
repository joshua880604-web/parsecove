import {DECISION_DATA} from './decision-guide-data.js';

export async function initDecisionGuide(page){
 const $=selector=>document.querySelector(selector),text=(selector,value)=>$(selector).textContent=value;
 if(page==='guides/css-clamp-fluid-typography'){
  const {generateClamp,evaluateClamp,cssNumber}=await import('./clamp-core.js');
  const result=generateClamp(DECISION_DATA.fluid.values),frame=$('#fluid-measure-frame');let loaded=false,measureTicket=0;
  const x=width=>20+(width-320)/1280*560,y=size=>244-size*7;
  function run(){
   const ticket=++measureTicket;
   $('#decision-error').hidden=true;
   try{
    const width=Number($('#fluid-width').value),root=Number($('#fluid-root-size').value);
    if(!Number.isInteger(width)||width<320||width>1600||![16,20].includes(root))throw Error('Choose a whole viewport from 320 to 1600px and one of the listed roots.');
    const value=evaluateClamp(result,width,root),preferred=result.intercept*root/result.root+result.slope*width;
    $('#fluid-live').hidden=false;
    text('#fluid-summary',`At ${width}px and a ${root}px root: preferred ${cssNumber(preferred)}px; bounded size ${cssNumber(value)}px.`);
    $('#fluid-width-range').value=String(width);
    const points=[];for(let w=320;w<=1600;w+=20)points.push((w===320?'M':'L')+x(w).toFixed(2)+' '+y(evaluateClamp(result,w,root)).toFixed(2));
    $('#fluid-curve').setAttribute('d',points.join(' '));$('#fluid-dot').setAttribute('cx',x(width));$('#fluid-dot').setAttribute('cy',y(value));
    text('#fluid-plot-title',`Fixed CSS at a ${root}px root. The selected ${width}px viewport gives a ${cssNumber(value)}px font size.`);
    $('#fluid-sample').style.fontSize=value+'px';
    if(loaded){
     try{
      frame.style.width=width+'px';frame.contentDocument.documentElement.style.fontSize=root+'px';
      const specimen=frame.contentDocument.getElementById('specimen');specimen.style.fontSize=result.expression;
      text('#fluid-browser','Measuring the fixed rule in the browser…');
      requestAnimationFrame(()=>requestAnimationFrame(()=>{
       if(ticket!==measureTicket||$('#fluid-live').hidden)return;
       const measured=frame.contentWindow.getComputedStyle(specimen).fontSize;
       text('#fluid-browser',`Browser computed ${measured} in the ${frame.contentWindow.innerWidth}px example viewport.`);
       if(Number.isFinite(parseFloat(measured)))$('#fluid-sample').style.fontSize=measured;
      }));
     }catch{text('#fluid-browser','The browser measurement is unavailable here. The reference calculation remains visible.');}
    }
   }catch(error){$('#fluid-live').hidden=true;text('#decision-error',error.message);$('#decision-error').hidden=false;}
  }
  frame.addEventListener('load',()=>{loaded=true;run();});
  frame.srcdoc='<!doctype html><html lang="en"><meta charset="utf-8"><title>Font rule measurement</title><style>html{overflow:hidden}body,p{margin:0}</style><p id="specimen">Measured type</p></html>';
  $('#fluid-width').disabled=false;$('#fluid-root-size').disabled=false;$('#fluid-width-range').disabled=false;
  $('#fluid-width').addEventListener('input',run);$('#fluid-root-size').addEventListener('change',run);
  $('#fluid-width-range').addEventListener('input',()=>{$('#fluid-width').value=$('#fluid-width-range').value;run();});run();
 }else if(page==='guides/compare-json-files'){
  const {compareJson}=await import('./json-document.js');let revision=0;
  function run(){
   revision++;$('#decision-copy-report').disabled=true;$('#decision-report').value='';$('#decision-rows').replaceChildren();
   $('#decision-error').hidden=true;text('#decision-copy-status','');
   const sample=DECISION_DATA.compare.find(c=>c.id===$('#decision-case').value);
   try{
    if(!sample)throw Error('Choose a listed public example.');
    $('#decision-left').value=sample.left;$('#decision-right').value=sample.right;
    $('#decision-open-tool').href='/json-compare/?example=guide-'+sample.id;
    const report=compareJson(sample.left,sample.right);
    $('#decision-comparison').hidden=false;
    text('#decision-summary',report.equal?(report.textIdentical?'Same values and identical source text.':'Same JSON values under this policy; source text differs.'):`${report.differences.length} differences in this complete public example.`);
    for(const d of report.differences){
     const row=document.createElement('tr'),path=document.createElement('td'),code=document.createElement('code'),change=document.createElement('td');
     code.textContent=d.path===''?'(root)':d.path;path.append(code);change.textContent=d.change;row.append(path,change);$('#decision-rows').append(row);
    }
    text('#decision-note',sample.note);$('#decision-report').value=JSON.stringify(report,null,2);$('#decision-copy-report').disabled=false;
   }catch(error){$('#decision-comparison').hidden=true;text('#decision-error',error.message);$('#decision-error').hidden=false;}
  }
  $('#decision-case').disabled=false;$('#decision-case').addEventListener('change',run);
  $('#decision-copy-report').addEventListener('click',async()=>{
   const value=$('#decision-report').value,ticket=revision;if(!value)return;
   try{await navigator.clipboard.writeText(value);if(ticket===revision)text('#decision-copy-status','Report copied.');}
   catch{if(ticket===revision){$('#decision-report').focus();$('#decision-report').select();text('#decision-copy-status','Clipboard unavailable. The report is selected; copy it manually.');}}
  });run();
 }
}
