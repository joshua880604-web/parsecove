import {sharePayload} from './share-core.js';

export function initSharing(){
 const dialog=document.querySelector('#share-dialog'),trigger=document.querySelector('.share-trigger');
 if(!dialog||!trigger)return;
 const page=JSON.parse(document.querySelector('#share-page-data').textContent),$=selector=>dialog.querySelector(selector);
 const choice=$('#share-example'),url=$('#share-url'),markdown=$('#share-markdown'),status=$('#share-status'),native=$('#share-native');
 let revision=0,busy=false;
 function update(){
  const data=sharePayload(page,choice.value);url.value=data.url;markdown.value=data.markdown;status.textContent='';return data;
 }
 function setBusy(value){busy=value;native.disabled=value;choice.disabled=value;$('#share-copy-link').disabled=value;$('#share-copy-markdown').disabled=value;}
 trigger.disabled=false;
 trigger.addEventListener('click',()=>{
  revision++;setBusy(false);choice.value='';$('#share-example-field').hidden=!page.examples.length;
  native.hidden=typeof navigator.share!=='function';update();
  dialog.querySelector('.share-preview').open=false;
  dialog.showModal();document.body.classList.add('share-open');$('#share-copy-link').focus();
 });
 function closed(){
  if(dialog.open||!document.body.classList.contains('share-open'))return;
  revision++;setBusy(false);document.body.classList.remove('share-open');trigger.focus();
 }
 function close(){dialog.close();closed();}
 $('#share-close').addEventListener('click',close);
 dialog.addEventListener('cancel',event=>{event.preventDefault();close();});
 dialog.addEventListener('close',closed);
 dialog.addEventListener('keydown',event=>{
  if(event.key!=='Tab'||event.ctrlKey||event.altKey||event.metaKey)return;
  const items=[...dialog.querySelectorAll('button:not([disabled]),a[href],textarea,select:not([disabled]),summary')].filter(el=>{
   if(!el.getClientRects().length||el.closest('[hidden]'))return false;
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
