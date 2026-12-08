() => {
 const excluded='.sr-only,[aria-hidden=true],.image-preview img,.rgba-preview,.rgba-comparison-surface,.rgba-comparison-content,.color-swatch,.save-sample-grid,.sample-image img,.clamp-stage iframe';
 const rgb=value=>{const m=value.match(/^rgba?\(([^)]+)\)$/);if(!m)return null;const a=m[1].split(',').map(Number);return [a[0],a[1],a[2],a[3]??1]};
 const blend=(fg,bg)=>[...fg.slice(0,3).map((v,i)=>v*fg[3]+bg[i]*(1-fg[3])),1];
 const luminance=c=>c.slice(0,3).map(v=>{v/=255;return v<=0.04045?v/12.92:((v+0.055)/1.055)**2.4}).reduce((s,v,i)=>s+v*[0.2126,0.7152,0.0722][i],0);
 const failures=[],seen=new Set();let checks=0;
 function check(el,text){
  if(!text.trim()||el.closest(excluded)||el.matches(':disabled')||el.closest('button:disabled,[aria-disabled=true]')||!el.getClientRects().length)return;
  const style=getComputedStyle(el);if(style.visibility!=='visible')return;
  const colors=[];let ancestor=el;
  while(ancestor){const s=getComputedStyle(ancestor);if(Number(s.opacity)<1)return;if(s.backgroundImage!=='none')return;const c=rgb(s.backgroundColor);if(c)colors.push(c);ancestor=ancestor.parentElement;}
  let bg=[255,255,255,1];for(const c of colors.reverse())bg=blend(c,bg);
  let fg=rgb(style.color);if(!fg)return;fg=blend(fg,bg);
  const values=[luminance(fg),luminance(bg)].sort((a,b)=>a-b),ratio=(values[1]+0.05)/(values[0]+0.05);
  const large=parseFloat(style.fontSize)>=24||(parseFloat(style.fontSize)>=18.66&&Number(style.fontWeight)>=700),minimum=large?3:4.5;checks++;
  const selector=el.tagName.toLowerCase()+(el.id?'#'+el.id:'')+(typeof el.className==='string'?'.'+el.className.trim().replace(/\s+/g,'.'):'');
  const key=selector+style.color+bg.slice(0,3).join(',');
  if(ratio+0.01<minimum&&!seen.has(key)){seen.add(key);failures.push({selector,text:text.trim().slice(0,80),color:style.color,background:bg.slice(0,3),ratio:Number(ratio.toFixed(2)),minimum});}
 }
 const walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let node;
 while(node=walker.nextNode()){const el=node.parentElement;if(!el||el.closest('script,style,noscript,select,textarea'))continue;check(el,node.textContent);}
 for(const el of document.querySelectorAll('input:not([type=checkbox],[type=radio],[type=file]),textarea,select'))check(el,el.value||el.placeholder||'control');
 return {checks,failures};
}
