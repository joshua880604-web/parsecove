import {sharePayload} from './share-core.js';
import {embedCode} from './embed-core.js';

export function initSharing(){
 const dialog=document.querySelector('#share-dialog'),trigger=document.querySelector('.share-trigger');
 if(!dialog||!trigger||trigger.dataset.sharingReady==='true')return;
 const page=JSON.parse(document.querySelector('#share-page-data').textContent),$=selector=>dialog.querySelector(selector);
 const choice=$('#share-example'),url=$('#share-url'),markdown=$('#share-markdown'),status=$('#share-status'),native=$('#share-native');
 let revision=0,busy=false;
 function update(){
  const data=sharePayload(page,choice.value);url.value=data.url;markdown.value=data.markdown;status.textContent='';return data;
 }
 function setBusy(value){busy=value;native.disabled=value;choice.disabled=value;$('#share-copy-link').disabled=value;$('#share-copy-markdown').disabled=value;dialog.querySelectorAll('.share-tabs button,#embed-copy,#embed-preview').forEach(button=>button.disabled=value);}
 function cleanPreview(){if(page.embed)$('#embed-preview-slot').replaceChildren();}
 function updateEmbed(){
  if(!page.embed)return;
  const result=embedCode(page,{width:$('#embed-width').value,height:Number($('#embed-height').value),credit:$('#embed-credit').checked});
  $('#embed-code').value=result.code;status.textContent='';
  const frame=$('#embed-preview-slot iframe');if(frame){frame.width=result.width;frame.height=String(result.height);frame.style.cssText=result.style;}
  return result;
 }
 function selectTab(name,focus=false){
  if(!page.embed)return;
  for(const tab of ['share','embed']){const active=tab===name;$('#share-tab-'+tab).setAttribute('aria-selected',String(active));$('#share-tab-'+tab).tabIndex=active?0:-1;}
  dialog.setAttribute('aria-describedby',name==='embed'?'embed-intro':'share-privacy');
  $('#share-panel').hidden=name!=='share';$('#share-embed-panel').hidden=name!=='embed';status.textContent='';
  if(name==='embed')updateEmbed();else cleanPreview();
  if(focus)$('#share-tab-'+name).focus();
 }
 trigger.dataset.sharingReady='true';trigger.disabled=false;
 trigger.addEventListener('click',()=>{
  revision++;setBusy(false);choice.value='';$('#share-example-field').hidden=!page.examples.length;
  native.hidden=typeof navigator.share!=='function';update();
  if(page.embed){$('#embed-width').value='responsive';$('#embed-height').value='680';$('#embed-credit').checked=true;selectTab('share');}
  dialog.querySelector('.share-preview').open=false;
  dialog.showModal();document.body.classList.add('share-open');$('#share-copy-link').focus();
 });
 function closed(){
  if(dialog.open||!document.body.classList.contains('share-open'))return;
  revision++;setBusy(false);cleanPreview();document.body.classList.remove('share-open');trigger.focus();
 }
 function close(){dialog.close();closed();}
 $('#share-close').addEventListener('click',close);
 dialog.addEventListener('cancel',event=>{event.preventDefault();close();});
 dialog.addEventListener('close',closed);
 dialog.addEventListener('keydown',event=>{
  if(event.key!=='Tab'||event.ctrlKey||event.altKey||event.metaKey)return;
  const items=[...dialog.querySelectorAll('button:not([disabled]),a[href],input:not([disabled]),textarea,select:not([disabled]),summary,iframe')].filter(el=>{
   if(el.tabIndex<0||!el.getClientRects().length||el.closest('[hidden]'))return false;
   const collapsed=el.closest('details:not([open])');return !collapsed||collapsed.querySelector('summary').contains(el);
  });
  const first=items[0],last=items.at(-1);
  if(document.activeElement===dialog){event.preventDefault();(event.shiftKey?last:first).focus();}
  else if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus();}
  else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus();}
 });
 dialog.addEventListener('click',event=>{
  if(event.target!==dialog)return;
  const box=dialog.getBoundingClientRect();if(event.clientX<box.left||event.clientX>box.right||event.clientY<box.top||event.clientY>box.bottom)close();
 });
 choice.addEventListener('change',update);
 async function copy(field,label){
  if(busy)return;const ticket=revision;
  try{await navigator.clipboard.writeText(field.value);if(ticket===revision&&dialog.open)status.textContent=label+' copied.';}
  catch{if(ticket===revision&&dialog.open){field.focus();field.select();status.textContent='Clipboard unavailable. The '+label.toLowerCase()+' is selected; copy it manually.';}}
 }
 $('#share-copy-link').addEventListener('click',()=>copy(url,'Link'));
 $('#share-copy-markdown').addEventListener('click',()=>copy(markdown,'Markdown link'));
 if(page.embed){
  $('#share-tab-share').addEventListener('click',()=>selectTab('share'));
  $('#share-tab-embed').addEventListener('click',()=>selectTab('embed'));
  $('.share-tabs').addEventListener('keydown',event=>{
   if(!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;
   event.preventDefault();selectTab(event.key==='Home'?'share':event.key==='End'?'embed':event.target.id==='share-tab-share'?'embed':'share',true);
  });
  for(const id of ['#embed-width','#embed-height','#embed-credit'])$(id).addEventListener('change',updateEmbed);
  $('#embed-copy').addEventListener('click',()=>copy($('#embed-code'),'Embed code'));
  $('#embed-preview').addEventListener('click',()=>{
   const result=updateEmbed();cleanPreview();const frame=document.createElement('iframe');
   frame.title=result.title+' preview';frame.width=result.width;frame.height=String(result.height);frame.style.cssText=result.style;
   frame.setAttribute('allow','clipboard-write');frame.setAttribute('sandbox','allow-scripts allow-same-origin');frame.referrerPolicy='no-referrer';
   frame.addEventListener('load',()=>{if(!frame.isConnected)return;try{frame.contentDocument.addEventListener('keydown',event=>{if(event.key==='Escape'){event.preventDefault();close();}});}catch{}});
   frame.src=result.path;$('#embed-preview-slot').append(frame);
  });
 }
 native.addEventListener('click',async()=>{
  if(busy||typeof navigator.share!=='function')return;
  const data=sharePayload(page,choice.value),ticket=revision;setBusy(true);status.textContent='Opening device sharing…';
  try{
   await navigator.share({title:data.title,text:data.text,url:data.url});
   if(ticket===revision&&dialog.open)status.textContent='Handed to your device’s share dialog.';
  }catch(error){
   if(ticket===revision&&dialog.open)status.textContent=error?.name==='AbortError'?'Sharing cancelled. You can still copy the link.':'Could not open device sharing. Copy the link instead.';
  }finally{if(ticket===revision&&dialog.open)setBusy(false);}
 });
}
