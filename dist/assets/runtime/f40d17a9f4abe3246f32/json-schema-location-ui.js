// Displayed paths are previews. Only the validator's independent exact targets navigate.
export function renderSchemaIssueLocations(container,records,onLocate){
 const rows=records.flatMap(record=>record.issues.map(issue=>({record,issue}))),omitted=records.filter(record=>record.valid!==true&&!record.issues.length).length;
 let page=0;
 function render(focus=null){
  container.replaceChildren();if(!rows.length&&!omitted)return;
  const summary=document.createElement('p');summary.className='hint';summary.setAttribute('role','status');summary.textContent=rows.length?`Issue previews ${page*10+1}–${Math.min((page+1)*10,rows.length)} of ${rows.length}. Navigation does not change the verdict or either source.`:'No retained issue previews.';container.append(summary);
  const list=document.createElement('ol');list.className='sg-location-list';list.start=page*10+1;
  for(const {record,issue} of rows.slice(page*10,page*10+10)){
   const li=document.createElement('li'),heading=document.createElement('h4'),message=document.createElement('p');li.className='sg-location-issue';heading.textContent=(record.sample===null?'Separate document':`Sample ${record.sample}, source line ${record.line}`)+' · '+record.state+' · '+issue.keyword;message.textContent=issue.message;li.append(heading,message);
   for(const kind of ['instance','schema']){
    const path=issue[kind+'Path'];if(path===null)continue;
    const box=document.createElement('div'),label=document.createElement('strong'),code=document.createElement('code'),button=document.createElement('button');box.className='sg-location-row';label.textContent=kind==='instance'?'JSON value / parent':'Schema rule';code.textContent=path===''?'(root — empty pointer)':JSON.stringify(path??'Unavailable path');button.type='button';button.className='button small';button.dataset.locateSource=kind;button.textContent=kind==='instance'?(record.sample===null?'Locate JSON value / parent':`Locate sample ${record.sample} value / parent`):'Locate schema rule';button.disabled=typeof issue[kind+'Target']!=='string';button.title=button.disabled?'No exact location was retained for this issue.':'';button.onclick=()=>onLocate(kind,record,issue);box.append(label,code,button);li.append(box);
   }
   list.append(li);
  }
  container.append(list);
  if(omitted){const note=document.createElement('p');note.className='hint';note.textContent=`${omitted} failing or unsupported samples have no retained issue preview. Sample counts and verdict are unchanged.`;container.append(note);}
  if(rows.length>10){
   const pager=document.createElement('div');pager.className='actions';
   for(const [direction,step,label] of [['prev',-1,'Previous 10 issues'],['next',1,'Next 10 issues']]){const button=document.createElement('button');button.type='button';button.className='button small';button.dataset.locationPage=direction;button.textContent=label;button.disabled=step<0?page===0:(page+1)*10>=rows.length;button.onclick=()=>{page+=step;render(direction);};pager.append(button);}
   container.append(pager);if(focus)(container.querySelector(`[data-location-page="${focus}"]:not([disabled])`)||container.querySelector('[data-location-page]:not([disabled])'))?.focus({preventScroll:true});
  }
 }
 render();
}
