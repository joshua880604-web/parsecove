import {createJsonExplorerModel,pointerInput,highlightedJson,EXPLORER_LIMITS} from './json-explorer-core.js';

export function createJsonExplorer(section,{input,onLocate=()=>{},onQuery=null}){
 const $=key=>section.querySelector(`[data-je="${key}"]`);
 let model=null,selected=0,context=0,page=0,expanded=new Set(),visible=[];
 const message=value=>{$('status').textContent=value;};
 function error(value){$('error').hidden=!value;$('error').textContent=value?.message??'';}
 function current(){if(!model)return false;if(input.value!==model.original.replace(/\r\n?/g,'\n')){clear('Input changed. Run the tool again to browse its current values.');return false;}return true;}
 function clear(value='Validate the current documents to browse their source values.'){
  model=null;visible=[];expanded.clear();$('tree').replaceChildren();$('matches').replaceChildren();$('source-code').replaceChildren();$('selected-path').textContent='No current value';$('jsonpath').value='';$('jsonpath-note').textContent='';$('location').textContent='';$('source-note').textContent='';$('context').textContent='No current tree';$('query').value='';$('pointer').value='';$('search-status').textContent='';$('page-label').textContent='';
  for(const control of section.querySelectorAll('button,input'))control.disabled=true;error(null);message(value);
 }
 function source(){
  const item=model.entry(selected),path=model.path(selected),range=model.range(selected),value=model.value(selected),highlight=highlightedJson(value);
  $('selected-path').textContent=path===null?'Path exceeds the 4,096-character navigation limit':path===''?'(root — empty JSON Pointer)':JSON.stringify(path);
  $('pointer').value=path===null?'':JSON.stringify(path);$('copy-path').disabled=path===null;
  const expression=model.jsonPath(selected);$('jsonpath').value=expression??'';$('copy-jsonpath').disabled=expression===null;
  if($('use-jsonpath'))$('use-jsonpath').disabled=expression===null||!onQuery;
  $('jsonpath-note').textContent=expression===null?'This location exceeds the query or reported JSON Pointer limit of 4,096 UTF-16 code units, or 64 query segments. Complete source copying is still available.':'JSONPath uses quoted object keys and array indexes. Copying a path does not run a query or change the source.';
  $('location').textContent=`${item.node.type} · source line ${range.line}, column ${range.column} · UTF-16 offsets ${range.start}–${range.end} (end exclusive)`;
  $('source-code').replaceChildren();for(const part of highlight.segments){if(part.type==='space'||part.type==='plain')$('source-code').append(document.createTextNode(part.text));else{const span=document.createElement('span');span.className='je-'+part.type;span.textContent=part.text;$('source-code').append(span);}}
  $('source-note').textContent=`${highlight.clipped?'Source display is limited to 20,000 characters. ':''}${highlight.limited?'Only the first 2,000 tokens are colored. ':''}Copy source value retains the complete original value, including numeric spellings and string escapes.`;
 }
 function render(focus=null){
  const view=model.visible(context,expanded,page);visible=view.ids;$('tree').replaceChildren();
  for(const id of visible){
   const item=model.entry(id),row=document.createElement('div');row.className='je-row';row.dataset.node=String(id);row.setAttribute('role','treeitem');row.setAttribute('aria-level',String(item.depth-model.entry(context).depth+1));row.setAttribute('aria-selected',String(id===selected));row.setAttribute('aria-posinset',String(item.parent===null?1:item.position+1));row.setAttribute('aria-setsize',String(item.parent===null?1:model.entry(item.parent).children.length));row.tabIndex=id===selected||(!visible.includes(selected)&&id===context)?0:-1;row.style.paddingLeft=(10+Math.min(80,item.depth-model.entry(context).depth)*16)+'px';
   if(item.children.length){
    row.setAttribute('aria-expanded',String(expanded.has(id)));const toggle=document.createElement('button');toggle.type='button';toggle.tabIndex=-1;toggle.className='je-toggle';toggle.textContent=expanded.has(id)?'−':'+';toggle.setAttribute('aria-label',(expanded.has(id)?'Collapse ':'Expand ')+model.label(id));
    toggle.onclick=event=>{event.stopPropagation();if(!current())return;selected=id;source();if(expanded.has(id))expanded.delete(id);else expanded.add(id);render(id);};row.append(toggle);
   }else{const spacer=document.createElement('span');spacer.className='je-spacer';spacer.setAttribute('aria-hidden','true');row.append(spacer);}
   const key=document.createElement('span');key.className='je-key';key.textContent=model.label(id);row.append(key);
   const value=document.createElement('code');value.className='je-'+item.node.type;value.textContent=model.brief(id);row.append(value);
   row.onclick=()=>{if(!current())return;selected=id;error(null);source();render(id);};
   row.onkeydown=event=>{
    if(!current())return;let target=null;const index=visible.indexOf(id);
    if(event.key==='ArrowDown')target=visible[Math.min(visible.length-1,index+1)];else if(event.key==='ArrowUp')target=visible[Math.max(0,index-1)];else if(event.key==='Home')target=visible[0];else if(event.key==='End')target=visible.at(-1);
    else if(event.key==='ArrowRight'&&item.children.length){if(!expanded.has(id)){expanded.add(id);render(id);}else target=item.children[id===context?page*EXPLORER_LIMITS.children:0];}
    else if(event.key==='ArrowLeft'){if(expanded.has(id)){expanded.delete(id);render(id);}else if(item.parent!==null){if(!visible.includes(item.parent)){revealId(item.parent);target=null;}else target=item.parent;}}
    else if(event.key==='Enter'||event.key===' '){selected=id;if(event.key===' '&&item.children.length){if(expanded.has(id))expanded.delete(id);else expanded.add(id);}source();render(id);}else return;
    event.preventDefault();if(target!==null&&target!==undefined){selected=target;source();render(target);}
   };
   $('tree').append(row);
  }
  const pointer=model.path(context);$('context').textContent=`Tree context: ${pointer===null?'long path':pointer===''?'(root)':JSON.stringify(pointer)}. ${view.limited?'Display limit of 500 rows reached. Focus a value to browse its subtree.':'Child groups show up to 50 values; focus a container to page through all its children.'}`;
  $('prev').disabled=page===0;$('next').disabled=page+1>=view.pages;$('parent').disabled=model.entry(context).parent===null;
  $('page-label').textContent=view.pages?`Children ${page+1} / ${view.pages}`:'No child pages';
  if(focus!==null){const row=$('tree').querySelector(`[data-node="${focus}"]`);row?.focus({preventScroll:true});row?.scrollIntoView({block:'nearest'});}
 }
 function revealId(id,{locate=false}={}){
  if(!current())return;selected=id;const item=model.entry(id);context=item.parent??id;page=item.parent===null?0:Math.floor(item.position/EXPLORER_LIMITS.children);expanded=new Set([context]);error(null);source();render();message('Selected the value from its original source path.');if(locate)locateInput();
 }
 function locateInput(){
  if(!current())return;const range=model.range(selected);input.focus();input.setSelectionRange(range.editorStart,range.editorEnd);input.scrollTop=Math.max(0,(range.line-3)*parseFloat(getComputedStyle(input).lineHeight||'22'));input.scrollIntoView({block:'center'});onLocate(range,model.path(selected));message(`Selected source line ${range.line}, column ${range.column} in the input.`);
 }
 async function copy(kind){
  if(!current())return;const snapshot=model,value=kind==='path'?model.path(selected):kind==='jsonpath'?model.jsonPath(selected):model.value(selected);if(value===null)return;
  try{await navigator.clipboard.writeText(value);if(model===snapshot)message(kind==='path'?(value===''?'Copied the empty root JSON Pointer.':'Copied the literal JSON Pointer.'):kind==='jsonpath'?'Copied the JSONPath for this exact value.':'Copied the complete original source value.');}
  catch{if(model===snapshot)message(kind==='jsonpath'?'Clipboard unavailable. Select the JSONPath field and copy it manually.':'Clipboard unavailable. Locate the value in the input and copy it manually.');}
 }
 function search(){
  if(!current())return;error(null);$('matches').replaceChildren();
  try{const result=model.search($('query').value);$('search-status').textContent=$('query').value===''?'Enter a decoded key or value to find.':`${result.count} matches; showing ${result.ids.length}${result.count>result.ids.length?' (display limit)':''}. Keys/strings are decoded for search; numbers use source spelling.`;
   for(const id of result.ids){const li=document.createElement('li'),button=document.createElement('button'),path=model.path(id);button.type='button';button.dataset.matchNode=String(id);const label=path===null?'(long path)':path===''?'(root)':JSON.stringify(path);button.textContent=(label.length>160?label.slice(0,160)+'…':label)+' · '+model.brief(id);button.onclick=()=>revealId(id);li.append(button);$('matches').append(li);}
  }catch(value){error(value);}
 }
 $('search').onclick=search;$('query').onkeydown=event=>{if(event.key==='Enter'){event.preventDefault();search();}};$('query').oninput=()=>{$('matches').replaceChildren();$('search-status').textContent='Search to apply the current query.';};
 $('go').onclick=()=>{if(!current())return;try{revealId(model.resolve(pointerInput($('pointer').value)));}catch(value){error(value);}};
 $('pointer').onkeydown=event=>{if(event.key==='Enter'){event.preventDefault();$('go').click();}};
 $('root').onclick=()=>{if(current()){context=0;selected=0;page=0;expanded=new Set([0]);source();render();}};
 $('parent').onclick=()=>{if(current()){const parent=model.entry(context).parent;if(parent!==null){context=parent;selected=parent;page=0;expanded=new Set([parent]);source();render();}}};
 $('focus').onclick=()=>{if(current()){context=selected;page=0;expanded=new Set([context]);render();}};
 $('collapse').onclick=()=>{if(current()){expanded.clear();render();}};
 $('prev').onclick=()=>{if(current()){page--;expanded.add(context);render();}};$('next').onclick=()=>{if(current()){page++;expanded.add(context);render();}};
 $('locate').onclick=locateInput;$('copy-path').onclick=()=>copy('path');$('copy-source').onclick=()=>copy('source');
 $('copy-jsonpath').onclick=()=>copy('jsonpath');
 if($('use-jsonpath'))$('use-jsonpath').onclick=()=>{if(!current()||!onQuery)return;const expression=model.jsonPath(selected);if(expression!==null&&onQuery(expression)!==false)message('Loaded this location in the JSONPath query field. Choose Run JSONPath to extract it.');};
 clear();
 return {
  clear,
  setDocument(document,raw=input.value){clear();model=createJsonExplorerModel(document,raw);selected=0;context=0;page=0;expanded=new Set([0]);for(const control of section.querySelectorAll('input,button'))control.disabled=false;source();render();message(`${model.entries.length.toLocaleString()} values indexed. Browse without changing the input or generated result.`);},
  reveal(pointer,options={}){if(!current())return;try{revealId(model.resolve(pointer),options);}catch(value){error(value);}}
 };
}
