// Switching tasks changes visibility and a public fragment, never document state.
export function initCompareTasks({$,$$}){
 const nav=$('#compare-tasks'),tabs=$$('[data-compare-task]'),panels=$$('[data-compare-panel]');
 let active='compare';const anchors={compare:'comparison-task',patch:'json-patch',merge:'merge-patch'};
 nav.setAttribute('role','tablist');
 for(const tab of tabs){tab.setAttribute('role','tab');tab.setAttribute('aria-controls',anchors[tab.dataset.compareTask]);}
 for(const panel of panels){panel.setAttribute('role','tabpanel');panel.setAttribute('aria-labelledby','compare-tab-'+panel.dataset.comparePanel);panel.tabIndex=-1;}
 function activate(task,{fragment=false}={}){
  if(!Object.hasOwn(anchors,task))task='compare';active=task;
  for(const tab of tabs){const selected=tab.dataset.compareTask===task;tab.setAttribute('aria-selected',String(selected));tab.tabIndex=selected?0:-1;}
  for(const panel of panels)panel.hidden=panel.dataset.comparePanel!==task;
  $('#compare-shared-rules').open=task==='compare';
  $('#compare-task-note').textContent=task==='compare'?'Compare the two documents using the shared rules. Inputs and existing patch results are retained.':task==='patch'?'Use the shared left document as the patch target. Generation also reads the right document; existing inputs, rules and results are retained.':'Use the shared left document as the merge target. Null deletes object members and arrays replace in full; existing inputs, rules and results are retained.';
  if(fragment){const url=new URL(location.href);url.hash=anchors[task];history.replaceState(history.state,'',url);}
 }
 function reveal(target){
  if(!target)return;
  const panel=target.closest('[data-compare-panel]');if(panel&&panel.dataset.comparePanel!==active)activate(panel.dataset.comparePanel);
  for(let parent=target.parentElement;parent;parent=parent.parentElement)if(parent.tagName==='DETAILS'&&parent.firstElementChild!==target)parent.open=true;
 }
 function hashTarget(){
  let id;try{id=decodeURIComponent(location.hash.slice(1));}catch{return null;}
  return id?document.getElementById(id):null;
 }
 function fromHash(scroll=false){const target=hashTarget();reveal(target);if(scroll&&target)target.scrollIntoView({block:'start',behavior:'auto'});}
 for(const tab of tabs){
  tab.onclick=event=>{event.preventDefault();activate(tab.dataset.compareTask,{fragment:true});};
  tab.onkeydown=event=>{
   const index=tabs.indexOf(tab);let next;
   if(event.key==='ArrowRight')next=(index+1)%tabs.length;else if(event.key==='ArrowLeft')next=(index+tabs.length-1)%tabs.length;else if(event.key==='Home')next=0;else if(event.key==='End')next=tabs.length-1;else if(event.key===' '){event.preventDefault();tab.click();return;}else return;
   event.preventDefault();tabs[next].focus();activate(tabs[next].dataset.compareTask,{fragment:true});
  };
 }
 document.addEventListener('click',event=>{
  const link=event.target.closest?.('a[href^="#"]');if(!link||link.closest('#compare-tasks'))return;
  let target;try{target=document.getElementById(decodeURIComponent(link.hash.slice(1)));}catch{return;}
  reveal(target);
 },true);
 // Workspace navigation sometimes focuses a target directly instead of following a fragment.
 document.addEventListener('focusin',event=>reveal(event.target));
 document.addEventListener('parsecove:reveal',event=>reveal(event.detail?.element));
 window.addEventListener('hashchange',()=>fromHash(true));
 activate('compare');fromHash(true);
 return {activate,reveal,get active(){return active;}};
}
