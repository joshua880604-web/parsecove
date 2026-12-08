// Runs before the stylesheets so the saved appearance is applied before paint.
(()=>{
 const key='parsecove.theme.v1',root=document.documentElement;
 const valid=value=>['light','dark','system'].includes(value)?value:'system';
 const read=()=>{try{return valid(localStorage.getItem(key))}catch{return 'system'}};
 const system=window.matchMedia('(prefers-color-scheme: dark)');
 let preference=read();
 function apply(){
  const theme=preference==='system'?(system.matches?'dark':'light'):preference;
  root.dataset.theme=theme;root.dataset.themePreference=preference;
  const meta=document.querySelector('meta[name="theme-color"]');if(meta)meta.content=theme==='dark'?'#101a2b':'#f5f7fa';
  const select=document.querySelector('#site-theme');if(select)select.value=preference;
 }
 apply();
 const follow=()=>{if(preference==='system')apply()};
 if(system.addEventListener)system.addEventListener('change',follow);else system.addListener(follow);
 window.addEventListener('storage',event=>{if(event.key===key||event.key===null){preference=read();apply()}});
 document.addEventListener('DOMContentLoaded',()=>{
  const select=document.querySelector('#site-theme');if(!select)return;
  select.value=preference;select.disabled=false;
  select.addEventListener('change',()=>{
   preference=valid(select.value);
   try{if(preference==='system')localStorage.removeItem(key);else localStorage.setItem(key,preference)}catch{}
   apply();
  });
 });
})();
