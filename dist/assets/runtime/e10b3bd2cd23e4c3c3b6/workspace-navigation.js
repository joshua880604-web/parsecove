// Navigation changes only focus/scroll. Public examples have explicit, named handlers.
export function revealWorkspace(element){
 if(!element)return;
 document.dispatchEvent(new CustomEvent('parsecove:reveal',{detail:{element}}));
 for(let parent=element.parentElement;parent;parent=parent.parentElement)if(parent.tagName==='DETAILS')parent.open=true;
 element.focus({preventScroll:true});element.scrollIntoView({block:'start',behavior:'auto'});
}
export function bindWorkspace({$$,jumps={},examples={},actions={}}){
 $$('[data-workspace-jump]').forEach(link=>{
  const target=jumps[link.dataset.workspaceJump];if(!target)return;
  link.onclick=event=>{event.preventDefault();revealWorkspace(target());};
 });
 for(const [attribute,handlers] of [['workspaceExample',examples],['workspaceAction',actions]]){
  const selector=attribute==='workspaceExample'?'[data-workspace-example]':'[data-workspace-action]';
  $$(selector).forEach(button=>{const handler=handlers[button.dataset[attribute]];if(!handler)return;button.onclick=handler;button.disabled=false;});
 }
}
