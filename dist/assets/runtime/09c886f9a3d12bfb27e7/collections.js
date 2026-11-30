export function initCollection(){
 const field=document.getElementById('collection-task');
 const tasks=JSON.parse(document.getElementById('collection-task-data').textContent);
 const title=document.getElementById('collection-choice-title');
 const reason=document.getElementById('collection-choice-reason');
 const rule=document.getElementById('collection-choice-rule');
 const link=document.getElementById('collection-choice-link');
 function choose(){
  const task=tasks.find(item=>item.id===field.value)||tasks[0];
  title.textContent=task.title;reason.textContent=task.reason;rule.textContent=task.rule;
  link.href=task.href;link.textContent=`Open ${task.title}`;
 }
 field.addEventListener('change',choose);field.disabled=false;choose();
}
