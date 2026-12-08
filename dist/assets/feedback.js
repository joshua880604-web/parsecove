// Feedback works independently of tool initialization and never reads tool state.
const dialog=document.getElementById('feedback-dialog');
const triggers=document.querySelectorAll('[data-feedback-open]');
if(dialog&&typeof dialog.showModal==='function'){
 let opener;
 for(const trigger of triggers){
  trigger.setAttribute('aria-haspopup','dialog');
  trigger.setAttribute('aria-controls','feedback-dialog');
  trigger.addEventListener('click',event=>{
   if(event.defaultPrevented||event.button!==0||event.ctrlKey||event.metaKey||event.shiftKey||event.altKey)return;
   try{
    dialog.showModal();
   }catch{return;} // Keep the ordinary GitHub link usable if the dialog cannot open.
   event.preventDefault();
   opener=trigger;
   document.body.classList.add('feedback-open');
   dialog.querySelector('[data-feedback-kind="bug"]').focus({preventScroll:true});
  });
 }
 function closed(){
  if(dialog.open||!document.body.classList.contains('feedback-open'))return;
  document.body.classList.remove('feedback-open');
  if(opener?.isConnected)opener.focus({preventScroll:true});
 }
 function close(){dialog.close();closed();}
 document.getElementById('feedback-close').addEventListener('click',close);
 dialog.addEventListener('cancel',event=>{event.preventDefault();close();});
 dialog.addEventListener('keydown',event=>{
  if(event.key!=='Tab'||event.ctrlKey||event.metaKey||event.altKey)return;
  const items=[...dialog.querySelectorAll('button:not([disabled]),a[href]')].filter(el=>el.tabIndex>=0&&el.getClientRects().length);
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
