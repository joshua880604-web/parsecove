import {sharePayload,citationPayload,shareDestinations} from './share-core.js';
import {embedCode,embedExample} from './embed-core.js';
import {pageExport} from './share-export-core.js';

export function initSharing(){
 const dialog=document.querySelector('#share-dialog'),trigger=document.querySelector('.share-trigger');
 if(!dialog||!trigger||trigger.dataset.sharingReady==='true')return;
 const page=JSON.parse(document.querySelector('#share-page-data').textContent),$=selector=>dialog.querySelector(selector);
 const choice=$('#share-example'),url=$('#share-url'),citation=$('#share-markdown'),status=$('#share-status'),native=$('#share-native');
 const tabs=[...dialog.querySelectorAll('[role="tab"]')],feedback=new Map();
 let revision=0,busy=false,returnFocus=trigger;
 function resetFeedback(){
  for(const [button,timer] of feedback){clearTimeout(timer);button.textContent=button.dataset.copyLabel;delete button.dataset.copied;}
  feedback.clear();
 }
 function changed(){revision++;resetFeedback();status.textContent='';}
 function update(){
  changed();const data=sharePayload(page,choice.value);url.value=data.url;
  const destinations=shareDestinations(page,choice.value);
  dialog.querySelectorAll('[data-share-destination]').forEach(link=>link.href=destinations[link.dataset.shareDestination]);
  return data;
 }
 function updateCitation(){
  changed();const format=$('#share-cite-format').value;
  citation.value=citationPayload(page,format);
  const label={markdown:'Markdown link',html:'HTML link',text:'Plain text reference'}[format];
  $('#share-cite-label').textContent=label;
  $('#share-copy-markdown').textContent=format==='markdown'?'Copy Markdown':format==='html'?'Copy HTML link':'Copy reference';
 }
 function updateExport(){
  changed();const result=pageExport(page,$('#share-export-format').value);
  $('#share-export-text').value=result.text;
  $('#share-export-filename').textContent=result.filename;
  $('#share-export-download').textContent=$('#share-export-format').value==='markdown'?'Download .md':'Download .txt';
  $('#share-export-cover').href=result.coverPath;$('#share-export-cover').download=result.coverFilename;
  return result;
 }
 function setBusy(value){
  busy=value;
  dialog.querySelectorAll('select,input[type="checkbox"],.share-tabs button,#share-native,#share-copy-link,#share-copy-markdown,#embed-copy,#embed-preview,#embed-download,#share-export-download,#share-export-copy').forEach(el=>el.disabled=value);
  dialog.querySelectorAll('[data-share-destination]').forEach(link=>{link.setAttribute('aria-disabled',String(value));link.tabIndex=value?-1:0;});
 }
 function cleanPreview(){
  if(!page.embed)return;
  $('#embed-preview-slot').replaceChildren();$('#embed-preview-slot').hidden=true;
  $('#embed-preview').textContent='Show live preview';$('#embed-preview').setAttribute('aria-expanded','false');
 }
 function updateEmbed(){
  if(!page.embed)return;
  changed();const result=embedCode(page,{width:$('#embed-width').value,height:Number($('#embed-height').value),credit:$('#embed-credit').checked,theme:$('#embed-theme').value});
  $('#embed-code').value=result.code;
  $('#embed-theme-note').hidden=result.theme!=='auto';
  const frame=$('#embed-preview-slot iframe');if(frame){frame.width=result.width;frame.height=String(result.height);frame.style.cssText=result.style;if(frame.getAttribute('src')!==result.src)frame.src=result.src;}
  return result;
 }
 function selectTab(name,focus=false){
  changed();
  for(const tab of tabs){
   const active=tab.id==='share-tab-'+name;tab.setAttribute('aria-selected',String(active));tab.tabIndex=active?0:-1;
   document.getElementById(tab.getAttribute('aria-controls')).hidden=!active;
  }
  dialog.setAttribute('aria-describedby',{share:'share-privacy',embed:'embed-intro',cite:'cite-intro',export:'export-intro'}[name]);
  $('.share-dialog-content').scrollTop=0;
  if(name==='embed')updateEmbed();else cleanPreview();
  if(name==='cite')updateCitation();
  if(name==='export')updateExport();
  if(focus)$('#share-tab-'+name).focus();
 }
 trigger.dataset.sharingReady='true';trigger.disabled=false;
 function openSharing(name,opener){
  returnFocus=opener;
  changed();setBusy(false);choice.value='';$('#share-example-field').hidden=!page.examples.length;
  native.hidden=typeof navigator.share!=='function';update();$('#share-cite-format').value='markdown';updateCitation();
  $('#share-export-format').value='markdown';updateExport();
  if(page.embed){$('#embed-width').value='responsive';$('#embed-height').value='680';$('#embed-credit').checked=true;$('#embed-theme').value='light';}
  selectTab(name);dialog.querySelector('.share-preview').open=false;
  dialog.showModal();document.body.classList.add('share-open');$(name==='embed'?'#share-tab-embed':'#share-copy-link').focus();
 }
 trigger.addEventListener('click',()=>openSharing('share',trigger));
 if(page.embed)document.querySelectorAll('[data-open-embed]').forEach(button=>{
  button.disabled=false;button.addEventListener('click',()=>openSharing('embed',button));
 });
 function closed(){
  if(dialog.open||!document.body.classList.contains('share-open'))return;
  changed();setBusy(false);cleanPreview();document.body.classList.remove('share-open');returnFocus.focus();
 }
 function close(){dialog.close();closed();}
 $('#share-close').addEventListener('click',close);
 dialog.addEventListener('cancel',event=>{event.preventDefault();close();});dialog.addEventListener('close',closed);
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
 for(const tab of tabs)tab.addEventListener('click',()=>selectTab(tab.id.replace('share-tab-','')));
 $('.share-tabs').addEventListener('keydown',event=>{
  if(!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;
  event.preventDefault();const current=tabs.indexOf(event.target);
  const next=event.key==='Home'?0:event.key==='End'?tabs.length-1:(current+(event.key==='ArrowRight'?1:-1)+tabs.length)%tabs.length;
  selectTab(tabs[next].id.replace('share-tab-',''),true);
 });
 choice.addEventListener('change',update);$('#share-cite-format').addEventListener('change',updateCitation);
 $('#share-export-format').addEventListener('change',updateExport);
 async function copy(field,label,button){
  if(busy)return;const ticket=revision,value=field.value;
  try{
   await navigator.clipboard.writeText(value);
   if(ticket!==revision||!dialog.open||field.value!==value)return;
   status.textContent=label+' copied.';
   if(feedback.has(button))clearTimeout(feedback.get(button));else button.dataset.copyLabel=button.textContent;
   button.textContent='Copied';button.dataset.copied='true';
   feedback.set(button,setTimeout(()=>{button.textContent=button.dataset.copyLabel;delete button.dataset.copied;feedback.delete(button);},2000));
  }catch{
   if(ticket===revision&&dialog.open&&field.value===value){field.focus();field.select();status.textContent='Clipboard unavailable. The '+label.toLowerCase()+' is selected; copy it manually.';}
  }
 }
 $('#share-copy-link').addEventListener('click',event=>copy(url,'Link',event.currentTarget));
 $('#share-copy-markdown').addEventListener('click',event=>copy(citation,$('#share-cite-format').value==='markdown'?'Markdown link':$('#share-cite-format').value==='html'?'HTML link':'Reference',event.currentTarget));
 $('#share-export-copy').addEventListener('click',event=>copy($('#share-export-text'),'Export text',event.currentTarget));
 $('#share-export-download').addEventListener('click',()=>{
  if(busy)return;const result=updateExport();let objectURL,link;
  try{
   objectURL=URL.createObjectURL(new Blob([result.text],{type:result.mime}));
   link=document.createElement('a');link.href=objectURL;link.download=result.filename;link.hidden=true;dialog.append(link);link.click();
   status.textContent='Download requested: '+result.filename;
  }catch{status.textContent='Download unavailable. Copy the export text instead.';}
  finally{link?.remove();if(objectURL)setTimeout(()=>URL.revokeObjectURL(objectURL),1000);}
 });
 dialog.querySelectorAll('[data-share-destination]').forEach(link=>link.addEventListener('click',event=>{if(busy)event.preventDefault();}));
 if(page.embed){
  for(const id of ['#embed-width','#embed-height','#embed-credit','#embed-theme'])$(id).addEventListener('change',updateEmbed);
  $('#embed-copy').addEventListener('click',event=>copy($('#embed-code'),'Embed code',event.currentTarget));
  $('#embed-download').addEventListener('click',()=>{
   if(busy)return;
   const result=embedExample(page,{width:$('#embed-width').value,height:Number($('#embed-height').value),credit:$('#embed-credit').checked,theme:$('#embed-theme').value});
   changed();let objectURL,link;
   try{
    objectURL=URL.createObjectURL(new Blob([result.text],{type:result.mime}));
    link=document.createElement('a');link.href=objectURL;link.download=result.filename;link.hidden=true;dialog.append(link);link.click();
    status.textContent='Download requested: '+result.filename;
   }catch{status.textContent='Download unavailable. Copy the embed code instead.';}
   finally{link?.remove();if(objectURL)setTimeout(()=>URL.revokeObjectURL(objectURL),1000);}
  });
  $('#embed-preview').addEventListener('click',()=>{
   if($('#embed-preview-slot iframe')){cleanPreview();return;}
   const result=updateEmbed(),frame=document.createElement('iframe');
   frame.title=result.title+' preview';frame.width=result.width;frame.height=String(result.height);frame.style.cssText=result.style;
   frame.setAttribute('allow','clipboard-write');frame.setAttribute('sandbox','allow-scripts allow-same-origin');frame.referrerPolicy='no-referrer';
   frame.addEventListener('load',()=>{if(!frame.isConnected)return;try{frame.contentDocument.addEventListener('keydown',event=>{if(event.key==='Escape'){event.preventDefault();close();}});}catch{}});
   frame.src=result.src;$('#embed-preview-slot').hidden=false;$('#embed-preview-slot').append(frame);
   $('#embed-preview').textContent='Hide live preview';$('#embed-preview').setAttribute('aria-expanded','true');
  });
 }
 native.addEventListener('click',async()=>{
  if(busy||typeof navigator.share!=='function')return;
  const data=sharePayload(page,choice.value),ticket=revision;resetFeedback();setBusy(true);status.textContent='Opening device sharing…';
  try{
   await navigator.share({title:data.title,text:data.text,url:data.url});
   if(ticket===revision&&dialog.open)status.textContent='Handed to your device’s share dialog.';
  }catch(error){
   if(ticket===revision&&dialog.open)status.textContent=error?.name==='AbortError'?'Sharing cancelled. You can still copy the link.':'Could not open device sharing. Copy the link instead.';
  }finally{if(ticket===revision&&dialog.open)setBusy(false);}
 });
}
