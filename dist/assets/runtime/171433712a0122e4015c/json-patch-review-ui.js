import {jsonDocument} from './json-document.js';
import {createJsonExplorerModel} from './json-explorer-core.js';
import {parsePointer,pointerSegment} from './json-pointer.js';

const PAGE_SIZE=10;
const labels={added:'Added',removed:'Removed',changed:'Value changed',typeChanged:'Type changed',arrayChanged:'Array value changed'};
export function createPatchReviewUI(section,{input,download,onLocate=()=>{}}){
 const $=name=>section.querySelector(`[data-pr="${name}"]`);let state=null,page=0,model=null;
 function clear(){
  state=null;page=0;model=null;$('rows').replaceChildren();$('table').hidden=true;$('pager').hidden=true;$('download').disabled=true;$('prev').disabled=true;$('next').disabled=true;$('page').textContent='';$('selection').textContent='';$('status').textContent='Run a successful patch action to review its initial-to-final JSON value changes.';
 }
 function current(){
  if(!state)return false;
  if(input.value!==state.source){clear();$('status').textContent='The original input changed. Run the patch action again to review current values.';return false;}
  return true;
 }
 const displayPath=row=>row.path===''?'(root — empty JSON Pointer)':JSON.stringify(row.path===null?row.pathPreview:row.path.slice(0,160))+(row.pathClipped?' … [path display clipped]':'');
 async function copyPath(row){
  if(!current()||row.path===null)return;const snapshot=state;
  try{await navigator.clipboard.writeText(row.path);if(state===snapshot)$('selection').textContent=row.path===''?'Copied the empty root JSON Pointer.':'Copied the complete JSON Pointer, without JSON quote wrappers.';}
  catch{if(state===snapshot)$('selection').textContent='Clipboard unavailable. Select a displayed path or use the original-source action.';}
 }
 function locate(row){
  if(!current()||row.path===null)return;
  try{
   if(!model)model=createJsonExplorerModel(jsonDocument(state.source),state.source);
   const parts=parsePointer(row.path);if(!row.before.exists)parts.pop();
   const pointer=parts.length?'/'+parts.map(pointerSegment).join('/'):'';
   const range=model.range(model.resolve(pointer));
   input.focus();input.setSelectionRange(range.editorStart,range.editorEnd);input.scrollTop=Math.max(0,(range.line-3)*parseFloat(getComputedStyle(input).lineHeight||'22'));input.scrollIntoView({block:'center'});
   $('selection').textContent=`Selected the original ${row.before.exists?'value':'parent container'} at source line ${range.line}, column ${range.column}. The input is unchanged.`;
   onLocate(range,pointer);
  }catch(error){$('selection').textContent='Original source location unavailable: '+error.message;}
 }
 function valueCell(value,row){
  const cell=document.createElement('td');
  if(!value.exists){const missing=document.createElement('span');missing.className='patch-review-missing';missing.textContent=row.path===''?'No JSON document':'Missing member';cell.append(missing);return cell;}
  const type=document.createElement('small');type.textContent=value.type+(value.previewClipped?' · preview clipped':'');
  const code=document.createElement('code');code.textContent=value.preview;cell.append(type,code);return cell;
 }
 function render(){
  if(!current())return;const review=state.review,start=page*PAGE_SIZE;$('rows').replaceChildren();
  for(const row of review.rows.slice(start,start+PAGE_SIZE)){
   const tr=document.createElement('tr'),kind=document.createElement('td'),path=document.createElement('td'),code=document.createElement('code'),source=document.createElement('td');
   kind.textContent=labels[row.kind]||row.kind;code.textContent=displayPath(row);path.append(code);
   if(row.path!==null){const copy=document.createElement('button');copy.type='button';copy.className='button small';copy.textContent='Copy path';copy.setAttribute('aria-label','Copy change path '+displayPath(row));copy.onclick=()=>copyPath(row);path.append(copy);}
   const locateButton=document.createElement('button');locateButton.type='button';locateButton.className='button small';locateButton.textContent=row.before.exists?'Locate original value':'Locate original parent';locateButton.disabled=row.path===null;locateButton.setAttribute('data-pr-locate','');locateButton.onclick=()=>locate(row);source.append(locateButton);
   if(row.path===null){const note=document.createElement('small');note.textContent='Path exceeds the 4,096-character navigation limit.';source.append(note);}
   tr.append(kind,path,valueCell(row.before,row),valueCell(row.after,row),source);$('rows').append(tr);
  }
  $('table').hidden=review.rows.length===0;$('pager').hidden=review.rows.length<=PAGE_SIZE;
  $('prev').disabled=page===0;$('next').disabled=start+PAGE_SIZE>=review.rows.length;
  $('page').textContent=review.rows.length?`Rows ${start+1}–${Math.min(start+PAGE_SIZE,review.rows.length)} of ${review.rows.length} listed paths`:'';
 }
 function setReview(review,source){
  clear();state={review,source};
  const total=review.comparisonComplete?`${review.changedPaths} changed ${review.changedPaths===1?'path':'paths'}`:`Incomplete review: at least ${review.observedChangedPaths} changed paths observed`;
  $('status').textContent=`${total}; ${review.rows.length} listed. ${review.comparisonComplete&&review.changedPaths===0?'No initial-to-final JSON value changes. ':''}${review.rowsLimited?'More changes exist than the listed rows. ':''}${review.previewsClipped?'Some path/value displays are clipped. ':''}${review.reason?'Review stopped: '+review.reason+' The successful patch result remains available. ':''}Arrays are reviewed as whole values; this is separate from the operation log.`;
  $('download').disabled=false;render();
 }
 $('prev').onclick=()=>{if(!current()||page===0)return;page--;render();};
 $('next').onclick=()=>{if(!current()||(page+1)*PAGE_SIZE>=state.review.rows.length)return;page++;render();};
 $('download').onclick=()=>{if(current())download(JSON.stringify({format:'ParseCove initial-to-final patch review',...state.review},null,2)+'\n','parsecove-change-preview.json','application/json;charset=utf-8');};
 clear();return {clear,setReview};
}

export function patchReviewMetadata(review){const {rows,...metadata}=review;return metadata;}
