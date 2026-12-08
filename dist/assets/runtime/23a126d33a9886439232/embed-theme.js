// Only these public appearance tokens are read. Conversion values stay in the frame.
(()=>{
 function applyTheme(){
  const token=/^#theme=(light|dark|auto)$/.exec(location.hash);
  document.documentElement.dataset.embedTheme=token?token[1]:'light';
 }
 applyTheme();addEventListener('hashchange',applyTheme);
})();
