// Feedback works independently of tool initialization and never reads tool state.
const dialog=document.getElementById('feedback-dialog');
const triggers=document.querySelectorAll('[data-feedback-open]');
if(dialog&&typeof dialog.showModal==='function'){
 let opener,copyRevision=0;
 const copyButtons=[...dialog.querySelectorAll('.feedback-copy')];
 const copyStatus=dialog.querySelector('#feedback-copy-status');
 const template=dialog.querySelector('#feedback-template');
 const copyDetails=dialog.querySelector('#feedback-copy-details');
 const types=[...dialog.querySelectorAll('[data-feedback-kind]')];
 const data=JSON.parse(document.getElementById('feedback-page-data').textContent);
 function resetCopy(){copyRevision++;copyStatus.textContent='';for(const button of copyButtons)button.disabled=false;}
 function selectKind(kind){
  const selected=data[kind];if(!selected)return;
  resetCopy();
  for(const button of types)button.setAttribute('aria-pressed',String(button.dataset.feedbackKind===kind));
  dialog.querySelector('#feedback-email-draft').href=selected.email;
  dialog.querySelector('.feedback-gmail').href=selected.gmail;
  template.value=selected.template;
  dialog.querySelector('#feedback-kind-note').textContent=selected.note;
 }
 for(const button of types){button.disabled=false;button.addEventListener('click',()=>selectKind(button.dataset.feedbackKind));}
 for(const button of copyButtons){
  button.hidden=false;
  button.addEventListener('click',async()=>{
   const revision=++copyRevision,isTemplate=button.id==='feedback-copy-template';
   const value=isTemplate?template.value:dialog.querySelector('#feedback-email').textContent.trim();
   copyStatus.textContent='';for(const item of copyButtons)item.disabled=true;
   try{
    if(typeof navigator.clipboard?.writeText!=='function')throw Error('Clipboard unavailable');
    await navigator.clipboard.writeText(value);
    if(revision===copyRevision&&dialog.open)copyStatus.textContent=isTemplate?'Feedback template copied. Paste it into your email app, then add your message.':'Email address copied.';
   }catch{
    if(revision===copyRevision&&dialog.open){
     copyStatus.textContent=isTemplate?'Clipboard unavailable. The template is selected; copy it manually.':'Clipboard unavailable. Select and copy the email address above.';
     if(isTemplate){copyDetails.open=true;template.focus();template.select();}
    }
   }finally{
    if(revision===copyRevision)for(const item of copyButtons)item.disabled=false;
   }
  });
 }
 for(const trigger of triggers){
  trigger.setAttribute('aria-haspopup','dialog');
  trigger.setAttribute('aria-controls','feedback-dialog');
  trigger.addEventListener('click',event=>{
   if(event.defaultPrevented||event.button!==0||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;
   try{
    dialog.showModal();
   }catch{return;} // Keep the ordinary email link usable if the dialog cannot open.
   event.preventDefault();
   selectKind('bug');copyDetails.open=false;
   opener=trigger;
   document.body.classList.add('feedback-open');
   dialog.querySelector('[data-feedback-kind="bug"]').focus({preventScroll:true});
  });
 }
 function closed(){
  if(dialog.open||!document.body.classList.contains('feedback-open'))return;
  document.body.classList.remove('feedback-open');
  resetCopy();
  if(opener?.isConnected)opener.focus({preventScroll:true});
 }
 function close(){dialog.close();closed();}
 document.getElementById('feedback-close').addEventListener('click',close);
 dialog.addEventListener('cancel',event=>{event.preventDefault();close();});
 dialog.addEventListener('keydown',event=>{
  if(event.key!=='Tab'||event.ctrlKey||event.metaKey||event.altKey)return;
  const items=[...dialog.querySelectorAll('button:not([disabled]),a[href],summary,textarea')].filter(el=>{
   if(el.tabIndex<0||!el.getClientRects().length)return false;
   const collapsed=el.closest('details:not([open])');return !collapsed||collapsed.querySelector('summary').contains(el);
  });
  const first=items[0],last=items.at(-1);
  if(document.activeElement===dialog){event.preventDefault();(event.shiftKey?last:first).focus();}
  else if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus();}
  else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus();}
 });
 dialog.addEventListener('click',event=>{
  if(event.target!==dialog)return;
  const box=dialog.getBoundingClientRect();
  if(event.clientX<box.left||event.clientX>box.right||event.clientY<box.top||event.clientY>box.bottom)close();
 });
 dialog.addEventListener('close',closed);
}
