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
  document.querySelectorAll('#site-theme [data-site-theme]').forEach(button=>button.setAttribute('aria-pressed',String(button.dataset.siteTheme===theme)));
 }
 apply();
 const follow=()=>{if(preference==='system')apply()};
 if(system.addEventListener)system.addEventListener('change',follow);else system.addListener(follow);
 window.addEventListener('storage',event=>{if(event.key===key||event.key===null){preference=read();apply()}});
 document.addEventListener('DOMContentLoaded',()=>{
  document.querySelectorAll('#site-theme [data-site-theme]').forEach(button=>{
   button.disabled=false;
   button.addEventListener('click',()=>{
    preference=valid(button.dataset.siteTheme);
    try{localStorage.setItem(key,preference)}catch{}
    apply();
   });
  });
  apply();
 });
})();
